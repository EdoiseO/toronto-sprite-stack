"""Fixed oblique camera for the sprite-stacked avenue and its ground artwork."""

from dataclasses import dataclass, field
from functools import lru_cache
import math

import numpy as np
from PIL import Image

from avenue_ground import HEIGHT, LAMPS, WIDTH, _lamp_light, ground
from avenue_sprites import load_stack
from studio import SQUASH

EXTRA_LAMPS = ((136, -75), (248, 647))
GROUND_MARGIN = 136


@dataclass(frozen=True)
class Camera:
    """Yaw the world in its horizontal plane; world Z always projects straight up."""

    yaw: float
    width: int = WIDTH
    height: int = HEIGHT
    _cos: float = field(init=False, repr=False)
    _sin: float = field(init=False, repr=False)

    def __post_init__(self):
        angle = math.radians(self.yaw)
        object.__setattr__(self, "_cos", math.cos(angle))
        object.__setattr__(self, "_sin", math.sin(angle))

    def float_point(self, x, y, z=0):
        # Map coordinates are measured on the original foreshortened ground plane.
        east = x - WIDTH / 2
        south = (y - HEIGHT / 2) / SQUASH
        return (self.width / 2 + self._cos * east - self._sin * south,
                self.height / 2 + SQUASH * (self._sin * east + self._cos * south) - z)

    def point(self, x, y, z=0):
        sx, sy = self.float_point(x, y, z)
        return round(sx), round(sy)

    def ground_point(self, sx, sy):
        """Inverse projection onto Z=0, also valid for arrays of screen coordinates."""
        across = sx - self.width / 2
        down = (sy - self.height / 2) / SQUASH
        return (WIDTH / 2 + self._cos * across + self._sin * down,
                HEIGHT / 2 + SQUASH * (-self._sin * across + self._cos * down))


@lru_cache(maxsize=1)
def _ground_art():
    # Storefront reflections are baked into the ground plane.
    from assemble_avenue import lamp_bounce

    paved = ground()
    decorated = lamp_bounce(paved)
    # Reuse the original renderer's additive light on a black plane to recover
    # the unilluminated paving tile. It can now repeat without duplicating lamps.
    pool = np.asarray(_lamp_light(Image.new("RGB", (WIDTH, HEIGHT))), dtype=np.int16)
    dry = np.maximum(0, np.asarray(paved, dtype=np.int16) - pool)
    rows = np.arange(-GROUND_MARGIN, HEIGHT + GROUND_MARGIN)
    # Seventeen periods of lane paint are 578 pixels.
    material_row = np.minimum(rows % 578, HEIGHT - 1)
    base = dry[material_row].copy()
    for x, y in (*LAMPS, *EXTRA_LAMPS):
        # An interior lamp on each sidewalk supplies ripple texture and colour.
        # Transfer that single pool to the concrete location of each real lamp.
        reference = 143 if x < WIDTH // 2 else 310
        bank = slice(0, WIDTH // 2) if x < WIDTH // 2 else slice(WIDTH // 2, WIDTH)
        select = np.flatnonzero(abs(rows-y) < 66)
        distance = rows[select] - y
        taper = np.clip((66 - abs(distance)) / 13, 0, 1)
        base[select, bank] += np.rint(pool[reference+distance, bank] *
                                      taper[:, None, None]).astype(np.int16)
    base = np.clip(base, 0, 255).astype(np.uint8)
    base[GROUND_MARGIN:GROUND_MARGIN+HEIGHT] = np.asarray(paved)
    art = base.copy()
    art[GROUND_MARGIN:GROUND_MARGIN+HEIGHT] = np.asarray(decorated)
    return base, art, dry.astype(np.uint8)


def _mirror_pixels(coord, count):
    """Mirror a texture at pixel boundaries so its outermost texels meet."""
    phase = coord % (2 * count)
    return np.minimum(phase, 2 * count - 1 - phase)


def floor(camera):
    """Reproject wet asphalt and paved lots, extending those materials outside the map."""
    base, decorated, dry = _ground_art()
    screen_y, screen_x = np.ogrid[:camera.height, :camera.width]
    map_x, map_y = camera.ground_point(screen_x, screen_y)
    map_x = np.rint(map_x).astype(int)
    map_y = np.rint(map_y).astype(int)

    # Behind the block, continue the same low-contrast stone lots. In particular,
    # the pavement texture can repeat out there without introducing another road.
    # Preserve the sign pools and the garden only where they occur on the block.
    source_x = np.where(map_x < 0, _mirror_pixels(map_x, 89), map_x)
    source_x = np.where(map_x >= WIDTH,
                        WIDTH - 1 - _mirror_pixels(WIDTH - 1 - map_x, 89), source_x)
    source_y = np.clip(map_y + GROUND_MARGIN, 0, len(base)-1)
    pixels = base[source_y, source_x]
    inside = (map_x >= 0) & (map_x < WIDTH)
    pixels[inside] = decorated[source_y[inside], map_x[inside]]
    beyond = (map_y < -GROUND_MARGIN) | (map_y >= HEIGHT + GROUND_MARGIN)
    pixels[beyond] = dry[np.minimum(map_y[beyond] % 578, HEIGHT - 1), source_x[beyond]]
    return Image.fromarray(pixels)


@lru_cache(maxsize=1)
def _wire_profile():
    strip = load_stack("wire")[:, 2, 2:-2, 3]
    levels, columns = np.where(strip > 0)
    mean_height = np.bincount(columns, weights=levels) / np.bincount(columns)
    sag = mean_height.max() - mean_height
    return np.linspace(0, 1, len(sag)), sag / sag.max()


def wires(camera, crossings, with_elevation=False):
    """Draw utility spans and optionally return their per-pixel height above ground."""
    image = np.zeros((camera.height, camera.width, 4), dtype=np.uint8)
    elevation = np.zeros((camera.height, camera.width), dtype=np.float32)

    def result():
        rgba = Image.fromarray(image)
        return (rgba, Image.fromarray(elevation)) if with_elevation else rgba

    if not crossings:
        return result()

    def polyline(knots, color):
        for (ax, ay, az), (bx, by, bz) in zip(knots, knots[1:]):
            steps = max(1, abs(bx-ax), abs(by-ay))
            for step in range(steps+1):
                t = step / steps
                x, y = round(ax+(bx-ax)*t), round(ay+(by-ay)*t)
                if 0 <= x < camera.width and 0 <= y < camera.height:
                    z = az+(bz-az)*t
                    if z >= elevation[y,x]:
                        image[y,x] = color
                        elevation[y,x] = z

    samples, profile = _wire_profile()
    top = 31
    for lx, ly, rx, ry in crossings:
        for offset, drop in ((-5.5, 5.5), (5.5, 9)):
            knots = []
            for t, sag in zip(samples, profile):
                z = top - sag * drop
                point = camera.point(lx + (rx-lx) * t + offset, ly + (ry-ly) * t, z)
                knots.append((*point, z))
            polyline(knots, (13, 20, 35, 218))

    for side in (0, 2):
        poles = sorted(((p[side], p[side+1]) for p in crossings), key=lambda p: p[1])
        world_y = [camera.ground_point(x, y)[1]
                   for x in (0, camera.width) for y in (0, camera.height + top)]
        outer_top = min(min(world_y)-32, poles[0][1]-160)
        outer_end = max(max(world_y)+32, poles[-1][1]+160)
        points = [(poles[0][0], outer_top), *poles, (poles[-1][0], outer_end)]
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            knots = []
            for t in np.linspace(0, 1, 32):
                # Gravity acts down the actual height axis for every camera yaw.
                z = top - 4.5 * math.sin(math.pi*t)
                point = camera.point(x0 + (x1-x0)*t, y0 + (y1-y0)*t, z)
                knots.append((*point, z))
            polyline(knots, (24, 30, 45, 176))
    return result()

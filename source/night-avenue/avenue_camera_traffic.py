"""Two-way traffic and wet-road glints for an oblique view of the avenue."""
import math
from functools import lru_cache

import numpy as np
from PIL import Image

from avenue_lighting import _screen, _water
from avenue_sprites import load_stack
from avenue_traffic import FRAME_COUNT
from grand_trucks import TRUCK_SIZES, truck_lamps
from studio import SQUASH
from vehicles import CARS, RAMPS, RIM, VEHICLE_EMITTERS


# Endpoints are beyond the road's visible footprint at every camera yaw.
# The initial spacing is intentionally uneven, so cars occasionally pass in pairs.
START_Y = -250
LANES = (
    (180, -1056, (
        ("wagon", 175, -163, .98), ("teal", 173, -17, .91),
        ("taxi", 174, 95, .95), ("coupe", 173, 238, .91),
        ("ivory", 174, 448, .94), ("delivery", 174, 616, .99),
    )),
    (0, 1092, (
        ("ivory", 211, -210, .94), ("taxi", 209, -57, .95),
        ("teal", 209, 156, .91), ("delivery", 210, 333, .99),
        ("ivory", 211, 430, .94), ("coupe", 210, 615, .91),
        ("wagon", 210, 750, .98),
    )),
)


def traffic(camera, index):
    """Return visible and edge-crossing cars, sorted by their ground depth."""
    tick = index % FRAME_COUNT
    cars = []
    for heading, circuit, entries in LANES:
        distance = tick * circuit / FRAME_COUNT
        for kind, x, start, scale in entries:
            y = START_Y + (start - START_Y + distance) % abs(circuit)
            sx, sy = camera.float_point(x, y)
            if -80 <= sx < camera.width + 80 and -80 <= sy < camera.height + 80:
                cars.append((kind, sx, sy, (camera.yaw + heading) % 360, scale))
    return sorted(cars, key=lambda car: car[2])


@lru_cache(maxsize=None)
def _lamp_positions(kind):
    if kind in TRUCK_SIZES:
        return truck_lamps(kind)
    volume = load_stack(kind)
    _, depth, width = volume.shape[:3]
    rgb = volume[..., :3]
    fixtures = []
    for red, palette in enumerate((VEHICLE_EMITTERS[:3], VEHICLE_EMITTERS[3:6])):
        mask = np.logical_or.reduce([(rgb == color).all(axis=3) for color in palette])
        zz, yy, xx = np.nonzero(mask)
        for select in (xx < width / 2, xx >= width / 2):
            if select.any():
                fixtures.append((xx[select].mean() + .5 - width / 2,
                                 yy[select].mean() + .5 - depth / 2,
                                 zz[select].mean() + .5, bool(red)))
    return tuple(fixtures)


def _fixture_offsets(kind, angle, scale):
    radians = math.radians(angle)
    c, s = math.cos(radians), math.sin(radians)
    for dx, dy, z, red in _lamp_positions(kind):
        sx = scale * (c * dx - s * dy)
        sy = scale * (SQUASH * (s * dx + c * dy) + .52 * z)
        # Continuously interpolate the reflection strength around side-on views.
        facing = c * (-1 if red else 1)
        near = .5 + .5 * max(-1., min(1., facing / .55))
        yield sx, sy, red, near


def wheel_phase(frame, heading=0):
    """Quarter turns from the ground distance traveled in the 12-second circuit."""
    circuit = next(abs(length) for direction, length, _ in LANES if direction == heading % 360)
    revolutions = round(circuit / (SQUASH * math.tau * 3.6))
    return (round(frame * 4 * revolutions / FRAME_COUNT)) % 4


@lru_cache(maxsize=4 * len(CARS))
def car_volume(kind, phase):
    """One of four phases of the alloy spokes, with the original body and tires."""
    volume = load_stack(kind).copy()
    silver = np.array([tuple(bytes.fromhex(color[1:])) for color in RAMPS[RIM]], np.uint8)
    rim = np.logical_or.reduce([(volume[..., :3] == color).all(axis=3) for color in silver])
    zz, yy, xx = np.nonzero(rim)
    front_axle = (volume.shape[1] + CARS[kind].length) / 2 - 7 - .5
    rear_axle = volume.shape[1] - 1 - front_axle
    axle = np.where(yy < volume.shape[1] / 2, rear_axle, front_axle)
    angle = np.arctan2(zz - 3, yy - axle) + (phase % 4) * math.pi / 2
    # Two unequal spokes with a darker recess between them. The center cap is a
    # separate trim material and remains fixed under all four phases.
    alignment = np.cos(angle)
    tones = np.where(alignment > .68, 0, np.where(alignment < -.72, 1, 2))
    volume[zz, yy, xx, :3] = silver[tones]
    volume.flags.writeable = False
    return volume


def reflections(canvas, roster, index, camera=None):
    """Paint broken highlights on stationary puddles beneath the moving lamps."""
    width, height = canvas.size
    wetness, ripple = _water(width, height)
    for kind, x, y, angle, scale in roster:
        radians = math.radians(angle)
        # Local +Y points toward the front bumper. Project it onto the road
        # plane in the same basis used by the voxel renderer.
        fx, fy = -math.sin(radians), SQUASH * math.cos(radians)
        norm = math.hypot(fx, fy)
        fx, fy = fx / norm, fy / norm
        for ox, oy, red, near in _fixture_offsets(kind, angle, scale):
            lx, ly = x + ox, y + oy
            sign = -1 if red else 1
            ux, uy = sign * fx, sign * fy
            length = scale * (19 if red else 34)
            ex, ey = lx + ux * length, ly + uy * length
            x0 = max(0, math.floor(min(lx, ex) - 8))
            y0 = max(0, math.floor(min(ly, ey) - 8))
            x1 = min(width, math.ceil(max(lx, ex) + 9))
            y1 = min(height, math.ceil(max(ly, ey) + 9))
            if x1 <= x0 or y1 <= y0:
                continue

            yy, xx = np.ogrid[y0:y1, x0:x1]
            dx, dy = xx - lx, yy - ly
            along = dx * ux + dy * uy
            cross = dy * ux - dx * uy
            run = np.clip(along / length, 0, 1)
            if camera is None:
                water = wetness[y0:y1, x0:x1]
                wave = ripple[y0:y1, x0:x1]
            else:
                # Puddles stay on the same patch of asphalt as the camera turns.
                map_x, map_y = camera.ground_point(xx, yy)
                ix = np.rint(map_x).astype(int) % width
                iy = np.rint(map_y).astype(int) % height
                water = wetness[iy, ix]
                wave = ripple[iy, ix]
            jitter = wave * (.48 + .93 * run)
            spread = 1.4 + run * 2.4
            streak = np.exp(-((cross - jitter) / spread) ** 2)
            bloom = .15 * np.exp(-(cross / (spread * 1.8)) ** 2)
            falloff = (1 - run) ** 1.2 * np.clip((along + 3) / 3, 0, 1)
            energy = falloff * (water * streak + bloom)
            # The near bumper catches the stronger specular image in the water.
            # The far bumper still throws a beam beyond the vehicle silhouette.
            pigment = (250, 50, 43) if red else (255, 228, 170)
            area = (x0, y0, x1, y1)
            surface = np.asarray(canvas.crop(area), np.float32).copy()
            _screen(surface, energy[..., None] * pigment * (1.05 + .45 * near))
            canvas.paste(Image.fromarray(surface.round().astype(np.uint8)), (x0, y0))

"""CN Tower, an opaque, ground-first voxel solid facing map south (+Y).

Elevation uses 320 art pixels for 553.33 m. Heights on the main observation
pod follow 342/346/351/356 m and the upper viewing platform sits at 447 m.
See the operator's architectural diagram at https://www.cntower.ca/media/2226/download
and the three-armed, hexagonal slipform at https://www.cntower.ca/history .
The outside elevator glazing and LED treatment are documented at
https://www.cntower.ca/explore-the-tower . The rose/ivory lighting is an art
direction. Horizontal widths, the elevator cars and tiny lamp strips are
optically enlarged so the tapers and two separate pods survive sprite scale.
The solid depicts the tower itself. Its plaza and welcome pavilion belong to
the surrounding site. All coordinates here are exterior artistic proportions.
"""
from functools import lru_cache
import math

import numpy as np


HEIGHT = 320
WIDTH = 51
METRES_PER_VOXEL = 553.33 / HEIGHT
PLAN_SCALE = 1.18 / METRES_PER_VOXEL

CONCRETE = (153, 156, 177)
LIT_CONCRETE = (195, 184, 199)
SHAFT_SHADE = (106, 125, 150)
ROSE = (219, 109, 139)
LED = (255, 103, 126)
CLOUD = (221, 222, 223)
FASCIA = (151, 174, 191)
IRON = (44, 53, 73)
GLASS = (53, 87, 115)
TEAL = (100, 165, 185)
IVORY = (255, 221, 170)
MUTED_LIGHT = (217, 163, 125)
EMITTERS = (LED, IVORY)


def _hex(x, y, normal_offset):
    """Projection onto alternating outward face normals of the hexagonal shaft."""
    angles = np.radians(normal_offset + np.arange(6) * 60)
    return np.maximum.reduce([x * np.cos(a) + y * np.sin(a) for a in angles])


@lru_cache(maxsize=1)
def model():
    """Return the solid as uint8 [z, y, x, RGBA], with the antenna centred."""
    coordinates = (np.arange(WIDTH) - WIDTH // 2) / PLAN_SCALE
    x, y = np.meshgrid(coordinates, coordinates)
    radius = np.hypot(x, y)
    azimuth = (np.arctan2(y, x) + math.tau) % math.tau
    facet = _hex(x, y, -24)
    # The three outward-facing elevator bays alternate with the concrete fins.
    arms = np.radians([-84, 36, 156])
    local = [(x * np.cos(a) + y * np.sin(a),
              -x * np.sin(a) + y * np.cos(a)) for a in arms]
    glass_bays = [(-length, side) for length, side in local]
    shade_side = x + 0.56 * y > 1.5
    bright_side = x + 0.65 * y < -2
    structure = np.zeros((HEIGHT, WIDTH, WIDTH, 4), np.uint8)

    for z, layer in enumerate(structure):
        h = (z + .5) * METRES_PER_VOXEL

        def paint(mask, rgb):
            layer[mask] = (*rgb, 255)

        if h <= 451:
            # Keep the six faces continuous through both observation levels.
            core_radius = np.interp(h, (0, 338, 383, 451), (7.6, 6.5, 5.1, 4.4))
            core = facet <= core_radius
            paint(core, CONCRETE)
            paint(core & shade_side, SHAFT_SHADE)
            paint(core & bright_side, LIT_CONCRETE)

        if h < 342:
            # Radius follows a smooth, concave taper. Each foot has a flat tip
            # and a narrowing waist that leaves the elevator bay recessed.
            taper = (1 - h / 342) ** 1.55
            arm_reach = 6.8 + 23.0 * taper
            end_width = 3.3 + 1.6 * taper
            for along, side in local:
                half = end_width + np.maximum(0, arm_reach - along) * .13
                tip = arm_reach - np.maximum(0, np.abs(side) - end_width + .9) * .8
                section = (along > 1) & (along <= tip) & (np.abs(side) < half)
                paint(section, CONCRETE)
                paint(section & (side > .9), SHAFT_SHADE)
                paint(section & (side < -1), LIT_CONCRETE)
                paint(section & (along > tip - 1.7), ROSE)
            for along, side in glass_bays:
                glazing = (along >= 4) & (along <= 7.7) & (np.abs(side) <= 3.7)
                paint(glazing, GLASS if z % 5 else SHAFT_SHADE)
                paint(glazing & (side >= 1.8), TEAL)
                # Fixed elevator car positions for this approval frame.
                if 81 < h < 90 or 184 < h < 192:
                    paint(glazing & (np.abs(side) < 2.2), IVORY)

        if 311 <= h < 360:
            # Twelve radial brackets support the undercut below the pale radome.
            spoke = np.abs(np.sin(azimuth * 6)) < .32
            outer = float(np.interp(h, [311, 321, 331], [7, 17, 20]))
            paint((radius <= outer) & spoke, SHAFT_SHADE)
            if 318 <= h < 340:
                t = (h - 329) / 11
                half = 5.1 * math.sqrt(max(0, 1 - t*t))
                membrane = np.abs(radius - 15.6) <= half
                paint(membrane, CLOUD if h > 325 else FASCIA)
                paint(membrane & shade_side, (191, 196, 206))
            if 336 <= h < 360:
                r = float(np.interp(h, [336, 341, 347, 353, 356, 360],
                                    [18.2, 20.1, 21.8, 22.1, 21.1, 18.3]))
                disc = radius <= r
                color = IRON
                if 340 < h < 343 or 349 < h < 351 or 354.5 < h < 357:
                    color = FASCIA
                paint(disc, color)
                pane = np.floor(azimuth / math.tau * 24).astype(np.int16)
                if 343 <= h <= 349 or 351 <= h <= 354.5:
                    paint(disc, GLASS)
                    paint(disc & ((pane % 5 == 0) | (pane % 5 == 1)), MUTED_LIGHT)
                    paint(disc & (pane % 7 == 2), TEAL)
                    if 351 < h < 354.5:
                        paint(disc & (pane % 5 == 0), IVORY)
                    mullion = np.mod(azimuth / math.tau * 24, 1) < .21
                    paint(disc & mullion, IRON)
                if 355 <= h < 357.2:
                    paint(disc & (radius > r - 1.8), LED)

        if 358 <= h < 370:
            r = float(np.interp(h, [358, 361, 365, 369], [19.6, 18.1, 12.1, 8.2]))
            deck = radius <= r
            paint(deck, FASCIA if h < 364 else CONCRETE)
            paint(deck & shade_side, SHAFT_SHADE)
            if 358 < h < 361:
                paint(deck & (radius > r - 1.8), ROSE)
            if h < 365:
                seams = np.abs(np.sin(azimuth * 8)) < .11
                paint(deck & seams & (radius > 7), LIT_CONCRETE)

        if 437 <= h <= 454:
            # The small upper lookout is a separate flared collar beneath the mast.
            r = float(np.interp(h, [437, 443, 446, 448, 450, 454], [4.5, 7.9, 8.8, 8.8, 7.8, 3.7]))
            cap = radius <= r
            paint(cap, FASCIA if h < 446 or h > 450 else GLASS)
            if 445 < h <= 447.4:
                paint(cap & (np.floor(azimuth*10/math.pi).astype(int)%3 == 0), IVORY)
            if 448 < h < 450:
                paint(cap & (radius > r - 1.7), LED)

        if h >= 451:
            # Successive transmitter sleeves step inward. A two-voxel-wide
            # highlight near the top survives the diagonal oblique views.
            r = float(np.interp(h, [451, 480, 482, 513, 515, 538, 540, 553.33],
                                [4.35, 4.1, 3.3, 3.1, 2.25, 2.1, 1.4, 1.4]))
            r = max(r, 1.52)
            mast = radius <= r
            paint(mast, CLOUD)
            paint(mast & shade_side, FASCIA)
            if any(low < h < high for low, high in ((476,481),(506,512),(533,539),(547,553.33))):
                paint(mast, ROSE)
            if h > 550:
                paint(mast, LED)

    structure.flags.writeable = False
    return structure

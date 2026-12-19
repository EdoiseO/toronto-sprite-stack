"""Missing buildings south of Lake Shore Boulevard East, in survey metres.

Paired, site-specific geometry for three gaps in the City's roof polygons.
Aquabella crosses +2000 m, the end of the roof lookup, but fits entirely
inside the rendered ground. Do not index or extend the shared roof lookup.
Sources, dimensions and mapping conventions are in EAST-BAY.md.
"""
from typing import NamedTuple

import numpy as np

from orbit_materials import facade

from orbit_landmarks import Model


class Site(NamedTuple):
    name: str
    x: int
    y: int
    width: int
    depth: int
    top: int
    yaw: int = -25


QUAY = Site('Quay House', 1569, -249, 48, 58, 73)
AQUABELLA = Site('Aquabella', 2038, -310, 72, 68, 51)
BAYSIDE = Site('T3 Bayside I', 1974, -354, 70, 38, 46)

# © OpenStreetMap contributors, ODbL. Rounded to local metres with the
# same origin as orbit_detail. Close each outline from last vertex to first.
BAYSIDE_RING = ((1934, -356), (1951, -322), (2013, -353), (1997, -386))
QUAY_RING = ((1602, -235), (1559, -214), (1552, -230), (1535, -265), (1581, -279),
             (1581, -278), (1582, -276), (1583, -275), (1587, -265), (1592, -255),
             (1595, -250), (1601, -237))
AQUABELLA_RING = ((1991, -325), (2008, -333), (2017, -337), (2021, -329), (2024, -322),
                  (2027, -314), (2030, -307), (2034, -299), (2040, -302), (2040, -303),
                  (2048, -307), (2055, -310), (2062, -314), (2074, -319), (2081, -304),
                  (2084, -297), (2073, -292), (2066, -288), (2059, -285), (2051, -281),
                  (2037, -273), (2030, -269), (2022, -266), (2017, -273), (2013, -281),
                  (2009, -288), (2006, -295), (2003, -303), (1999, -310))


def reserve(name, heights, x, y):
    """No previous plates on these parcels. Keep both existing passes intact."""
    return heights


def _plate(site, ring):
    """Sample the surveyed perimeter in the local axes of each facade."""
    model = Model(site.width+2, site.depth+2, site.top)
    angle = np.deg2rad(site.yaw)
    c, s = np.cos(angle), np.sin(angle)
    x = site.x + c*model.x - s*model.y
    y = site.y + s*model.x + c*model.y
    mask = np.zeros(x.shape, bool)
    x0, y0 = ring[-1]
    for x1, y1 in ring:
        if y0 != y1:
            mask ^= ((y0 > y) != (y1 > y)) & (x < x0 + (x1-x0)*(y-y0)/(y1-y0))
        x0, y0 = x1, y1
    return model, mask


def _edge(mask):
    return mask & ~(np.roll(mask, 1, 0) & np.roll(mask, -1, 0)
                    & np.roll(mask, 1, 1) & np.roll(mask, -1, 1))


def _roof(model, mask, floor, height):
    """Recessed lift housings, louvres and paired roof fans."""
    x, y, a, c = model.x, model.y, model.cells, model.colour
    dark, zinc = c(0x42535f, 0x152434), c(0x9ca8aa, 0x344357)
    grille, gravel = c(0x6a7b83, 0x1f3042), c(0x838c91, 0x253347)
    a[floor:height-1, mask] = grille
    a[floor:height-1, mask & ((x+y) % 5 < 1)] = zinc
    a[height-2, mask] = gravel
    a[height-2, _edge(mask)] = zinc
    cx = x[mask].mean()
    cy = y[mask].mean()
    banks = (-8, 8) if mask.sum() > 600 else (0,)
    for offset in (-4, 4):
        for shift in banks:
            u, v = x-cx-offset, y-cy-shift
            a[height-1, mask & (abs(u) < 3) & (abs(v) < 3)] = zinc
            a[height-1, mask & (u*u+v*v < 5)] = dark


def _apartments(model, levels, heights, *, white):
    """Fixed groups of rooms, horizontal shadow gaps and setback planting."""
    x, y, a, c = model.x, model.y, model.cells, model.colour
    pane, sky = c(0x34566e, 0x102337), c(0x7299ad, 0x203b4e)
    pale, grey = c(0xd9dcda, 0x34475c), c(0x909da1, 0x263449)
    mullion, roof = c(0x344758, 0x111e2f), c(0x8a9298, 0x273749)
    warm, cool = c(0x8eaab3, 0xffcd92), c(0x799aae, 0xb0d2ec)
    plant = c(0x59764d, 0x152d2e)
    for level, (start, end) in enumerate(zip(levels, levels[1:])):
        plate = heights >= end
        # Horizontal parts of the L and the projecting balcony edges have
        # their own bays. Preserve continuous panes around each turn.
        along = np.where(np.roll(plate, 1, 1) & np.roll(plate, -1, 1), x, y)
        bay = np.floor(along/4).astype(int)
        group = (bay*97 + (x < 0)*23 + (y > 4)*57 + level*79 + 401) % 991
        light = (group*group*13 + group*17) % 101
        row = a[start]
        row[plate] = pane
        row[plate & ((bay+3*level) % 7 < 3)] = sky
        row[plate & (light < (39 if level == 0 else 13))] = warm
        row[plate & (light < 3)] = cool
        row[plate & (along % 4 < 1)] = mullion
        if white:
            row[plate & (along % 11 < 1)] = pale
        else:
            # Quay House divides white from silver diagonally on the north.
            row[plate & (along % 8 < 1)] = grey
            row[plate & (along % 8 < 1) & (x+level*2 < 18)] = pale
        a[start+1:end-1, plate] = row[plate]
        a[end-1, plate] = pale
        if not white:
            a[end-1, plate & (x+level*2 > 18)] = grey
        terrace = heights == end
        a[end-1, terrace & ~_edge(plate)] = roof
        if end >= 15 and end < levels[-1]:
            a[end, terrace & _edge(plate) & (along % 7 < 4)] = plant

def _quay():
    model, mask = _plate(QUAY, QUAY_RING)
    x, y, a, c = model.x, model.y, model.cells, model.colour
    # Leave the middle-right courtyard at the third floor. The southern
    # wing terraces out at level 12 and opens the upper L to the harbour.
    levels = (0, 5, 9, *range(12, 65, 3), 67)
    height = np.where(mask, 9, 0)
    lower = mask & ((x < -3) | (y < -7) | (y > 8))
    height[lower] = 18
    height[lower & (y < 23)] = 36
    upper = mask & ((x < -5) | (y < -8)) & (y < 14) & (x > -22)
    height[upper] = 67
    _apartments(model, levels, height, white=False)
    # Projected diagonal slabs turn toward the lower Queens Quay wing.
    balcony = mask & (y > 22) & (y < 23+(x % 9)/3)
    a[20:36:3, balcony] = c(0xdeddd4, 0x415161)
    a[:5, mask & (x < -19) & (y < -20)] = 0
    a[:5, (x+21)**2 + (y+24)**2 < 1.5] = c(0xc0b4a4, 0x56473f)
    a[5, mask & (y < -18) & (x < -16)] = c(0xb58d69, 0x583d30)
    # The stepped front terrace and the enclosed courtyard read as two
    # different outdoor rooms when seen from the wider aerial view.
    a[35, (x > 0) & (x < 20) & (y > 12) & (y < 19)] = c(0xc1a37d, 0x403538)
    a[9, (x > 1) & (x < 17) & (abs(y) < 4)] = c(0x6e855a, 0x192f2e)
    plant = upper & (abs(x+3) < 15) & (abs(y+16) < 6)
    plant |= upper & (abs(x+14) < 5) & (abs(y+3) < 10)
    _roof(model, plant, 67, QUAY.top)
    return model


def _aquabella():
    model, mask = _plate(AQUABELLA, AQUABELLA_RING)
    x, y, a, c = model.x, model.y, model.cells, model.colour
    # The north-west end steps down into the amenity deck. The second
    # peak rises along the east arm. Offset the two faces of each terrace.
    levels = (0, *range(6, 46, 3))
    west = np.maximum(0, np.floor((21-y)/5)) * 3
    east = np.maximum(0, np.floor((x+9)/4.5)) * 3
    height = np.maximum(21 + np.minimum(west, 24), 21 + np.minimum(east, 21))
    height[(y > 23) & (x > 7)] -= 3
    height[(x < -30) & (y > -10) & (y < 11)] -= 3
    height = np.where(mask, height, 0)
    _apartments(model, levels, height, white=True)
    # Low parapets surround the pool. Keep the longest view to the water
    # open across Aitken Place Park, inside the crook of the L.
    deck = mask & (height == 21)
    a[20, deck & (abs(y-21) < 6) & (abs(x+16) < 11)] = c(0xc4ac88, 0x423735)
    a[20, deck & (abs(y-21) < 4) & (abs(x+16) < 8)] = c(0x339aab, 0x176676)
    a[20, deck & (abs(y-22) < 3) & (abs(x+16) < 7)] = c(0x53b5c4, 0x297a85)
    a[21, deck & (y > 29) & (x % 5 < 2)] = c(0xdbdcd5, 0x475867)
    nw = (height == 45) & (abs(x+21) < 10) & (abs(y+26) < 5)
    se = (height == 42) & (abs(x-29) < 6) & (abs(y-16) < 5)
    _roof(model, nw, 45, AQUABELLA.top)
    _roof(model, se, 42, 46)
    return model


def _bayside():
    model, mask = _plate(BAYSIDE, BAYSIDE_RING)
    x, y, a, c = model.x, model.y, model.cells, model.colour
    timber, beam = c(0xb4865e, 0x805543), c(0x746555, 0x432f28)
    glass, pale = c(0x335570, 0x0d2539), c(0x628998, 0x1d354d)
    joint, concrete = c(0x435363, 0x17273a), c(0xababab, 0x334354)
    lobby, warm = c(0x83a5af, 0xf4c591), c(0x7ca0b6, 0xe2c8aa)
    along = np.where(abs(x) < 33, x, y)
    # Alternate the projecting bays. The double-height lounge sits inside
    # a stair-step reveal in the curtain wall above the retail level.
    for floor in range(10):
        start = 0 if floor == 0 else 2+4*floor
        end = 6+4*floor
        plate = mask.copy()
        if floor == 0:
            plate &= (abs(x) < 33) & (abs(y) < 17)
        if floor == 9:
            plate &= (x < 20) & (y < 16)
        crease = np.abs(along//6) + floor
        plate &= ~((abs(y) >= 17) & (crease % 4 < 2))
        lounge = plate & (abs(x+3*floor) < 9) & (floor in (1, 2))
        row = a[start]
        row[plate] = glass
        row[plate & (crease % 5 < 2)] = pale
        row[plate & ((along//9 - 3*floor) % 11 < 2)] = warm
        row[plate & ((floor == 0) | lounge)] = lobby
        row[plate & (along % 3 < 1)] = joint
        row[plate & (along % 6 < 1)] = timber
        a[start+1:end-1] = row
        a[end-1, plate] = beam
        a[end-1, lounge] = glass if floor == 1 else timber
    plant = mask & (abs(x+6) < 22) & (abs(y+1) < 13)
    a[41, plant] = concrete
    _roof(model, plant, 42, BAYSIDE.top)
    a[37, mask & (x > 21) & (abs(y) < 15)] = c(0xa5a298, 0x303744)
    a[38, mask & (x > 30) & (abs(y) < 14) & (y % 6 < 4)] = c(0x55704e, 0x162d2d)
    return model


BUILDINGS = ((QUAY, _quay), (BAYSIDE, _bayside), (AQUABELLA, _aquabella))


def add(mesh, placement):
    for site, build in BUILDINGS:
        with facade(mesh, 'office' if site is BAYSIDE else 'home'):
            build().emit(mesh, placement, site.x, site.y, yaw=site.yaw)

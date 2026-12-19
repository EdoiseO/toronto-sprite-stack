"""CityPlace, Front West and the waterfront in local survey metres.

Each project has a stepped section and a night material. Retain the City's
occupied cells at street level, including the holes for side streets. See
CITYPLACE.md for the sources and limits of this architectural study.
"""
from typing import NamedTuple

import numpy as np

from orbit_materials import facade

from orbit_landmarks import Model


class Site(NamedTuple):
    address: str
    x: int
    y: int
    width: int
    depth: int
    base: int
    top: int
    yaw: int
    family: str


SITES = (
    # address                       x    y    w   d  base  top  yaw  family
    Site('361 Front',             -348, -52,  40, 29,   14,  98,  31, 'matrix'),
    Site('373 Front',             -396, -35,  40, 29,   14,  86, -64, 'matrix'),
    Site('381 Front',             -446, -18,  24, 32,   14,  86, -16, 'apex'),
    Site('397 Front',             -497,  -8,  39, 24,   14, 110, -16, 'apex'),
    Site('81 Navy Wharf',         -351, 133,  24, 44,   12, 110, -16, 'optima'),
    Site('10 Navy Wharf',         -382, 238,  30, 33,   14, 124, -16, 'estates'),
    Site('35 Mariner',            -402, 320,  32, 36,   12, 154, -16, 'estates'),
    Site('3 Navy Wharf',          -310, 246,  32, 26,   14,  84, -16, 'estates'),
    Site('5 Mariner',             -262, 312,  27, 38,   12, 112, -16, 'estates'),
    Site('250 Queens Quay',        167, 348,  19, 40,   12,  62, -13, 'point'),
    Site('260 Queens Quay',        113, 360,  19, 40,   12,  90, -13, 'point'),
    Site('270 Queens Quay',         56, 374,  19, 40,   12,  92, -13, 'point'),
    Site('230 Queens Quay',        241, 329,  30, 30,   12,  82, -16, 'riviera'),
    Site('228 Queens Quay',        299, 316,  30, 30,   12,  82, -16, 'riviera'),
    Site('218 Queens Quay',        376, 299,  36, 30,   14,  94, -13, 'waterclub'),
    Site('208 Queens Quay',        452, 282,  36, 30,   14, 120, -13, 'waterclub'),
    Site('8 York',                 495, 226,  36, 30,   14, 120,  77, 'waterclub'),
)

# The buildings at 340 and 352 Front each turn a corner. Treat their
# lower rear roofs separately so the long frontage steps down to Wellington.
WEST_SITES = (
    Site('310 Front',            -264, -154,  36, 44,    2,  39, -16, 'office'),
    Site('320 Front',            -302, -188,  54, 34,    2,  67, -16, 'office'),
    Site('330 Front',            -316, -139,  36, 44,    2,  53, -16, 'office'),
    Site('352 Front',            -414,  -95,  43, 22,   14,  82, -16, 'fly'),
    Site('352 Front return',     -412, -122,  20, 30,   14,  70, -16, 'fly'),
    Site('20 Blue Jays Way',     -370, -108,  36, 21,   14,  80, -16, 'element'),
    Site('20 Blue Jays Way return', -370, -137,  19, 35,   14,  70, -16, 'element'),
    Site('25 Telegram Mews',     -586,  173,  35, 28,   14, 143, -16, 'montage'),
    Site('4K Spadina',           -527,  180,  23, 72,   14,  58, -16, 'neo'),
    Site('King Blue north',      -347, -380,  33, 26,   24, 154, -16, 'king'),
    Site('King Blue south',      -380, -339,  25, 28,   24, 141, -16, 'king'),
    Site('15 Mercer',            -247, -338,  25, 23,   28, 157, -16, 'nobu'),
    Site('35 Mercer',            -286, -327,  25, 23,   28, 157, -16, 'nobu'),
    Site('55 Mercer',            -359, -304,  32, 23,   22, 156, -16, 'mercer'),
)

# The day bake groups split owners differently from the supplementary survey.
# A bounds check leaves outlying geometry alone, including group extensions.
# x0, x1, y0, y1, retained base in metres, City IDs, baked labels.
_PARCELS = (
    (-425, -315, -86, 12, 14, (460738,), ('Matrix East / Matrix West',)),
    (-529, -422, -48, 23, 14, (460771,), ('Apex East / Apex West',)),
    (-374, -283, 84, 174, 12, (460732, 460733, 951778), ('Optima',)),
    (-454, -353, 205, 295, 14, (460692,), ('Harbour View Estates 1',)),
    (-427, -376, 294, 347, 12, (460736,), ('Harbourview Estates 2',)),
    (-345, -256, 216, 270, 14, (460731,), ('Harbourview Estates 3a',)),
    (-386, -240, 275, 341, 12, (447862, 460728), ('Harbourview Estates',)),
    (31, 191, 321, 406, 12, (461096,), ()),
    (209, 325, 278, 355, 12, (461093,), ()),
    (338, 531, 190, 327, 14, (461191,), ()),
    (327, 472, 192, 296, 2, (461190,), ()),
    (51, 148, 404, 491, 12, (461095,), ()),
    (144, 199, 405, 493, 2, (461094,), ()),
    (-350, -230, -220, -106, 2, (460742,), ()),
    (-450, -344, -165, -66, 14, (460737, 460770), ()),
    (-615, -495, 130, 255, 14, (460690,), ()),
    (-415, -315, -405, -315, 24, (460763,), ()),
    (-314, -218, -361, -302, 28, (460750,), ()),
    (-395, -315, -329, -276, 22, (460765,), ()),
)
_LOTS = {}
for _x0, _x1, _y0, _y1, _base, _ids, _names in _PARCELS:
    for _label in (*_names, *(f'{p} {i}' for i in _ids for p in ('Survey block', 'City tower'))):
        _LOTS[_label] = (_x0, _x1, _y0, _y1, _base)


def reserve(name, heights, x, y):
    """Lower only the selected roofs, never rasterise a new ground footprint."""
    if name not in _LOTS:
        return heights
    x0, x1, y0, y1, base = _LOTS[name]
    take = (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1) & (heights > base)
    if name in ('Harbour View Estates 1', 'Survey block 460692', 'City tower 460692'):
        # 9 Spadina is a separate loft wing on the western edge.
        take &= heights > 32
    lowered = np.where(take, np.array(base, dtype=heights.dtype), heights)
    # The coarser two-metre cells would otherwise stick out through the
    # shop windows. Trim only the strips occupied by the new frontages.
    if name.endswith(('461093', '460771', '460690')) or name == 'Apex East / Apex West':
        from orbit_roofs import local
        u, v = local(x, y, 0, 0)
        if name.endswith('461093'):
            front = (v > 398) & ((abs(u-141) < 15) | (abs(u-201) < 15))
            front |= (abs(u-171) < 13) & (v > 375)
        elif name.endswith('460690'):
            front = (u > -544.5) & (abs(v-28) < 35)
        else:
            front = v < -153
        lowered[take & front] = 0
    elif name.endswith('461191'):
        # Waterclub runs along the shallower 13-degree street alignment.
        u = .97437*(x-435) - .22495*(y-258)
        v = .22495*(x-435) + .97437*(y-258)
        lowered[take & (v > 42) & (abs(u+16) < 72)] = 0
    return lowered


# Day glass / reflected sky / slab / frame. The orbit glass pass keys on cool
# RGB values. Keep concrete piers and champagne-coloured mullions neutral.
_PALETTES = {
    'matrix':    (0x416575, 0x7ca6ac, 0xb2c4c6, 0xe0e3d8),
    'apex':      (0x405f78, 0x7da3b7, 0x879eac, 0xc6caca),
    'optima':    (0x315776, 0x6c99b4, 0xb6c8d0, 0xe0e2e1),
    'estates':   (0x395e71, 0x7297a9, 0x9aabb5, 0xced3d0),
    'point':     (0x374b5f, 0x718c9a, 0xbfae95, 0xd8c7ad),
    'riviera':   (0x3d6372, 0x80a7ae, 0xa9bfc0, 0xe4dfd0),
    'waterclub': (0x32586c, 0x6d98a0, 0x90b2b6, 0xdadede),
    'fly':       (0x38586d, 0x7493a6, 0xa2b1b6, 0xd8d8d2),
    'element':   (0x395f77, 0x81a5b9, 0x9faeb1, 0xe1e3dd),
    'montage':   (0x335c70, 0x719ca3, 0x8c9da3, 0xd7dcd7),
    'neo':       (0x436875, 0x80a5af, 0x859fa6, 0xe3e4dc),
    'king':      (0x2f4b65, 0x608296, 0x778690, 0xbac8d0),
    'nobu':      (0x27354e, 0x4c6a83, 0x69584d, 0xb78156),
    'mercer':    (0x304761, 0x67899c, 0x9e5444, 0xe0ddd2),
}


def _profile(site, x, y):
    """Wall, projected balconies and piers in each building's own frame."""
    w, d = site.width/2, site.depth/2
    u, v = abs(x)/w, abs(y)/d
    # Cut the corners in plan so they survive a rotation.
    wall = (u <= 1) & (v <= 1) & (u+v < 1.8)
    balcony = (v > .9) & (v < 1.15) & (u < .49)
    piers = (u > .76) & (v > .76)
    if site.family == 'matrix':
        # Two diagonally opposed oval towers with rails at the ends.
        wall = u*u+v*v < 1
        balcony = (u > .79) & (u < 1.04) & (v < .27)
        piers = (v > .72) & (abs(u-.42) < .05)
    elif site.family == 'apex':
        # Opposing curved curtain walls with square returns at the rail cut.
        if site.width > site.depth:
            wall = (v < 1-.24*u**2) & (u < 1)
            balcony = (u < .42) & (v > .85) & (v < 1.1)
        else:
            wall = (u < 1-.28*v**2) & (v < 1)
            balcony = (v < .34) & (u > .85) & (u < 1.1)
        piers = ((v > .73) & (u > .61)) | ((x < -w+2) & (v < .16))
    elif site.family == 'optima':
        # Narrow blue prow facing the stadium, broad window bays on the west.
        wall = (x < w-6*v*v) & (x > -w+3*v**6) & (v < 1)
        balcony = (x < -w+2) & (x > -w-1) & (abs(v-.44) < .16)
        piers = ((x < -w+3) & (v < .21)) | ((v > .91) & (u < .45))
    elif site.family == 'estates':
        if site.address == '5 Mariner':
            wall = u**2.3 + v**2.8 < 1.06
        elif site.address == '3 Navy Wharf':
            wall &= y > x*.5-10
        else:
            wall = (u <= 1) & (y <= d-4*u*u) & (y > -d+2*(u > .65))
        balcony = (abs(u-.95) < .14) & (abs(v-.52) < .17)
        if site.address == '3 Navy Wharf':
            balcony &= y > x*.5-9
        piers = ((v > .8) & (abs(x) < 1.1)) | ((u > .8) & (abs(y) < 2))
    elif site.family == 'point':
        # The 1980s precast towers have projecting window bays.
        wall = ((u < .92) & (v < .87)) | ((u < .55) & (v < 1))
        wall |= (u < 1) & (abs(v-.46) < .18)
        balcony = np.zeros_like(wall)
        piers = ((u > .68) & ((v < .12) | (v > .7))) | ((v > .86) & (u > .37))
    elif site.family == 'riviera':
        wall &= ~((y < -10) & (u < .45))
        balcony = ((u > .82) & (u < 1.1) & (v < .27)) | ((y > 12) & (y < 17) & (u < .37))
        piers = ((u > .6) & (v > .6)) | ((y < -6) & (abs(x) < 1))
    elif site.family == 'waterclub':
        # A second rounded bay gives the water-facing arc a narrower back.
        wall = u*u + ((y-2)/13)**2 < 1
        wall |= ((x+1)/10)**2 + ((y+6)/9)**2 < 1
        balcony = (y > 10) & (y < 16) & (u < .62)
        piers = (v > .4) & (abs(u-.58) < .04)
    elif site.family in ('fly', 'element'):
        wall = (u <= 1) & (v <= 1)
        if site.width > site.depth:
            # Element curves into Blue Jays Way. Fly steps back on its
            # west end for the path to Clarence Square.
            if site.family == 'element':
                wall &= np.maximum(x-7, 0)**2 + np.maximum(y+1, 0)**2 < 121
            else:
                wall &= (x > -w+3) | (y > -d+5)
            balcony = (y > d-1) & (y < d+1.5) & (u < .72)
        else:
            balcony = (u > .92) & (abs(x) < w+1.5) & (v < .7)
        piers = ((u > .84) & (v < .09)) | ((v > .8) & (abs(u-.5) < .06))
    elif site.family in ('montage', 'neo'):
        wall = (u <= 1) & (v <= 1)
        if site.family == 'neo':
            wall &= (abs(y) < d-8) | (x > -3)
            balcony = (x > w-1) & (x < w+1.5) & (v < .76)
            piers = ((x > 0) & (v > .96)) | (abs(y) < 1.5)
        else:
            wall &= (v < .8) | (u < .65)
            balcony = (abs(y) < d+1.5) & (v > .78) & (u < .9)
            piers = (v > .55) & (abs(u-.6) < .06)
    elif site.family == 'king':
        wall = (u <= 1) & (v <= 1) & ((v < .86) | (x > -w+6))
        balcony = (abs(y) < d+1.5) & (v > .84) & (x > 0) & (u < 1)
        piers = (v > .8) & (abs(x) < 1)
    elif site.family == 'nobu':
        # Mirrored angular bays above the former industrial frontage.
        toward = x if site.address == '35 Mercer' else -x
        wall = (u <= 1) & (v <= 1) & (toward+y < w+d-7)
        wall &= toward+y > -w-d+3
        balcony = np.zeros_like(wall)
        piers = (((toward+y > w+d-9) & (x % 5 < 1)) | (toward+y < -w-d+5)
                 | ((v > .82) & (abs(x) < 1)))
    elif site.family == 'mercer':
        wall = (u < 1) & (v <= 1)
        balcony = (v < .73) & (x > w-1) & (x < w+1.5)
        piers = (x*y > 0) & ((u > .91) | (v > .9)) & (u+v > 1.36)
    return wall, balcony & ~wall, piers & wall


def _edge(wall):
    return wall & ~(np.roll(wall, 1, 0) & np.roll(wall, -1, 0)
                    & np.roll(wall, 1, 1) & np.roll(wall, -1, 1))


def _crown(site, model, start, cap, trim, frame, dark):
    """Step back service floors and add small cooling banks and lift rooms."""
    a, x, y, c = model.cells, model.x, model.y, model.colour
    gravel = c(0x849198, 0x273749)
    mesh = c(0x62747d, 0x1d3043)
    lamp = c(0xc2cecb, 0x7fa4bd)
    fan = c(0x3d515a, 0x132437)
    a[start-1, cap] = gravel
    a[start-1, _edge(cap)] = frame
    # The plant screens follow the ridge of each facade, preserving terraces.
    if site.family == 'matrix':
        screen = (x/14)**2 + (y/9)**2 < 1
    elif site.family == 'apex':
        screen = (abs(x) < 7) & (abs(y) < 7)
        screen |= (abs(y+2) < 4) & (abs(x) < site.width*.38)
    elif site.family == 'optima':
        screen = (abs(x+1) < 7) & (abs(y) < 15)
    elif site.family == 'estates':
        screen = (abs(x) < 5) & (abs(y) < site.depth*.41)
        screen |= (abs(y-1) < 5) & (abs(x) < site.width*.35)
    elif site.family == 'point':
        screen = (abs(x) < 6) & (abs(y) < 12)
    elif site.family == 'riviera':
        screen = (abs(y-2) < 9) & (abs(x) < 7)
    elif site.family == 'office':
        # Relatively broad plant enclosures match the three mapped roofs.
        if site.address == '320 Front':
            screen = (abs(x) < 14) & (abs(y+2) < 12) & (abs(x)+y < 20)
        else:
            screen = (abs(x) < 13) & (abs(y) < 14) & (abs(x)+abs(y) < 19)
    elif site.family in ('fly', 'element'):
        if site.width > site.depth:
            offset = 4 if site.family == 'element' else -4
            screen = (abs(x-offset) < 12) & (abs(y) < 7) & (abs(x-offset)+abs(y) < 16)
        else:
            screen = (abs(x) < 6) & (abs(y+3) < 11)
    elif site.family == 'neo':
        screen = (abs(x) < 6) & (abs(y) < 29) & ((y < 9) | (y > 15))
    elif site.family in ('montage', 'king', 'mercer'):
        screen = (abs(x+1) < site.width*.38) & (abs(y) < site.depth*.31)
    elif site.family == 'nobu':
        screen = cap & (abs(x) < 11) & (abs(y) < 9)
    else:
        screen = ((x-2)/10)**2 + ((y+5)/8)**2 < 1
    screen &= cap
    a[start:-1, screen] = trim
    a[start+1:-2, screen] = mesh
    a[start+1:-2, screen & ((x+y) % 4 < 1)] = trim
    a[-2, screen] = frame
    if site.family in ('matrix', 'waterclub', 'optima'):
        # Short strips only on the service floor lips.
        a[-2, screen & (y > 0) & (abs(x) < 8)] = lamp
    a[-1, screen & (abs(x+1) < 4) & (abs(y+2) < 3)] = gravel
    a[-1, screen & (abs(x+1) < 3) & (abs(y+2) < 2)] = mesh
    # One or two banks on a clear part of each roof.
    along = site.depth > 31 and site.family != 'estates'
    for sign in (-1, 1):
        dx, dy = (x, y-9*sign) if along else (x-5*sign, y-1)
        housing = screen & (abs(dx) < 2.6) & (abs(dy) < 2.6)
        a[-1, housing] = trim
        a[-1, housing & (dx*dx+dy*dy < 5)] = fan
        a[-1, housing & (dx*dx+dy*dy < 1)] = dark


def _office(mesh, placement, site):
    """Front West offices. Eight, sixteen and twelve floors around the drum."""
    # Sample at half metres to separate the small charcoal joint from
    # the pale stone and the pair of inset mullions.
    model = Model(2*site.width+4, 2*site.depth+4, 2*(site.top-site.base), .5)
    x, y, a, c = model.x, model.y, model.cells, model.colour
    w, d = site.width/2, site.depth/2
    block = (abs(x) < w) & (abs(y) < d)
    if site.address == '320 Front':
        block &= abs(x)+y < w+1
        floors = 16
    else:
        inward = -x if site.address == '310 Front' else x
        block &= (inward+abs(y) < w+d-13) & (abs(x)/w+abs(y)/d < 1.84)
        floors = 8 if site.address == '310 Front' else 12
    # Run the bays along each surface, including the two chamfered ends.
    # A four-metre window has two narrow mullions and three panes.
    lateral, end = abs(x) > w-.5, abs(y) > d-.5
    diagonal = (abs(x)-abs(y)) / np.sqrt(2)
    run = np.where(lateral, y, np.where(end, x, diagonal))
    column = np.floor(2*run).astype(int)
    stone, ledge = c(0xb8bcb7, 0x303d4e), c(0xc9cbc1, 0x354355)
    joint, sill = c(0x696e70, 0x192639), c(0x969d99, 0x28384c)
    steel, rail = c(0x455a61, 0x132638), c(0x466168, 0x1c3240)
    pane, sky = c(0x527379, 0x14283a), c(0x63868a, 0x203546)
    warm, cool = c(0x58777e, 0xf2c597), c(0x5a7b82, 0xb6d9e5)
    dark = c(0x4e6e75, 0x112337)
    edge = _edge(block)
    opening = edge & (column % 10 < 8)
    divider = opening & np.isin(column % 10, (2, 5))
    # The same panes are coloured for day and night. Room occupancy changes
    # emission without changing the daytime pattern of reflections.
    start = len(a)-12
    cuts = np.rint(np.linspace(0, start, floors+1)).astype(int)
    for floor, (lo, hi) in enumerate(zip(cuts, cuts[1:])):
        bay = column//10 + 2*(y > 0) + 7*(x > 0)
        group = bay*79 + floor*57 + site.x
        level = (group*group*11 + group*31) % 101
        row = a[lo]
        row[block] = stone
        row[opening] = pane
        row[opening & ((bay + floor//5) % 6 < 2)] = sky
        row[opening & (level < 12)] = warm
        row[opening & (((bay//2 + 5*floor + site.y) % 17) == 1)] = cool
        row[divider] = steel
        a[lo+1:hi-2] = row
        a[hi-4, opening & ~divider] = rail
        a[hi-3, opening & (level > 72) & ~divider] = dark
        a[hi-2, block] = sill
        a[hi-2, block & ~opening] = stone
        a[hi-1, block] = ledge
        a[hi-1, edge & (column % 10 == 9)] = joint
    _crown(site, model, start, block, stone, ledge, steel)
    model.emit(mesh, placement, site.x, site.y, site.base, site.yaw)


def _tower(mesh, placement, site):
    if site.family == 'office':
        _office(mesh, placement, site)
        return
    model = Model(site.width+6, site.depth+6, site.top-site.base)
    x, y, a, c = model.x, model.y, model.cells, model.colour
    glass, sky, band, frame = _PALETTES[site.family]
    pane, reflected = c(glass, 0x112238), c(sky, 0x1e374a)
    trim, pier = c(band, 0x2b4054), c(frame, 0x394861)
    brick = c(0xa64938, 0x632f36)
    rib = c(0x316987, 0x1a3d59)
    joint = c(0x354b5a, 0x111d2c)
    warm, cool = c(0x89a3ae, 0xffce97), c(0x7599ad, 0xb4dbf0)
    blind, dim = c(0xb3c4c6, 0x596070), c(0x597989, 0x946b4a)
    wall, balcony, piers = _profile(site, x, y)
    # One metre per cell. Project selected slab edges beyond recessed glass,
    # while keeping wide bays grouped into rooms rather than random specks.
    transverse = abs(x)/site.width > abs(y)/site.depth
    run = np.where(transverse, y, x)
    cross = np.where(transverse, x, y)
    face = 2*transverse + (cross > 0)
    seed = abs(site.x*17 + site.y*29)
    bay = ((run + seed) // 4).astype(int)
    perimeter = _edge(wall)
    # Narrow blue vertical bays divide Waterclub's white balcony fronts.
    if site.family == 'waterclub':
        fins = (y > 5) & (abs(abs(x) % 6-3) < 1)
    return_edge = perimeter & ((run + seed) % 4 < 1)
    if site.family == 'point':
        return_edge |= perimeter & transverse & ((run + seed) % 4 < 2)
    rim = trim if site.family == 'point' else joint
    tint = (bay*7 + face*19 + seed) % 11
    start = len(a)-6
    cap = wall
    # Remove up to two floors of the perimeter on the terrace levels.
    for k in range(0, start, 3):
        if k >= start-6:
            a[k-1, cap] = trim
            cap = wall & ~perimeter
            if site.family == 'waterclub':
                cap &= y < 8 if k >= start-3 else y < 12
            if site.family == 'estates':
                cap &= abs(x) < site.width*.43
        floor = k//3
        # Keep the window lighting fixed to each apartment.
        group = (bay*97 + face*157 + floor*73 + seed) % 4093
        light = (group*group*13 + group*41 + floor*11) % 101
        row = a[k]
        row[cap] = pane
        row[cap & (tint < 5)] = reflected
        row[cap & (light < 3)] = cool
        row[cap & (light >= 3) & (light < 16)] = warm
        row[cap & (light >= 16) & (light < 21)] = dim
        row[cap & (light >= 21) & (light < 26)] = blind
        row[cap & return_edge] = rim
        row[cap & piers] = pier
        if site.family == 'waterclub':
            row[cap & fins] = rib
            if k < start-6:
                row[balcony & fins] = rib
        elif site.family == 'nobu':
            row[cap & (abs(x) > site.width*.42) & (y % 6 < 1)] = pier
        elif site.family == 'mercer':
            row[cap & piers] = np.where(light[cap & piers] < 16, warm, reflected)
            row[cap & piers & ((run % 4 < 1) | (abs(run) < 5))] = pier
        slab = k+2
        a[k+1:min(slab, start)] = row
        if slab < start:
            a[slab, cap] = trim
            a[slab, cap & piers] = pier
            if k < start-6:
                a[slab, balcony] = brick if site.family == 'neo' else pier
                if site.family == 'waterclub':
                    a[slab, (balcony | cap) & fins] = rib
                if site.family == 'neo':
                    a[slab, cap & (x > site.width/2-1)] = brick
    _crown(site, model, start, cap, trim, pier, joint)
    if site.family == 'optima':
        # Three different survey owners meet under this building. Carry a
        # recessed glazed lobby through the narrow gaps in their shared base.
        lobby = Model(site.width+6, site.depth+6, site.base)
        lobby.ink = model.ink
        inset = wall & ~perimeter
        lobby.cells[:, inset] = pane
        lobby.cells[1:5, inset & (y % 7 < 4)] = warm
        lobby.cells[5::3, inset] = trim
        lobby.cells[:, inset & (y % 7 < 1)] = pier
        lobby.emit(mesh, placement, site.x, site.y, yaw=site.yaw)
    model.emit(mesh, placement, site.x, site.y, site.base, site.yaw)


def _waterfront(mesh, placement):
    """Rees and Simcoe slips. Low pitched warehouse and the pool court."""
    shed = Model(24, 68, 13)
    x, y, a, c = shed.x, shed.y, shed.cells, shed.colour
    brick, blue = c(0x9c5741, 0x402637), c(0x384e5c, 0x151f30)
    stone, slate = c(0xcda480, 0x644235), c(0x576675, 0x202e44)
    warm = c(0x9eb2b5, 0xfcc08b)
    # The roof ridge runs the length of the old building along the slip.
    a[2:8] = brick
    windows = (abs(y+1) % 5 < 3) & (abs(y) < 31)
    for i in (2, 5):
        a[i:i+2, windows] = blue
        a[i:i+2, windows & ((y//5+i) % 3 < 1)] = warm
    a[7] = stone
    for z in range(5):
        mask = abs(x) < 12-2.35*z
        a[8+z, mask] = slate
        a[8+z, mask & (abs(y) > 32)] = brick
        a[8+z, mask & (abs(y) % 7 < 1)] = blue
    a[2:6, (abs(y) >= 33) & (abs(x) < 4)] = warm
    shed.emit(mesh, placement, 172, 449)

    hotel = Model(66, 56, 22)
    x, y, a, c = hotel.x, hotel.y, hotel.cells, hotel.colour
    clay, trim = c(0x965649, 0x472b2e), c(0xc69c82, 0x543b41)
    pane, sky = c(0x2f5064, 0x112539), c(0x65879a, 0x273b53)
    warm, rim = c(0x8496a6, 0xf4bd8b), c(0xd3cebe, 0x43526c)
    water, deck = c(0x28899e, 0x175057), c(0xb18e6b, 0x362a28)
    gravel, vent = c(0x7c878e, 0x29384b), c(0x495b66, 0x1c2c44)
    a[:3] = trim
    court = (abs(x) < 12) & (y > 1)
    a[2, court] = deck
    a[2, (abs(x) < 6) & (abs(y-14) < 10)] = rim
    a[2, (abs(x) < 5) & (abs(y-14) < 9)] = water
    a[3, (abs(x) > 7) & (abs(x) < 10) & (y > 2) & (y % 4 < 1)] = rim
    a[3, (abs(x) < 11) & (y > 25) & (x % 6 < 1)] = warm
    for wing, height, frame in ((x < -12, 21, clay), (x > 12, 19, trim),
                                ((abs(x) < 12) & (y < 0), 17, clay)):
        a[3:height, wing] = frame
        along = np.where((abs(y) > 25) | ((y > -2) & (abs(x) < 12)), x, y)
        for k in range(4, height-1, 3):
            glass = wing & (along % 4 < 3)
            a[k:k+2, glass] = pane if k % 2 else sky
            a[k:k+2, glass & ((along//4 + k*3 + (x > 0)) % 5 == 0)] = warm
        a[height-1, wing] = rim
        a[height-1, wing & ~_edge(wing)] = gravel
        plant = wing & (abs(y+6) < 9) & ((abs(x)+6) % 24 < 9)
        a[height, plant] = trim
        a[height, plant & ~_edge(plant)] = vent
        a[height, plant & (y % 5 < 1)] = rim
        a[height, wing & (abs(y) > 19) & (abs(x) > 21) & (abs(x) < 25)] = sky
    hotel.emit(mesh, placement, 101, 448, 12)

    _podiums(mesh, placement)


def _podiums(mesh, placement):
    """Front the blocks on Queens Quay, with two different uses above."""
    for x0, y0, u, v, parking in ((113, 360, 0, 20.75, True), (435, 258, -16, 43.5, False)):
        frontage = Model(124 if parking else 144, 4, 12 if parking else 14)
        x, a, c = frontage.x, frontage.cells, frontage.colour
        band = c(0xb5a690, 0x40373a) if parking else c(0xc1c6c6, 0x36495d)
        pane = c(0x355769, 0x152035)
        glow = c(0x8ca0ac, 0xe9bd90)
        a[:] = band
        a[1:4] = pane
        a[1:4, (x % 9 < 5) & (x % 20 < 12)] = glow
        a[1:5, (x % 9 < 1)] = band
        if parking:
            a[6:11:3, x % 6 < 5] = c(0x5c5551, 0x241f28)
        else:
            # Pale stone retail base with darker blue glazing recessed
            # behind the street-facing bay frames.
            a[5:13] = c(0x56798c, 0x203347)
            a[6:13:3, (x % 13 < 4)] = glow
            a[7:13:3] = band
            a[:, x % 6 < 1] = band
            a[4] = c(0x63727a, 0x212e3b)
            a[1:13, (x % 6 > 1) & (frontage.y > 1)] = 0
            a[3:5, frontage.y > 1] = c(0x6e838d, 0x2a3d4b)
            a[8, frontage.y > 1] = band
        basis, centre = placement(x0, y0, 0, -13, 1)
        frontage.emit(mesh, placement, *(centre + np.array([u, v, 0]) @ basis), yaw=-13)
    # Waterclub's lower landscaped terraces share the setback beneath the
    # three towers. A sheltered glazed room opens onto the outdoor deck.
    for x0, y0, yaw in ((414, 290, -13), (482, 253, -16)):
        deck = Model(24, 18, 5)
        x, y, a, c = deck.x, deck.y, deck.cells, deck.colour
        a[0] = c(0xa79883, 0x293546)
        centre = c(0x276879, 0x164057) if x0 == 414 else c(0x68905d, 0x1d322c)
        a[0, (abs(x) < 7) & (abs(y) < 5)] = centre
        a[1:, (x < -7) & (abs(y) < 7)] = c(0x55798b, 0x526782)
        a[4, (x < -7) & (abs(y) < 7) & (y % 3 < 1)] = c(0xb5c2c1, 0x3d5264)
        a[1:3, (abs(y) > 6) & (x % 8 < 6)] = c(0x456345, 0x18322c)
        a[1, (abs(y) > 8) & (x % 8 < 1)] = c(0xf7eece, 0xe4b16a)
        deck.emit(mesh, placement, x0, y0, 14, yaw)
    # Separate communal decks across the parking base, below the three
    # smaller tower plates. Keep the ends clear of the recessed bays.
    for ex, ey in ((85, 367), (141, 354)):
        roof = Model(26, 32, 3)
        x, y, a, c = roof.x, roof.y, roof.cells, roof.colour
        edge = (abs(x) > 12) | (abs(y) > 15)
        a[0] = c(0xa89f91, 0x252d3a)
        a[0, (abs(x) < 8) & (abs(y) < 13) & (abs(y) > 2)] = c(0x718852, 0x1c2c2c)
        a[1, edge] = c(0xaeb8bb, 0x344a59)
        hedge = (abs(x) > 8) & (abs(x) < 11) & (abs(y) < 12) & (y % 6 < 4)
        a[1:, hedge] = c(0x486743, 0x16292b)
        a[1, (abs(x) > 11) & (y % 11 < 1)] = c(0xe3d5a8, 0xffd49e)
        roof.emit(mesh, placement, ex, ey, 12, -13)


def _frontage(model, mesh, placement, u, v):
    """Position a storefront using the district's rotated street coordinates."""
    basis, origin = placement(0, 0, 0, -16, 1)
    model.emit(mesh, placement, *(origin + np.array([u, v, 0]) @ basis), underside=True)


def _apex_base(mesh, placement):
    """Concrete spandrels turn the corner over a continuous shop awning."""
    block = Model(168, 40, 29, .5)
    x, y, a, c = block.x, block.y, block.cells, block.colour
    concrete, trim = c(0x969a9a, 0x374456), c(0xb3b6b3, 0x39485b)
    glass, bay = c(0x355569, 0x132738), c(0x688b99, 0x203950)
    steel, black = c(0x49555d, 0x182639), c(0x252931, 0x0d1422)
    pale, warm = c(0x87a3ab, 0xbddeef), c(0x8ca2a3, 0xf3c895)
    dx, dy = np.maximum(abs(x)-31, 0), np.maximum(3-y, 0)
    r = np.hypot(dx, dy)
    shell = (r < 9) & (y < 7)
    # Continue the mullions around the glass bay instead of stretching
    # the last pane across the outside radius.
    arc = np.arctan2(dx, dy)*9
    run = np.where(dx > 0, arc+31, abs(x))
    for k in (0, 9, 18):
        a[k:k+9, shell] = concrete
        window = shell & (run % 7 < 6.5)
        a[k+1:k+7, window] = glass
        a[k+1:k+7, window & (dx > 0)] = bay
        glow = ((run//7 + k + (x > 0)) % (3 if k == 0 else 7)) == 1
        a[k+1:k+7, window & glow] = warm if k < 10 else pale
        a[k+1:k+7, window & (run % 2 < .5)] = steel
        a[k+5, window] = steel
        a[k+8, shell] = trim
    a[27, shell] = concrete
    a[28, shell & (y < 4)] = trim
    awning = (r < 10.5) & (y < 1)
    a[7:9, awning] = black
    a[7, awning & (r > 9) & (run % 5 < .5)] = warm
    _frontage(block, mesh, placement, -454, -157)


def _riviera_bases(mesh, placement):
    """Deep frames and planted terraces on either side of the garden entrance."""
    for u in (141, 201):
        front = Model(60, 16, 25, .5)
        x, y, a, c = front.x, front.y, front.cells, front.colour
        white, soffit = c(0xe3e1d9, 0x425064), c(0xbec3c1, 0x303f57)
        pane, rail = c(0x345867, 0x152538), c(0x759fab, 0x263d50)
        plant, box = c(0x53754d, 0x19342b), c(0x897668, 0x332c32)
        light, shop = c(0xe5d3aa, 0xfcd185), c(0x829ca4, 0xeebd87)
        backing = y < 1
        post = ((x + .5) % 6 < 1) | (abs(x) > 14)
        for i, k in enumerate((0, 8, 16)):
            a[k:k+7, backing] = pane
            a[k+1:k+6, backing & ((x//6 + u + i) % 4 == 0)] = shop
            a[k:k+7, backing & (x % 2 < .5)] = soffit
            a[k+6] = soffit
            a[k+7] = white
            a[k+6, y > 3] = white
            if i:
                a[k:k+2, (y > 2) & (y < 3)] = rail
                bed = (y > 2.5) & (y < 3.5) & (x % 6 > 1.5) & (x % 6 < 4.5)
                a[k+1, bed] = box
                a[k+2, bed] = plant
        a[:24, post & (y > 2.5)] = white
        a[4, (abs(x) % 6 < .5) & (y > 3.5)] = light
        a[24, (x % 6 < 3) & (y > 2)] = plant
        _frontage(front, mesh, placement, u, 400)

    # The link between the two towers is set well back from the sidewalk.
    link = Model(26, 5, 12)
    x, y, a, c = link.x, link.y, link.cells, link.colour
    pane, trim = c(0x476676, 0x192b3c), c(0xc7c9c5, 0x39485d)
    a[:, y < 1] = pane
    a[1:4, (abs(x) < 5) & (y < 1)] = c(0x84a4aa, 0xf2c289)
    a[:11, (x % 4 < 1) & (y < 1)] = trim
    a[4] = trim
    a[8, y < 2] = trim
    a[11] = trim
    _frontage(link, mesh, placement, 171, 376)


def _neo_shops(mesh, placement):
    """Recessed charcoal shopfronts on Spadina, below the red bands."""
    front = Model(12, 140, 28, .5)
    x, y, a, c = front.x, front.y, front.cells, front.colour
    pane, frame = c(0x253e51, 0x0d2034), c(0x353b42, 0x182231)
    metal, red = c(0x909ba2, 0x263449), c(0xa04d3a, 0x5b2e32)
    shop = c(0x638394, 0xf4c188)
    a[:, x < 1] = pane
    a[1:8, (x < 1) & (y % 13 < 9)] = shop
    a[12:23, (x < 1) & (y % 16 < 5)] = c(0x5b7889, 0x665546)
    a[:26, (x < 1) & (y % 3 < .5)] = frame
    a[:28, (x < 1.5) & (y % 9 < 1)] = metal
    a[7, x < 1.5] = frame
    a[9:11] = frame
    a[18, x < 2] = red
    a[26:] = red
    _frontage(front, mesh, placement, -543, 28)


def _cityplace(mesh, placement):
    # Recessed entrances, warm shop windows and thin canopies on Front.
    _apex_base(mesh, placement)
    _riviera_bases(mesh, placement)
    street = Model(68, 4, 7)
    x, y, a, c = street.x, street.y, street.cells, street.colour
    a[:5, y > -1.1] = c(0x395673, 0x213347)
    a[1:4, (y > -1.1) & (x % 8 < 6)] = c(0x759ba5, 0xf1b87b)
    a[:6, (y > -1.1) & (x % 8 < 1)] = c(0x87969e, 0x31404f)
    a[5] = c(0x57747c, 0x263a51)
    a[5, (y < -1) & (x % 8 < 4)] = c(0xdebc8d, 0xf1e2b9)
    basis, centre = placement(-367, -35, 0, -16, 1)
    street.emit(mesh, placement, *(centre + np.array([0, -29, 0]) @ basis))

    # Service runs and skylights on the long, low Mariner block.
    mews = Model(90, 14, 2)
    x, y, a, c = mews.x, mews.y, mews.cells, mews.colour
    a[0] = c(0x8595a2, 0x263347)
    a[0, (abs(y) > 5) | (x % 9 < 1)] = c(0xb0babe, 0x35485b)
    a[1, (x % 9 < 4) & (abs(y) < 2)] = c(0x587886, 0x415468)
    mews.emit(mesh, placement, -328, 310, 12)
    # 34 × 15 m rectangular open area in ground_detail.greens.
    court = Model(64, 28, 6, .5)
    x, y, a, c = court.x, court.y, court.cells, court.colour
    stripe = (abs(abs(x)-12) < .26) | (abs(abs(y)-5.5) < .26)
    stripe |= ((abs(x) < 6.5) & (abs(y) < .26)) | ((abs(abs(x)-6.5) < .26) & (abs(y) < 4))
    a[0] = c(0x46876f, 0x132b35)
    a[0, (abs(x) < 12) & (abs(y) < 5.5)] = c(0x487799, 0x163149)
    a[0, stripe & (abs(x) < 12.5) & (abs(y) < 6)] = c(0xc2cecb, 0x57677a)
    wire = c(0x314a54, 0x1a2436)
    a[1:3, (x >= 0) & (x < .5) & (abs(y) < 6)] = wire
    a[:, (abs(x) > 15.5) & (y % 3 < .5)] = wire
    a[-1, abs(x) > 15.5] = wire
    court.emit(mesh, placement, -352.5, 338.5, -.25)


def _works(mesh, placement):
    """200 Queens Quay. Illustrative construction phase after garage removal."""
    works = Model(104, 20, 10)
    x, y, a, c = works.x, works.y, works.cells, works.colour
    gravel, slab = c(0x917f71, 0x2b2a31), c(0xb5ada3, 0x344354)
    wood, steel = c(0xe4ac5b, 0x98622e), c(0x5d646c, 0x26333e)
    a[0] = gravel
    a[0, (x % 13 < 2) | (y % 9 < 2)] = slab
    a[:3, (abs(y) > 9) | (abs(x) > 51)] = steel
    a[2, (abs(y) > 9) & (x % 14 < 1)] = c(0xe9b669, 0xffac56)
    a[:7, (x % 9 < 2) & (y % 8 < 2) & (abs(x) < 27)] = slab
    a[7, (abs(x) < 27) & (abs(y) < 9)] = slab
    a[7, (abs(x) < 27) & (abs(y) > 8)] = wood
    a[8:, (abs(x) < 8) & (abs(y) < 6)] = steel
    a[1:5, (x < -35) & (abs(y-4) < 3)] = slab
    works.emit(mesh, placement, 399, 250, 2, underside=True)

    crane = Model(56, 6, 49)
    x, y, a, c = crane.x, crane.y, crane.cells, crane.colour
    girder = c(0xd9982b, 0x6d4e25)
    bright = c(0xf2c16c, 0x9e6931)
    core = (abs(x+10) < 2) & (abs(y) < 2)
    a[:42, core] = girder
    a[:41:4, core] = bright
    a[39:41, abs(y) < 1] = girder
    a[41, (abs(y) < 1) & (x % 3 < 1)] = bright
    a[42, abs(y) < 1] = bright
    a[41:48, (abs(x+10) < 1) & (abs(y) < 1)] = girder
    a[36:39, (x < -23) & (abs(y) < 2)] = c(0x828d95, 0x324054)
    a[36:39, (abs(x+7) < 2) & (abs(y) < 2)] = c(0x566a74, 0xae8966)
    a[14:39, (x > 15) & (x < 16) & (y > 0) & (y < 1)] = c(0x323e49, 0x202737)
    a[48, (abs(x+10) < 1) & (abs(y) < 1)] = c(0xbf382c, 0xff4b31)
    for z in range(5):
        rafters = (x > -10) & (abs(x+9-7.5*z) < 4)
        stays = (x < -10) & (abs(x+11+3*z) < 2)
        a[47-z, (rafters | stays) & (abs(y) < 1)] = girder
    crane.emit(mesh, placement, 399, 250, 10, underside=True)


def _front_court(mesh, placement):
    """320 Front. Glazed link, three-storey drum and silver visor."""
    drum = Model(42, 112, 33, .5)
    x, y, a, c = drum.x, drum.y, drum.cells, drum.colour
    frame, pane = c(0xa3b0b2, 0x455669), c(0x527986, 0x21394c)
    lamp, dark = c(0x92aab0, 0xfbd5a1), c(0x2e454e, 0x142437)
    sky, silver = c(0x7ca1a5, 0x304958), c(0xc4c9c9, 0x596575)
    r = np.hypot(x, y-16)
    link = (abs(x) < 7.5) & (y < 15)
    a[:26, link] = pane
    a[7:27:9, link] = frame
    a[:27, link & (y % 3 < .5)] = dark
    a[26, link] = silver
    # Low pitched skylight runs back to the taller rear building.
    for i in range(6):
        ridge = (abs(x) < 7.5-1.25*i) & (y < 9)
        a[27+i, ridge] = pane
        a[27+i, ridge & ((y % 4 < .5) | (abs(x) < .5))] = frame
    curve = r < 9.25
    arc = np.arctan2(x, y-16) * (15 / np.pi)
    a[:28, curve] = pane
    a[:28, curve & (arc % 4 < 2)] = sky
    a[1:8, curve & (abs(arc) < 3)] = lamp
    a[10:16, curve & (abs(arc-3.5) < 1.5)] = lamp
    a[:28, curve & (arc % 1 < .22)] = dark
    a[8:28:9, curve] = frame
    a[28, r < 9.75] = silver
    a[29, r < 8.5] = dark
    # Project the soffit past the lobby and light the entrance from below.
    canopy = (abs(x) < 7) & (y > 21) & (y < 27)
    a[8:10, canopy] = silver
    a[8, canopy & (y > 25) & (x % 3 < 1)] = lamp
    drum.emit(mesh, placement, -290, -149, underside=True)

    # 320 in raised charcoal on the leading edge. 12.5 cm per texel.
    number = Model(112, 3, 8, .125)
    number.cells[:] = number.colour(0xc4c9c9, 0x596575)
    ink = number.colour(0x293739, 0xc4d5e4)
    for j, row in enumerate(('111 111 111', '001 001 101', '111 111 101',
                             '001 100 101', '111 111 111')):
        for i, p in enumerate(row):
            if p == '1':
                number.cells[6-j, -1, 45+2*i:47+2*i] = ink
    basis, centre = placement(-290, -149, 4, -16, 1)
    number.emit(mesh, placement, *(centre + np.array([0, 27, 0]) @ basis))

    # The low wing of Fly looks over the mid-block route to Clarence Square.
    roof = Model(14, 12, 3)
    x, y, a, c = roof.x, roof.y, roof.cells, roof.colour
    a[0] = c(0xa8a490, 0x2d3643)
    a[1, (abs(x) > 6) | (abs(y) > 5)] = c(0xabb7b8, 0x344358)
    a[1:, (abs(y) > 3) & (x % 6 < 4)] = c(0x53774a, 0x182e26)
    roof.emit(mesh, placement, -433, -112, 14)


def _king_and_mercer(mesh, placement):
    """Red brick, pale lintels and industrial window bays below the towers."""
    # King Blue keeps the corner of the Westinghouse building. The other
    # two facades follow Mercer Street, just south of the hotel courtyard.
    for cx, cy, yaw, width, height in ((-386, -382, -16, 34, 24),
                                      (-401, -363, 74, 29, 24),
                                      (-272, -343, -16, 65, 19),
                                      (-264, -318, -16, 65, 19),
                                      (-351, -292, -16, 53, 22),
                                      (-358, -317, -16, 53, 22)):
        base = Model(width, 4, height)
        x, a, c = base.x, base.cells, base.colour
        brick, stone = c(0x915747, 0x452a30), c(0xc4ab92, 0x553e3d)
        glass, warm = c(0x34526a, 0x102238), c(0x7497ac, 0xfac98e)
        a[:] = brick
        a[0] = a[-1] = stone
        for i in range(1, height-2, 4):
            window = (x % 5 < 3) & (abs(x) < width/2-1)
            a[i:i+2, window] = glass
            a[i:i+2, window & ((x//5 + i) % (3 if i == 1 else 7) == 0)] = warm
            a[i+2, window] = stone
        base.emit(mesh, placement, cx, cy, yaw=yaw)

    court = Model(20, 16, 3)
    x, y, a, c = court.x, court.y, court.cells, court.colour
    a[0] = c(0x7d8a8c, 0x283341)
    a[1:, (abs(y) > 5) & (abs(x) > 3)] = c(0x577052, 0x192f2c)
    a[1, (abs(y) > 6) & (abs(x) < 4)] = c(0xcdc4ac, 0xeeae78)
    court.emit(mesh, placement, -354, -349, 24)


def _pavilion(mesh, placement):
    """Low south pavilion on Fort York, facing the open side of Neo."""
    hall = Model(33, 20, 16)
    x, y, a, c = hall.x, hall.y, hall.cells, hall.colour
    stone, edge = c(0xb8b2a7, 0x454352), c(0xe2e3dc, 0x344960)
    wood, glass = c(0xab7654, 0x664133), c(0x446a7d, 0x1b334d)
    shop = c(0x8facb3, 0xf5be84)
    a[:] = stone
    a[1:14, x % 5 < 4] = glass
    a[1:5, (x % 5 < 4) & (x % 12 < 8)] = shop
    a[5] = wood
    a[14:] = edge
    a[15, (abs(x) < 14) & (abs(y) < 8)] = c(0x89949b, 0x243348)
    a[15, (abs(x) < 10) & (abs(y) < 4) & (x % 5 < 4)] = glass
    hall.emit(mesh, placement, -570, 229)

    # Recessed courtyard between Montage and the retail pavilion.
    garden = Model(49, 23, 4)
    x, y, a, c = garden.x, garden.y, garden.cells, garden.colour
    a[0] = c(0x949994, 0x273446)
    a[0, (abs(y) < 8) & (abs(x) < 20)] = c(0x729062, 0x152d2e)
    a[0, (abs(y) < 2) | (abs(x+5) < 2)] = c(0xbca78a, 0x443931)
    a[1:, (abs(y) > 8) & (x % 8 < 5)] = c(0x48684a, 0x172e2b)
    a[1, (abs(y) > 9) & (x % 8 < 1)] = c(0xf4dba0, 0xebae69)
    garden.emit(mesh, placement, -572, 200, 14)


def _west_blocks(mesh, placement):
    for site in WEST_SITES:
        with facade(mesh, 'office' if site.family == 'office' else 'home'):
            _tower(mesh, placement, site)
    with facade(mesh, 'public'):
        _front_court(mesh, placement)
        _king_and_mercer(mesh, placement)
        _pavilion(mesh, placement)
        _neo_shops(mesh, placement)


def add(mesh, placement):
    with facade(mesh, 'home'):
        for site in SITES:
            _tower(mesh, placement, site)
        _cityplace(mesh, placement)
        _waterfront(mesh, placement)
    with facade(mesh, 'public'):
        _works(mesh, placement)
    _west_blocks(mesh, placement)

"""North of the CN Tower, Front Street to Wellington. See NORTH.md.

The City parts and OSM rings are measured in a single rotated street grid.
u increases toward Union Station, v toward the tracks, z up (metres).
All walls, including the small lit windows, are paired day/night atlas
patches. No second mesh, online imagery or camera-dependent geometry.
"""
import math

import numpy as np

from orbit_materials import facade


# The whole Simcoe/RBC block is one City building, as is the complex at
# MTCC North. Guard the names with parcel limits to leave shared cells alone.
PARCELS = {
    'Simcoe Place / RBC Centre': (115, -329, 222, -196),
    'Ritz-Carlton': (62, -330, 113, -254),
    'TD Terrace': (243, -290, 316, -197),
    '300 Front': (-153, -262, -85, -193),
}
SPANS = {f'SkyWalk span {i}' for i in range(1, 6)}


def reserve(name, heights, x, y):
    """Remove just the former plates. Keep the input as the survey record."""
    if name not in PARCELS:
        return heights
    from orbit_roofs import local
    u, v = local(x, y, 0, 0)
    left, back, right, front = PARCELS[name]
    owned = (u >= left) & (u <= right) & (v >= back) & (v <= front)
    return np.where(owned, 0, heights)


def prepare(name, d, n, x, y, yaw, unit):
    """Retain the original anchor and extent but release the hand-built sites."""
    if name in ('cbc', 'mtcc_north') or name in SPANS:
        # The object named 'hotel' is the Fairmont, east of this district.
        return np.zeros_like(d[:1]), np.zeros_like(n[:1])
    return d, n


# Paired inks. Cool glazing is distinct from neutral metal and masonry so
# only the panes pick up sky colour where the player enables reflections.
SILVER = (0xc6ccd0, 0x3b485e)
FRAME = (0x9eaab2, 0x2d3e54)
FASCIA = (0x737f8a, 0x202f41)
IRON = (0x47555e, 0x142033)
ROOF = (0x8f969b, 0x243145)
PALE = (0xe0dfd8, 0x444d60)
STONE = (0xd4cabc, 0x3d404d)
SAND = (0xb5a48c, 0x41394a)
BRONZE = (0x967962, 0x382c38)
RUBY = (0xc84642, 0x812b37)
GLASS = (0x527c92, 0x142e43)
POOL = (0x449fae, 0x216e8e)
GARDEN = (0x738a53, 0x1c322f)
HEDGE = (0x4e7149, 0x102927)
LAMP = (0xf9d299, 0xffcf82)
COOL = (0xafc8d6, 0xaedcf6)
RED = (0xc94b37, 0xff3827)


def _patch(tone, height, width):
    patch = np.empty((height, width, 2), np.uint32)
    patch[:] = tone
    return patch


# Columns are the darker and brighter panes, spandrel, mullion, nominal
# bay width in metres and the proportion of rooms lit in the night atlas.
_WALLS = {
    'bank': ((0x45798c, 0x10233a), (0x739eab, 0x1a344b), (0x5d8a9e, 0x203647), FASCIA, 3.0, 31),
    'shield': ((0x41808b, 0x102639), (0x77a8ad, 0x14354a), (0x7babac, 0x253f55), FRAME, 3.3, 34),
    'simcoe': ((0x427494, 0x142942), (0x76a2bd, 0x21364b), (0x88aec1, 0x263f5a), SILVER, 3.7, 31),
    'ritz': ((0x577686, 0x17283c), (0x98b2b9, 0x23364c), FRAME, FASCIA, 3.6, 26),
    'loft': ((0x3a536c, 0x111c31), (0x658395, 0x213043), IRON, FASCIA, 3.5, 23),
    'broadcast': ((0x345971, 0x11243a), (0x537489, 0x21344b), RUBY, RUBY, 4.9, 24),
    'office': ((0x394f64, 0x101c30), (0x547487, 0x122537), SAND, IRON, 3.3, 28),
    'pint': ((0x253749, 0x0e192b), (0x405b6c, 0x122537), SAND, IRON, 3.05, 30),
    'hotel': ((0x415869, 0x131e30), (0x6c7d86, 0x16293a), SAND, BRONZE, 4.0, 33),
    'atrium': ((0x447690, 0x1c3a53), (0x739daa, 0x234560), FRAME, SILVER, 3.5, 52),
    'lobby': ((0x3c5e73, 0x233745), (0x577d8f, 0x364452), IRON, FASCIA, 3.3, 61),
    'brick': ((0x385063, 0x101f32), (0x5f798a, 0x182d3c), (0xac6548, 0x462d33), BRONZE, 3.8, 35),
}


def windows(style, span, floors, seed=0, first=0):
    """One cell per architectural bay, 6×7 texels per cell at most."""
    dark, sky, sill, post, pitch, occupied = _WALLS[style]
    bays = max(1, round(span / pitch))
    nx = 6 if style in ('broadcast', 'hotel', 'brick', 'atrium') else 5
    height, width = floors*7, bays*nx
    yy, xx = np.indices((height, width))
    room, level = xx//nx, first + yy//7
    i, j = xx % nx, yy % 7
    # Fit the bay pattern to each wall. Long sweeps of sky cross shorter
    # runs of office blinds. Condos and guest rooms light individually.
    wave = (room + seed*3 - level//6) % 11
    tint = ((wave < 5) ^ ((room*7+seed+level//3) % 17 < 3))
    a = _patch(dark, height, width)
    a[tint] = sky
    group = room if style in ('loft', 'hotel', 'ritz') else (room+level%2)//2
    tone = (group*41 + level*53 + group*level*7 + seed*29 + (room//7)*67) % 103
    lit = tone < occupied
    office = style in ('bank', 'shield', 'simcoe', 'office', 'pint', 'atrium')
    warm = tone % 5 < (2 if office else 4)
    a[lit & warm, 1] = 0xe5af7e
    a[lit & ~warm, 1] = 0x99c5e3
    a[lit & (j == 5), 1] = 0xffddaa if not office else 0xb0d8ee
    a[(tone % 9 < 2) & (j >= 4)] = sky
    a[i == 0] = post
    a[j == 0] = sill
    if style == 'bank':
        a[j == 6] = SILVER
        a[(j == 1) & (i != 0)] = dark
    elif style == 'shield':
        a[(i == 0) & (room % 3 == 0)] = SILVER
        a[j == 6] = (0x69979c, 0x26394a)
    elif style == 'simcoe':
        a[(i == 0) & (room % 2 > 0)] = FASCIA
        a[j == 1] = dark
        a[(j == 6) & (level % 5 == 4)] = SILVER
    elif style == 'ritz':
        a[(room % 4 == 0) & (i == 0)] = STONE
        a[(i == 0) & (room % 4 == 3)] = FRAME
    elif style == 'loft':
        a[j == 6] = FASCIA
    elif style == 'broadcast':
        a[(j == 6) & (level % 3 == 2)] = PALE
        a[(i == 0) & (room % 3 == 0)] = STONE
    elif style == 'office':
        a[j == 6] = STONE
        a[j == 1] = BRONZE
    elif style == 'pint':
        a[(j == 0) | (j == 6)] = (0xd9b893, 0x574339)
        a[j == 1] = (0xc49e78, 0x44333b)
        a[j == 5] = (0xe5cbaa, 0x59494a)
    elif style in ('hotel', 'brick'):
        # A recessed paired window in a stone or brick surround.
        a[(i == 5) | (j == 6)] = sill
        a[(i == 0) | (j == 0)] = STONE if style == 'hotel' else sill
        a[(i == 1) & (j > 0) & (j < 6)] = post
        a[(j == 1) & (i > 1) & (i < 5)] = IRON
    return a


class Detail:
    """Batch small steelwork, roof equipment and textured curtain walls."""
    def __init__(self, mesh, placement):
        self.mesh = mesh
        self.rotation = placement(0, 0, 0, -16, 1)[0]
        self.points = []
        self.regions = []
        self.inks = {}
        self.atlas = []
        self.size = 0

    def quad(self, origin, end, rise, paint):
        # Counter-clockwise from outside, parallelogram fourth vertex implicit.
        self.points.append((origin, end, rise))
        if isinstance(paint, tuple):
            h = w = 1
            key = paint
        else:
            h, w, _ = paint.shape
            key = (w, h, paint.tobytes())
        if key in self.inks:
            self.regions.append(self.inks[key])
            return
        rect = (w, h, self.size)
        self.inks[key] = rect
        pixels = np.asarray(paint, dtype=np.uint32).reshape(-1, 2)
        self.regions.append(rect)
        self.atlas.append(pixels)
        self.size += len(pixels)

    def flush(self):
        pixels = np.concatenate(self.atlas)
        channels = np.array([16, 8, 0], np.uint32)
        first = self.mesh.atlas([((column[:, None] >> channels) & 255).astype(np.uint8)
                                 for column in pixels.T])
        w, h, start = np.asarray(self.regions).T
        self.mesh.append(np.asarray(self.points) @ self.rotation, w, h, first+start, 1)

    def wall(self, a, b, low, high, paint, shift=(0, 0)):
        self.quad((*a, low), (*b, low), (a[0]+shift[0], a[1]+shift[1], high), paint)

    def lid(self, x0, y0, x1, y1, z, paint):
        self.quad((x0, y0, z), (x1, y0, z), (x0, y1, z), paint)

    def block(self, x0, y0, x1, y1, low, high, paint, roof=ROOF, soffit=None, floors=1):
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for k, a in enumerate(ring):
            b = ring[(k+1) % 4]
            material = windows(paint, math.dist(a, b), floors, k) if isinstance(paint, str) else paint
            self.wall(a, b, low, high, material)
        if roof is not None:
            self.lid(x0, y0, x1, y1, high, roof)
        if soffit is not None:
            self.quad((x0, y0, low), (x0, y1, low), (x1, y0, low), soffit)

    def beam(self, p, q, width, paint, depth=None):
        """A closed rectangular member along a sloping or rotated edge."""
        line = np.subtract(q, p)
        d = line / np.linalg.norm(line)
        side = np.array([-d[1], d[0], 0.])
        side = side / np.linalg.norm(side) if np.any(side) else np.array([1., 0., 0.])
        up = np.cross(d, side) * (depth or width)
        side *= width
        a = p - (side+up)*.5
        b = q + (side+up)*.5
        for u, v in ((line, side), (side, up), (up, line)):
            self.quad(a, a+v, a+u, paint)
            self.quad(b, b-u, b-v, paint)

    def plant(self, x, y, z, count=2):
        """Louvred plant enclosure with an inset bank of fan grilles."""
        size = count*3
        grid = _patch(FRAME, 7, size*2)
        grid[1:6:2] = IRON
        self.block(x, y, x+size, y+3.5, z, z+2.3, grid, SILVER)
        vent = _patch(FASCIA, 12, 12)
        j, i = np.mgrid[-5.5:6, -5.5:6]
        r2 = i*i + j*j
        vent[r2 < 30] = IRON
        vent[(r2 < 20) & (abs(i*j) < 4)] = FRAME
        for p in range(count):
            xx = x+p*3
            self.lid(xx+.25, y+.5, xx+2.75, y+3, z+2.48, vent)

    def sign(self, x, y, z, word, height, *, north=False, east=False):
        # Small original 3×5 wayfinding text in the building atlas.
        glyph = {'C': (7, 4, 4, 4, 7), 'B': (6, 5, 6, 5, 6), 'M': (5, 7, 7, 5, 5),
                 'T': (7, 2, 2, 2, 2), 'I': (7, 2, 2, 2, 7), 'R': (6, 5, 6, 5, 5),
                 '2': (7, 1, 7, 4, 7), '7': (7, 1, 2, 2, 2),
                 '3': (7, 1, 7, 1, 7), '0': (7, 5, 5, 5, 7), 'N': (5, 7, 7, 7, 5),
                 'E': (7, 4, 6, 4, 7), 'O': (7, 5, 5, 5, 7), 'A': (7, 5, 7, 5, 5),
                 'P': (7, 5, 7, 4, 4), 'L': (4, 4, 4, 4, 7)}
        bg = RUBY if word == 'CBC' else (0x275d94, 0x214f8b) if word == 'RBC' else IRON
        strip = _patch(bg, 7, len(word)*4+1)
        for i, ch in enumerate(word):
            pixels = (np.asarray(glyph[ch][::-1])[:, None] >> [2, 1, 0]) & 1
            strip[1:6, 4*i+1:4*i+4][pixels > 0] = COOL if word != 'I' else LAMP
        radius = height*strip.shape[1]/14 * (1 if north else -1)
        a, b = ((x, y+radius), (x, y-radius)) if east else ((x-radius, y), (x+radius, y))
        self.wall(a, b, z, z+height, strip[:, ::-1])


def _canopy(d, left, right, outer, wall, z, rail=SILVER):
    """Transparent-looking fascia with paired downlights and diagonal struts."""
    lo, hi = sorted((wall, outer))
    bays = max(2, round((right-left)/5))
    pane = _patch(GLASS, 5, bays*6)
    pane[:, ::6] = rail
    pane[0] = pane[-1] = rail
    lights = _patch(FASCIA, 3, bays*3)
    lights[1, 1::3] = LAMP
    d.block(left, lo, right, hi, z, z+.6, rail, pane, lights)
    for x in np.linspace(left+.3, right-.3, bays+1):
        d.beam((x, outer, z+.5), (x, wall, z+3), .34, rail)


def _inlet(d, edge, low, high):
    """East-facing, double-height scoop around an occupied outdoor terrace."""
    back = edge-5.25
    d.wall((back, -235), (back, -209), low, high, windows('lobby', 26, 2, 1))
    d.block(back, -235, edge, -209, low, low+.45, FRAME, STONE)
    d.block(back, -235, edge, -209, high-.6, high, FRAME, IRON, FASCIA)
    for v, side in [(-235, 1), (-209, -1)]:
        # Framed splayed cheeks let the dark aperture read from the lake.
        y0, y1 = sorted((v, v+side*4))
        d.block(back, y0, edge-1, y1, low+.45, high-.6, IRON, FASCIA)
        d.beam((edge+.3, v, low), (edge+.3, v+side*4, high), .75, SILVER)
        d.block(edge-3.7, y0+side*3, edge-1, y1+side*3, low+.45, low+1.25, SAND, HEDGE)
    d.wall((edge+.1, -234), (edge+.1, -210), low+.45, low+1.6, GLASS)
    d.beam((edge+.16, -234, low+1.68), (edge+.16, -210, low+1.68), .26, SILVER)
    for v in (-230, -222, -214):
        d.block(edge-3, v-.7, edge-2, v+.7, high-.92, high-.6, LAMP, None, LAMP)


def td_terrace(d):
    """160 Front, bowed sawtooth glazing, two scoops and a steel crown."""
    # The east half of the rear lot is a service lane, not tower frontage.
    d.block(247, -289, 281, -245, 0, 24, 'bank', GARDEN, floors=5)
    d.block(247, -246, 299, -203, 0, 24, 'lobby', ROOF, floors=4)
    d.block(248, -286, 279, -282, 24, 24.6, FRAME, ROOF)
    d.block(251, -281, 265, -273, 24, 26.2, FASCIA, ROOF)
    d.plant(252, -279, 26.2, 4)
    for v in (-269, -262, -255):
        d.block(250, v, 269, v+3.2, 24, 24.5, FRAME, HEDGE)
    # Brick elevation retained from 156 Front. Recessed shopfronts below it.
    d.block(289, -248, 313, -200, 0, 5, 'lobby', None)
    d.block(289, -248, 313, -200, 5, 23.5, 'brick', SAND, floors=5)
    for z in (5, 19.6, 23):
        d.block(288.7, -248.3, 313.4, -199.5, z, z+.52, STONE, SAND)
    for u in range(289, 314, 4):
        d.block(u-.29, -200.5, u+.29, -199.55, 0, 23.45, BRONZE, STONE)
    _canopy(d, 251, 284, -198, -203, 6)
    for u in (249, 259, 269, 279, 287):
        d.beam((u+1.6, -202.3, 0), (u, -201, 24), 1.05, SILVER)
    # Levels 21/22 have the widest plates. Above level 46 the curved
    # envelope returns over the crown. Numbers below fit the City heights.
    levels = [(24+4.5*k, 33-5.25*((k-16)/24)**2) for k in range(42)]
    levels += [(213, 26.9), (217.5, 25.4), (222, 24), (226, 22.5), (230, 21),
               (233, 19.8), (235.5, 18.6), (237.5, 17.3), (239, 16), (240, 14.8)]
    for k, ((z, w), (top, w1)) in enumerate(zip(levels, levels[1:])):
        cx = 274
        crown = k >= 41
        delta = w1-w
        for v, side in [(-201, 1), (-243, -1)]:
            # Each course is a shallow outward tilt with a silver top rail.
            width = (w+w1)*.5
            face = windows('bank', width*2, 1, 3+side, k)
            if crown:
                face[:] = (0x558698, 0x244359)
                face[:, ::5] = FRAME
                face[-1] = SILVER
            d.wall((cx+width*side, v-side*.42), (cx-width*side, v-side*.42),
                   z, top, face, (0, side*.42))
            d.beam((cx-width, v-.13*side, top-.12),
                   (cx+width, v-.13*side, top-.12), .63, SILVER, .27)
            for x in (-1, 1):
                d.beam((cx+x*w, v-.32*side, z), (cx+x*w1, v-.32*side, top),
                       .88 if not crown else 1.55, FRAME)
        for side in (-1, 1):
            edge = cx+side*w
            scoop = side == 1 and k in (15, 16, 37, 38)
            if scoop and k in (15, 37):
                _inlet(d, edge, z, top+4.5)
            intervals = [(-243, -235), (-209, -201)] if scoop else [(-243, -201)]
            for v0, v1 in intervals:
                if side == -1:
                    v0, v1 = v1, v0
                face = windows('bank', abs(v1-v0), 1, 6+side, k)
                if crown:
                    face[:] = (0x70a0ac, 0x20394e)
                    face[:, ::5] = FRAME
                    face[-1] = SILVER
                d.wall((edge, v0), (edge, v1), z, top, face, (side*delta, 0))
                if crown:
                    for v in range(-240, -201, 6):
                        d.beam((edge+side*.23, v, z), (edge+side*(delta+.23), v, top),
                               .43, SILVER)
    # A visible service yard under an open grid of structural roof beams.
    d.lid(251, -243, 297, -201, 226, ROOF)
    for v in (-238, -226, -214):
        for u in (261, 278):
            d.plant(u, v, 226, 3)
    for u in range(260, 290, 4):
        d.beam((u, -243, 239.7), (u, -201, 239.7), .48, SILVER)
    for v in range(-243, -200, 6):
        d.beam((259, v, 239.6), (289, v, 239.6), .63, FRAME)
    for u in (259.5, 288.5):
        for v in (-242.5, -201.5):
            d.block(u-.38, v-.38, u+.38, v+.38, 239.75, 240.8, RED, RED)


def rbc_centre(d):
    """155 Wellington. A glass shield rises above the ten-storey west wing."""
    d.block(120, -321, 208, -265, 0, 7, 'lobby')
    d.block(119, -327, 207, -264, 7, 50, 'shield', ROOF, FRAME, floors=10)
    for z in (7, 28.5, 49.4):
        d.block(118.6, -327.5, 207.5, -263.6, z, z+.5, SILVER, FRAME)
    for x in (120, 131, 144, 156, 167):
        d.beam((x, -320, .5), (x, -326, 7), .82, SILVER)
        d.block(x-.28, -327.6, x+.28, -326.8, 7, 50.6, SILVER, SILVER)
    _canopy(d, 166, 205, -329, -324, 5, FRAME)
    # East edge inclines over the lobby. Across its centre, the folded
    # glass shield is carried past the roofline by two narrow silver fins.
    d.block(204, -316, 212, -268, 0, 23, 'atrium', FRAME, floors=4)
    d.wall((212, -318), (212, -266), 6, 36, windows('shield', 52, 7), (5, 0))
    for y, side in [(-318, -1), (-266, 1)]:
        d.beam((212, y, 5.6), (217, y, 36), .84, SILVER)
        for i in range(6):
            x = 212.5 + i*.82
            a, b = (207, x) if side < 0 else (x, 207)
            d.wall((a, y), (b, y), 6+i*5, 11+i*5, GLASS)
    d.block(205, -318, 217, -266, 36, 50, 'shield', FRAME, floors=3)
    d.block(167, -322, 213.5, -265, 50, 178, 'shield', None, floors=30)
    d.block(210, -318, 217, -266, 50, 184, 'shield', FRAME, floors=31)
    for y in (-318, -301, -283, -266):
        d.block(216.6, y-.35, 218.2, y+.35, 36, 185.5, SILVER, PALE)
    for x in (167, 175, 202, 213):
        for v in (-322.3, -264.7):
            d.block(x-.32, v-.46, x+.32, v+.46, 50, 181, FRAME, SILVER)
    # A shaded west service spine, the glazed top screen and service yard.
    d.block(165.8, -309, 167.1, -279, 50, 177, 'bank', SILVER, floors=30)
    for y in (-309, -295, -279):
        d.block(165.2, y-.3, 166.3, y+.3, 50, 179, FRAME, SILVER)
    d.block(167, -322, 213.5, -265, 178, 180.5, FASCIA, FRAME)
    d.block(171, -318, 206, -270, 180.5, 182, FASCIA, ROOF)
    for y in (-322, -265):
        d.block(166.6, y-.43, 217.6, y+.43, 178, 184.8, GLASS, SILVER)
        d.sign(194, y+(.73 if y == -265 else -.73), 171, 'RBC', 7, north=y == -322)
    for y in (-314, -303, -292, -281):
        d.plant(177, y, 182, 5)
    d.block(196, -316, 203, -278, 182, 183.7, FRAME, FASCIA)
    for y in (-316, -293, -282):
        d.plant(136, y, 50, 5)
    d.block(124, -321, 133, -275, 50, 51.2, FRAME, GARDEN)
    d.block(154, -318, 162, -276, 50, 51, FRAME, GARDEN)


def simcoe_place(d):
    """Centred stepped wings from OSM building parts 302835930–33."""
    d.block(124, -252, 214, -204, 0, 7, 'lobby')
    d.block(123, -251, 218, -200, 7, 17, 'atrium', ROOF, FRAME, floors=2)
    d.block(118, -264, 213, -250, 0, 16, 'office', FRAME, floors=4)
    d.block(197, -250, 217, -214, 17, 18, SILVER, GARDEN)
    _canopy(d, 140, 182, -196, -203, 5.7)
    for x in range(129, 220, 9):
        d.block(x-.55, -201.4, x+.55, -200.3, 0, 7, STONE, FRAME)
    # Seven solid wings. The western and eastern faces return at each
    # setback. Emit only the exposed strips to avoid internal flash lines.
    bands = [(-241.5, -236.5, 23.5, 134), (-236.5, -232, 27.5, 138),
             (-232, -228, 32, 144), (-228, -215, 36.5, 148),
             (-215, -211, 32, 144), (-211, -206.5, 27.5, 138),
             (-206.5, -201.5, 23.5, 134)]
    for i, (y0, y1, w, z) in enumerate(bands):
        left, right = 160-w, 160+w
        low = 17
        floors = 27
        d.lid(left, y0, right, y1, z, ROOF)
        for x, side in [(left, -1), (right, 1)]:
            a, b = (y0, y1) if side > 0 else (y1, y0)
            d.wall((x, a), (x, b), low, 129, windows('simcoe', y1-y0, floors, i))
            d.wall((x, a), (x, b), 129, z, windows('bank', y1-y0, round((z-129)/4), 5+i))
            d.block(x-.3, y0, x+.3, y1, z-1.2, z+.35, FRAME, SILVER)
        for y, side in [(y0, -1), (y1, 1)]:
            near = i+side
            if near in range(len(bands)):
                w0, z0 = bands[near][2:4]
                if w0 >= w:
                    continue
                intervals = [(left, 160-w0), (160+w0, right)]
                a, b = (160-w0, 160+w0) if side < 0 else (160+w0, 160-w0)
                d.wall((a, y), (b, y), z0, z, windows('bank', 2*w0, 1))
            else:
                intervals = [(left, right)]
            for a, b in intervals:
                if side > 0:
                    a, b = b, a
                d.wall((a, y), (b, y), low, 129, windows('simcoe', abs(b-a), floors, i+side))
                d.wall((a, y), (b, y), 129, z, windows('bank', abs(b-a), round((z-129)/4)))
                d.block(a-.31, y-.31, a+.31, y+.31, 17, z+.4, SILVER, PALE)
            d.block(left, y-.4, right, y+.4, z-1.15, z+.4, SILVER, PALE)
    # Narrow mechanical ledges maintain the rising central silhouette.
    for u in (129, 179):
        d.plant(u, -225, 148, 4)
    d.block(148, -226.5, 171, -216.5, 148, 150, FASCIA, FRAME)
    d.plant(151, -224, 150, 5)
    for y in (-238, -205):
        d.beam((143, y, 134.44), (177, y, 134.44), .82, FRAME)
    d.plant(198, -211, 17, 4)
    d.block(198, -247, 216, -243, 18, 18.8, FRAME, HEDGE)


def ritz_carlton(d):
    """Cantilevered limestone porch and a tower which widens to the lake."""
    d.block(65, -321, 109, -260, 0, 6, 'lobby', None)
    d.block(64, -328, 110, -258, 6, 22, 'atrium', ROOF, STONE, floors=4)
    for u in (68, 80, 94, 106):
        d.beam((u, -321.6, .56), (u, -328, 6.2), 1.28, STONE)
        d.block(u-.58, -328.4, u+.58, -327.8, 6.1, 22, STONE, PALE)
        d.block(u-.33, -326.5, u+.33, -325.7, 5.55, 6.2, LAMP, None, LAMP)
    _canopy(d, 73, 101, -329.2, -326.2, 5.3, BRONZE)
    d.block(63.7, -328.4, 110.3, -257.6, 21.4, 22.3, STONE, STONE)
    # Spa roof and a row of planted screens between the podium and tower.
    d.block(67, -323, 106, -296, 22.3, 22.72, FRAME, GARDEN)
    d.block(70, -320, 91, -308, 22.72, 24.5, FRAME, GLASS)
    for u in range(71, 92, 4):
        d.beam((u, -320, 24.7), (u, -308, 24.7), .38, SILVER)
    d.plant(94, -307, 22.72, 3)
    # The City plate reaches 210 m only on the Wellington ridge. The
    # apparent 38 m deep tower north of the ridge is the five-storey hotel.
    left, right = 64, 110
    edge, foot, tip = -292, -267, -256.5
    base, shoulder = 22.3, 184
    d.wall((left, edge), (right, edge), base, 206, windows('ritz', 46, 48, 6))
    d.wall((right, foot), (left, foot), base, shoulder,
           windows('ritz', 46, 42, 9), (0, tip-foot))
    for u in (64.8, 73.5, 100.5, 109.2):
        d.beam((u, foot+.26, base), (u, tip+.26, shoulder), 1.05, STONE)
        d.block(u-.47, edge-.42, u+.47, edge+.4, base, 210, STONE, PALE)
    for u in (78, 96):
        d.beam((u, foot+.17, base), (u, tip+.17, shoulder), .52, FRAME)
    d.wall((left, edge), (right, edge), 206, 210, SILVER)
    # Extrude the chisel along the east-west axis. Closely spaced side
    # courses follow the slanted park wall under the two roof terraces.
    for u, side in ((left, -1), (right, 1)):
        a, b = (edge, foot) if side > 0 else (foot, edge)
        d.wall((u, a), (u, b), base, shoulder, windows('ritz', foot-edge, 42, 2+side))
        for i in range(14):
            v0, v1 = foot+i*.75, foot+(i+1)*.75
            z = base+(shoulder-base)*i/14
            a, b = (v0, v1) if side > 0 else (v1, v0)
            d.wall((u, a), (u, b), z, shoulder, GLASS if i % 4 else SILVER)
        for v in (edge+.65, -281, -270.5):
            d.block(u-.64, v-.62, u+.64, v+.62, base, 201.5, STONE, PALE)
        d.block(u-.65, edge-.4, u+.65, edge+1.5, 200, 210, STONE, PALE)
        # The crest has a silver return and a narrow vertical reveal.
        d.block(u-1.1, -288, u+1.1, -286.2, base, 206.7, STONE, PALE)
        for j in range(8):
            v = edge+3.125*j
            h = 210-(v-edge)*.34
            a, b = (v, v+3.125) if side > 0 else (v+3.125, v)
            d.wall((u, a), (u, b), shoulder, h, windows('ritz', 3.15, 5, j, 42))
        d.beam((u, edge, 210), (u, foot, 201.5), 1.15, PALE)
        d.beam((u, foot, 201.5), (u, tip, 184), .94, STONE)
    for z in (87.5, 91.5, 182.6):
        v = foot+(tip-foot)*(z-base)/(shoulder-base)
        d.block(left-.58, edge-.58, right+.58, v+.65, z, z+.82, FRAME, SILVER)
    d.wall((right, foot), (left, foot), 184, 201.5, windows('ritz', 46, 5, 8, 42))
    d.lid(left, foot, right, tip, 184, STONE)
    for u in (67, 95):
        d.block(u, -264.7, u+12, -261, 184, 185, SAND, HEDGE)
    roof = _patch(FRAME, 27, 48)
    roof[:, ::5] = SILVER
    roof[::6] = FASCIA
    d.quad((left, edge, 210), (right, edge, 210), (left, foot, 201.5), roof)
    for v, z in ((edge, 210), (foot, 201.5)):
        d.beam((left, v, z), (right, v, z), .96, PALE)
    d.block(76, -285, 98, -273, 201.5, 208, FASCIA, ROOF)
    d.plant(78, -280, 208, 5)
    d.block(86.6, edge-.4, 87.4, edge+.38, 209, 211, RED, RED)


def front_300(d):
    """Stepped condominium wings and the pool terrace on the John St lofts."""
    d.block(-150, -259, -116, -201, 0, 6, 'lobby')
    d.block(-117, -258, -89, -245, 0, 6, 'atrium')
    d.block(-151, -259, -139, -203, 6, 131, 'loft', ROOF, FRAME, 40)
    d.block(-139, -260, -117, -248, 6, 142, 'loft', FASCIA, FRAME, 44)
    d.block(-139, -248, -116, -199, 6, 150, 'loft', FRAME, IRON, 46)
    d.block(-117, -259, -89, -244, 6, 51, 'loft', STONE, FRAME, 14)
    # Individual guards let the slab shadows slide down the glass as the
    # sun moves. The cuts alternate at the south-east corner.
    frost = (0xcedee0, 0x44526a)
    for j in range(46):
        z = 6+j*144/46
        gap = 1 if j % 4 > 1 else 0
        d.block(-133+gap, -199.25, -115.7, -197.45, z, z+.44, PALE, SILVER, FASCIA)
        d.block(-133+gap, -197.62, -115.7, -197.32, z+.44, z+1.62, frost, PALE)
        d.block(-116.1, -225-gap, -114.4, -198.5, z, z+.32, SILVER, FRAME, FASCIA)
        for v in (-224, -213):
            d.block(-114.5, v, -114.18, v+9, z+.32, z+1.4, GLASS, FRAME)
        if j < 40:
            d.block(-151.6, -237, -150.8, -210, z, z+.37, FASCIA, FRAME)
            d.wall((-151.6, -210), (-151.6, -237), z+.37, z+1.39, GLASS)
        if j < 14:
            d.block(-109, -244.2, -90, -242.9, z, z+.31, FRAME, SILVER, FASCIA)
            d.wall((-90, -242.9), (-109, -242.9), z+.31, z+1.4, GLASS)
    for u in (-150, -141, -138, -133.6):
        v = -203.1 if u < -139 else -199.1
        d.block(u-.56, v-.34, u+.55, v+.62, 6, 131 if u < -139 else 153, IRON, FRAME)
    # The white piers separate the dark west grid from the pale guards.
    for x in (-138.7, -136.3, -133.9):
        d.block(x-.58, -199.28, x+.58, -198.18, 6, 154, PALE, SILVER)
    for x in (-147.4, -144.2):
        d.block(x-.33, -203.22, x+.33, -202.48, 6, 131, IRON, FRAME)
    # Black vertical screens surround the mechanical penthouse.
    louvers = _patch(FASCIA, 5, 22)
    louvers[:, ::2] = IRON
    d.block(-139, -247, -116, -199, 150, 156, louvers, ROOF)
    d.block(-135, -241, -117, -201, 156, 157.5, FASCIA, FRAME)
    d.block(-132, -236, -120, -208, 157.5, 158, FRAME, FASCIA)
    for v in range(-234, -208, 8):
        d.plant(-131, v, 158, 3)
    d.plant(-147, -247, 131)
    d.plant(-147, -219, 131)
    d.plant(-133, -257, 142, 4)
    # Pool and miniature cabanas read from the observation deck.
    d.block(-115, -252, -91, -245, 51, 51.45, SILVER, STONE)
    water = _patch((0x72cdd1, 0x217487), 13, 44)
    y, x = np.indices(water.shape[:2])
    water[((x*3+y//2) % 19 < 3)] = (0x9ce5e1, 0x3e8794)
    d.lid(-114, -251.4, -92, -245.62, 51.7, water)
    d.block(-116, -259, -90, -258, 51, 52.5, STONE, HEDGE)
    d.block(-115, -257, -109, -251.6, 51, 51.45, SILVER, STONE)
    d.lid(-114, -256.4, -109.6, -251.4, 51.7, water[:, :10])
    for u in (-108, -102):
        d.block(u, -257.5, u+4, -253, 51, 52.5, BRONZE, PALE)
    for u in (-97, -95, -93):
        d.block(u, -256.8, u+1, -253, 51, 51.46, FRAME, PALE)
    d.block(-116.6, -237, -115.7, -229, 6, 144, FASCIA, SILVER)
    _canopy(d, -145, -123, -196, -200, 4.4)
    d.sign(-132, -196.8, 6.25, '300', 2.8)


def _drum(d, cx, cy, height, radius):
    from orbit_landmarks import cap_quads
    angles = np.deg2rad(np.arange(15, 360, 30))
    ring = np.stack([np.cos(angles), np.sin(angles)], axis=1)*radius + (cx, cy)
    # Snap around a common centre in exporter coordinates before tiling.
    m = d.rotation[:2, :2]
    offsets = np.rint((ring-(cx, cy)) @ m * 8)
    xy = (offsets + np.rint(np.array([cx, cy]) @ m * 8)) @ m.T/8
    for k, p in enumerate(xy):
        q = xy[(k+1) % len(xy)]
        d.wall(p, q, 0, 8, windows('lobby', 6, 1, k+1))
        face = _patch((0x87b0bb, 0x274554), 77, 9)
        face[:, 1:7] = GLASS if k % 6 < 2 else (0x7399a8, 0x1c354a)
        face[1::7, 2:8] = (0x7296a6, 0x4986a2)
        face[::7] = FRAME
        face[:, ::4] = SILVER
        d.wall(p, q, 8, height-1, face)
        d.wall(p, q, height-1, height, PALE)
    for p, a, b in cap_quads(xy):
        d.quad((*p, height), (*a, height), (*b, height), SILVER)


def _dish(d, u, v, z, size):
    """Tilted receiving bowl with a steel pedestal and a tiny feed horn."""
    from orbit_landmarks import cap_quads
    angle = np.deg2rad(np.arange(15, 360, 30))
    rim = np.column_stack((size*np.cos(angle)+u, size*.78*np.sin(angle)+v,
                           z+size*(1.55-.62*np.sin(angle))))
    d.block(u-.46, v-.46, u+.46, v+.46, z, z+size*1.6, FASCIA)
    for a, b, c in cap_quads(rim):
        # The renderer draws both sides. A second coplanar quad would hide
        # the bright receiver and flicker as the camera moves.
        d.quad(a, b, c, PALE)
    d.beam((u, v, z+size*1.55), (u, v+.58*size, z+2.16*size), .27, IRON)
    for p, q in zip(rim, np.roll(rim, 1, axis=0)):
        d.beam(p, q, .26, SILVER)


def _studio(d, x, y, width, depth, top, yaw, tone, ident=False):
    angle = math.radians(yaw)
    c, s = math.cos(angle), math.sin(angle)
    def xy(dx, dy):
        return (x+dx*c-dy*s, y+dx*s+dy*c)
    w, h = width/2, depth/2
    points = [xy(-w, -h), xy(w, -h), xy(w, h), xy(-w, h)]
    grid = _patch(tone, 19, 28)
    grid[:, ::7] = FASCIA
    grid[::6] = FRAME
    for k, p in enumerate(points):
        q = points[(k+1) % 4]
        d.wall(p, q, 48, top-.86, grid)
        d.wall(p, q, top-.86, top, STONE)
    roof = _patch(ROOF, 86, 76)
    roof[:, ::17] = FRAME
    roof[::21] = FRAME
    roof[[0, -1]] = roof[:, [0, -1]] = STONE
    if ident:
        # Painted red gem on the broad main studio lid. The gaps between
        # petals are part of the roof coating and stay dark after sunset.
        v, u = np.mgrid[-42.5:43, -37.5:38]
        u *= width/depth*86/76
        r = np.hypot(u, v)
        petals = (np.abs(np.arctan2(v, u)/(math.pi/4)+.5) % 1)
        mark = (r < 6) | ((r > 7.5) & (r < 15) & (abs(petals-.5) < .41))
        mark |= (r > 16.5) & (r < 22) & (abs(petals-.5) < .43)
        mark |= ((r > 23) & (r < 28) & (np.minimum(abs(u), abs(v)) < 7))
        roof[mark] = (0xce3c35, 0x6d2636)
    d.quad((*points[0], top), (*points[1], top), (*points[3], top), roof)


def cbc(d):
    """250 Front. Broadcast grid, silver rotunda and three roof studios."""
    d.block(-63, -323, 43, -210, 0, 8, 'lobby', None)
    d.block(-65, -325, 45, -207, 8, 48, 'broadcast', ROOF, STONE, floors=10)
    # Deep granite supergrid in front of the red steel and studio walls.
    for u in np.linspace(-64.5, 44.5, 8):
        for v in (-325, -207):
            d.block(u-.66, v-.54, u+.66, v+.54, 0, 49, STONE, PALE)
    for v in np.linspace(-324, -208, 9):
        for u in (-65, 45):
            d.block(u-.6, v-.66, u+.6, v+.66, 0, 49, STONE, PALE)
    for z in (8, 20, 32, 44, 47.4):
        for v in (-325, -207):
            d.block(-65.6, v-.47, 45.6, v+.47, z, z+1.06, STONE, PALE)
        for u in (-65, 45):
            d.block(u-.54, -325, u+.54, -207, z, z+1.1, STONE, PALE)
    blank = _patch((0x355972, 0x17293c), 18, 21)
    blank[::4] = blank[:, ::5] = FASCIA
    for u in (-65.5, 45.5):
        d.block(u-.76, -287, u+.76, -259, 11, 43, blank, FRAME)
        d.block(u-.91, -287, u+.91, -281, 11, 43, RUBY, FASCIA)
    d.block(-51, -207.6, -38, -205.9, 10, 39.5, blank, FRAME)
    d.block(-52, -207.2, -48, -205.6, 11, 40, RUBY, FASCIA)
    d.sign(-44.8, -205.3, 21, 'CBC', 6)
    # The cylinder projects through the Front Street wall and roof.
    _drum(d, 25, -213, 54, 12)
    _canopy(d, 10, 40, -199.8, -207, 7.1, RUBY)
    for x in (11, 39):
        d.block(x-.4, -201, x+.4, -200.2, 0, 7.2, FRAME, RUBY)
    d.block(-70, -265, -62, -239, 7.4, 8.2, RUBY, RUBY, FASCIA)
    for v in (-263, -253, -242):
        d.beam((-69, v, 7.9), (-65, v, 11.5), .43, RUBY)
    _studio(d, 8, -295, 39, 38, 62, -10, (0x537688, 0x20304a))
    _studio(d, -28, -256, 35, 46, 69, 0, RUBY, True)
    _studio(d, -31, -221, 43, 24, 54, -12, (0x526d7b, 0x192939))
    # A low skylight above the atrium, with pitched north and south lights.
    for v, side in ((-271, 1), (-243, -1)):
        left, right = (-8, 23) if side > 0 else (23, -8)
        sky = _patch((0x74a0ad, 0x224963), 22, 46)
        sky[::7] = sky[:, ::5] = SILVER
        sky[4::11, 1::5] = LAMP
        d.quad((left, v, 48), (right, v, 48), (left, -257, 54), sky)
    d.beam((-8, -257, 54), (23, -257, 54), .74, FRAME)
    for u in (-8, 23):
        for v in range(-271, -243):
            a, b = (v, v+1) if u > 0 else (v+1, v)
            z = 54-abs(v+257.5)*.42
            d.wall((u, a), (u, b), 48, z, GLASS)
    for u, v in ((-60, -316), (-60, -295), (-60, -276), (-60, -254), (-34, -309)):
        d.plant(u, v, 48, 3)
    for u in (-60, -50):
        d.block(u, -318, u+1.22, -246, 48, 48.82, FASCIA, FRAME)
    for v, r in [(-279, 3.8), (-269, 3.6), (-258, 4.1), (-246, 3.6), (-234, 3.2)]:
        _dish(d, 36, v, 48, r)
    d.plant(-2, -239, 48, 4)
    d.plant(13, -239, 48, 4)
    d.block(-42, -276, -41, -275, 69, 73, FRAME, SILVER)
    d.block(-42, -276, -41, -275, 73, 73.7, RED, RED)


def _plates(d, rows, style):
    """Close a common podium under a stepped plan with independent heights.

    Each east/west run is one row of the City outline. Between rows only
    the visible portions of the return are emitted. The mullions stay in
    register even where a floor steps back by a whole hotel room.
    """
    def skin(a, b, low, high, index):
        if high <= low or a == b:
            return
        spacing = 4.06 if style == 'pint' else 3.16
        floors = max(1, round((high-low)/spacing))
        material = windows(style, math.dist(a, b), floors, index)
        d.wall(a, b, low, high, material)
        if low == 6:
            d.wall(a, b, 0, low, windows('lobby', math.dist(a, b), 1, index))
    for i, (v0, v1, x0, x1, height) in enumerate(rows):
        d.lid(x0, v0, x1, v1, height, ROOF)
        for x, side in ((x0, -1), (x1, 1)):
            a, b = (v1, v0) if side == -1 else (v0, v1)
            skin((x, a), (x, b), 6, height-1, i+side)
            d.wall((x, a), (x, b), height-1, height, STONE)
            d.block(x-.3, v0, x+.3, v1, height-.65, height+.42, STONE, PALE)
        for v, side in ((v0, -1), (v1, 1)):
            if 0 <= i+side < len(rows):
                _, _, left, right, top = rows[i+side]
                pieces = ((x0, max(left, x0), 6), (min(x1, right), x1, 6),
                          (max(x0, left), min(x1, right), top))
            else:
                pieces = ((x0, x1, 6),)
            for a, b, z in pieces:
                if a >= b or z >= height:
                    continue
                p, q = ((b, v), (a, v)) if side == 1 else ((a, v), (b, v))
                skin(p, q, z, height-1, i+side+2)
                d.wall(p, q, max(height-1, z), height, STONE)
                d.block(a, v-.3, b, v+.3, height-.65, height+.42, STONE, PALE)


def front_277(d):
    """Fifteen office storeys at John, with the sliced, re-entrant corners."""
    bands = [(-172, -167, -49, -25), (-167, -162, -54, -23),
             (-162, -157, -59, -23), (-157, -153, -63, -26),
             (-153, -148, -67, -31), (-148, -143, -67, -36),
             (-143, -123, -67, -40), (-123, -119, -64, -37),
             (-119, -115, -60, -37), (-115, -111, -56, -37),
             (-111, -107, -52, -40)]
    _plates(d, [(*row, 63) for row in bands], 'pint')
    # Small light wells and two staggered rows of service equipment.
    d.block(-62, -151, -45, -124, 63, 64.3, FASCIA, FRAME)
    d.block(-49, -165, -34, -152, 63, 64.6, FASCIA, FRAME)
    for y in (-148, -141, -134):
        d.plant(-58, y, 64.3, 3)
    d.plant(-46, -161, 64.6, 3)
    d.block(-50, -154, -48, -145, 63, 64.9, FRAME, FASCIA)
    d.block(-47, -144, -45.5, -114, 63, 64.1, FRAME, SILVER)
    # Sloping greenhouse wraps the long John Street wall, then turns to
    # follow the serrated corner. Heavy concrete portals lean over the pub.
    eaves = [(-70, -124), (-70, -155), (-51, -175.5), (-26, -175.5)]
    ridge = [(-66, -124), (-64, -152), (-48, -170), (-26, -170)]
    for i in range(3):
        p, q, top = np.array(eaves[i]), np.array(eaves[i+1]), np.array(ridge[i])
        offset = top-p
        bays = round(np.linalg.norm(q-p)/2.8)
        glass = _patch(GLASS, 14, 5*bays)
        glass[::6] = glass[:, ::5] = FRAME
        glass[1:6, 1::5] = (0x668b9d, 0x6d755d)
        d.quad((*p, 3.2), (*q, 3.2), (*top, 10.2), glass)
        d.wall(p, q, 0, 3.2, windows('lobby', np.linalg.norm(q-p), 1, i))
        d.beam((*p, 3.2), (*q, 3.2), .56, IRON)
        for start in np.linspace(p, q, bays+1):
            d.beam((*start, 3.2), (*np.add(start, offset), 10.2), .36, SILVER)
        if i < 2:
            # A folded strip hides the change of pitch at the corner.
            join = np.subtract(ridge[i+1], q)
            for k in range(10):
                a = q + offset*(k+1)/10
                b = q + join*(k+1)/10
                d.wall(a, b, 3.2+.7*k, 3.9+.7*k, GLASS)
    concrete = (0xd2ae89, 0x49373a)
    for x in (-47, -31):
        d.beam((x, -170.6, .58), (x, -174, 14.8), 2.1, concrete)
        d.beam((x, -169.8, 1), (x, -171.75, 14.8), 2.55, concrete)
    d.block(-48.35, -175.2, -29.65, -170, 13.85, 16.42, concrete, STONE, BRONZE)
    d.block(-43.75, -176.15, -34.25, -173.4, 4.65, 8.95, IRON, RUBY, IRON)
    d.sign(-39, -176.55, 5.22, 'PINT', 3.18, north=True)
    d.sign(-39, -175.56, 14.2, '277', 1.88, north=True)


def intercontinental(d):
    """225 Front. Two diagonal guest-room wings flank the central core."""
    _plates(d, [
        (-174, -170, 165, 176, 33), (-170, -166, 165, 180, 37.5),
        (-166, -162, 172, 184, 83.5), (-162, -158, 174, 188, 83.5),
        (-158, -154, 174, 192, 83.5), (-154, -150, 174, 196, 83.5),
        (-150, -146, 175, 199, 83.5), (-146, -142, 177, 199, 83.5),
        (-142, -126, 180, 199, 83.5), (-126, -122, 180, 202, 83.5),
        (-122, -118, 180, 206, 83.5), (-118, -114, 184, 210, 83.5),
        (-114, -110, 188, 213, 83.5), (-110, -106, 192, 213, 83.5),
        (-106, -102, 196, 213, 83.5), (-102, -98, 200, 217, 59),
        (-98, -94, 204, 220, 57), (-94, -91.5, 208, 221, 55),
    ], 'hotel')
    # Angled headers accent the bronze-coloured reveals in the end wings.
    for p, q in [((174, -166), (199, -150)), ((180, -118), (196, -102))]:
        d.beam((*p, 83.8), (*q, 83.8), .7, STONE)
    d.block(178, -158, 187, -147, 83.5, 84.7, BRONZE, ROOF)
    d.block(184, -147, 195, -120, 83.5, 84.7, BRONZE, FRAME)
    for v in (-143, -136, -129):
        d.plant(186, v, 84.7)
    d.block(198, -117, 205, -107, 83.5, 84.5, FRAME, ROOF)
    d.plant(198.5, -114, 84.5)
    # Hotel lettering sits on the east-facing spine above Simcoe Street.
    d.block(198.8, -149, 199.45, -126.4, 78.5, 82.2, BRONZE, STONE)
    d.sign(199.7, -137.7, 78.8, 'INTERCONTINENTAL', 2.3, east=True)
    d.sign(178, -166.6, 75, 'I', 6, north=True)
    d.block(163, -173, 184, -159, 0, 9, 'atrium', GLASS, floors=2)
    _canopy(d, 163, 185, -177, -171, 5.35)
    for u in (166, 182):
        for dx in (-2, 2):
            d.beam((u, -175, .3), (u+dx, -175, 5.35), .44, SILVER)
        d.block(u-.7, -175.7, u+.7, -174.3, 0, .76, FRAME, (0xa297b8, 0x9e79ec))


def mtcc_north(d):
    """Front Street glazing, transverse exhibit bays and rail-side docks."""
    back = -91.5
    # Low service connection follows the full OSM boundary under the
    # last diagonal hotel wing. Stop clear of both the UP and GO tracks.
    d.block(180, -120, 207, -91.8, 0, 16.2, 'office', FRAME, floors=4)
    d.block(179, -118, 197, -92.4, 16.2, 22.6, FASCIA, ROOF)
    d.plant(183, -99, 22.6, 3)
    d.block(-41, -145, 181, back, 0, 24.5, FASCIA, ROOF)
    d.block(-37, -162, 171, -144, 0, 8, 'lobby', None)
    # Sloping steel and glass wall behind the three projecting entry bays.
    d.wall((-32, -162), (167, -162), 8, 25, windows('atrium', 199, 4), (0, 17))
    for u in range(-32, 168, 9):
        d.beam((u, -162.25, 8), (u, -145.25, 25), .57, FRAME)
    for i in range(3):
        x0, x1 = 35+23*i, 56+23*i
        d.wall((x0, -173), (x1, -173), 7.3, 28, windows('atrium', 21, 5, i), (0, 19))
        d.lid(x0, -154, x1, -144, 28, FRAME)
        for u in (x0, x1):
            d.beam((u, -173, 7), (u, -154, 28), 1.26, SILVER)
            for k in range(7):
                a, b = ((-144, -173+k*2.7) if u == x0 else (-173+k*2.7, -144))
                d.wall((u, a), (u, b), 7+k*3, 10+k*3, GLASS)
        d.wall((x1, -144), (x0, -144), 24.5, 28, FASCIA)
        d.beam((x0, -173, 7.3), (x1, -173, 7.3), .8, SILVER)
    _canopy(d, 24, 114, -176.5, -162, 6.7)
    for x in range(26, 115, 11):
        d.beam((x, -174, 0), (x, -174, 6.8), .88, FRAME)
    # Framed live screen in marquees.js, centre (65, −177.4, 8.4).
    d.block(57.8, -177.1, 72.2, -175.9, 5.5, 11.3, IRON, FASCIA)
    d.block(78.2, -176.74, 89.8, -175.9, 6.3, 10.45, FASCIA, FRAME)
    d.sign(84, -176.98, 6.6, 'MTCC', 3.5, north=True)
    for x in (28, 50, 72, 94):
        d.block(x, -163, x+12, -161, 0, 5.7, FRAME, None)
        d.wall((x+.5, -163.25), (x+11.5, -163.25), .25, 5.28,
               windows('lobby', 11, 1, x))
        d.block(x, -172, x+11.4, -171, 6.25, 6.8, FRAME, None, LAMP)
    for x in (8, 121, 142):
        d.block(x, -168, x+10, -165, 0, 1.2, STONE, HEDGE)
    # The eleven roof bays read as a single continuous hall at a distance.
    for k in range(11):
        x = -34+18*k
        roof = _patch((0x9b9fa0, 0x242e42), 46, 18)
        roof[:, 0] = FASCIA
        roof[:, -1] = FRAME
        roof[::9] = (0x8e9698, 0x21293b)
        d.lid(x, -145, x+18, -100, 24.83, roof)
        d.block(x, -145, x+.72, -100, 24.5, 25.5, FRAME, SILVER)
        d.block(x+1, -143, x+16, -141, 24.5, 25.3, FASCIA, GLASS)
        d.block(x+.6, -100.7, x+17.7, -99.5, 24.5, 25.2, FRAME, PALE)
    d.block(-36, -99.8, 179, -92.5, 24.5, 25.6, FRAME, SILVER)
    for x in (-20, 27, 89, 137):
        d.block(x, -108, x+12, -96, 24.9, 27.5, FRAME, ROOF)
        d.plant(x+1.5, -106, 27.5, 3)
        d.block(x+4, -123, x+6, -107, 24.9, 26, FRAME, SILVER)
        d.block(x+6, -122.5, x+11.5, -121, 24.9, 25.8, FRAME, FASCIA)
    for x in (4, 61, 115):
        d.block(x, -137, x+9, -133, 24.9, 26.7, FRAME, FASCIA)
        d.block(x+.48, -136.5, x+8.5, -133.5, 26.7, 27.1, FASCIA, GLASS)
        d.block(x+8.2, -127, x+16.8, -124.6, 24.9, 25.5, FRAME, SILVER)
    for z in (7.6, 13, 18, 23.4):
        d.block(-41, back-.5, 181, back+.38, z, z+.67, FRAME, SILVER)
    # Back-of-house air intakes, a service catwalk and canopy sconces.
    # A few lit bays break the long rear wall, keeping the train legible.
    intake = _patch(FASCIA, 8, 23)
    intake[1::2] = IRON
    intake[:, ::7] = FRAME
    for x in (-33, 14, 49, 94, 127, 157):
        d.wall((x+10, back+.31), (x, back+.31), 18.8, 22.8, intake)
    d.block(-39, back-.5, 178, back+.9, 11.7, 12, FASCIA, SILVER, IRON)
    for x in (-25, 7, 39, 71, 103, 135, 167):
        d.block(x, back+.22, x+1.55, back+.92, 7.85, 8.37, LAMP, FRAME, LAMP)
        d.block(x-1.03, back+.35, x-0.67, back+.92, 12, 23.8, FASCIA, FRAME)
    shutter = _patch(IRON, 11, 9)
    shutter[::2] = FASCIA
    shutter[:, [0, -1]] = SILVER
    shutter[-1, 3:6] = LAMP
    for x in range(-28, 178, 16):
        d.wall((x+8, back+.4), (x, back+.4), 1, 7, shutter)
        d.block(x-1, back-.38, x+9, back+.74, 7, 7.51, FASCIA, FRAME, IRON)
        d.block(x+10, back-.6, x+11, back+.43, 1, 24.8, FRAME, SILVER)


def skywalk_path():
    """Use the same five named spans as district_ground._bridges()."""
    from district_ground import local, read
    from orbit_roofs import local as street
    way = next(o for o in read('rail_detail') if o['osm_way'] == 32023075)
    return np.array([street(*local(p), 0, 0) for p in way['lonlat']])


def _vault(d, a, b, width, spring, rise, deck=False, first=False):
    """Curved glass, end hoops, tie rods and the load-bearing lower beam."""
    e = np.subtract(b, a)
    length = np.linalg.norm(e)
    e /= length
    across = np.array([-e[1], e[0]])
    bays = max(2, round(length/5.7))
    t = np.linspace(0, length, bays+1)

    def point(dist, offset, height):
        return (*np.add(a, e*dist+across*offset), height)

    if deck:
        # Preserve the original .65 m model's 13th and 15th-cell heights.
        d.beam(point(0, 0, 9.1), point(length, 0, 9.1), width*2, FRAME, 1.3)
        for sign in (-1, 1):
            edge = sign*width
            p, q = (0, length) if sign < 0 else (length, 0)
            wall = windows('atrium', length, 1, 7+sign)
            wall[1] = (0x68868f, 0xa58360)
            d.quad(point(p, edge, 9.75), point(q, edge, 9.75), point(p, edge, spring), wall)
            for z, paint in [(9.56, IRON), (10.38, FRAME), (spring, SILVER)]:
                d.beam(point(0, edge, z), point(length, edge, z), .38, paint)
            for k, x in enumerate(t):
                if first or k:
                    d.beam(point(x, edge, 9.75), point(x, edge, spring), .28, FRAME)
                if k != bays:
                    z0, z1 = (10, spring) if k % 2 else (spring, 10)
                    d.beam(point(x, edge*1.035, z0), point(t[k+1], edge*1.035, z1), .32, SILVER)
    angles = np.linspace(-math.pi/2, math.pi/2, 7)
    profile = list(zip(width*np.sin(angles), spring+rise*np.cos(angles)))
    for k, ((v, z), (v1, z1)) in enumerate(zip(profile, profile[1:])):
        pane = _patch(GLASS if k in (0, 4, 5) else (0x7398a8, 0x233e58), 3, 8*bays)
        pane[0] = FASCIA
        pane[:, ::4] = FRAME
        if k in (1, 4):
            pane[2, 1::8] = (0x96b7be, 0xe1b679)
        d.quad(point(0, v, z), point(length, v, z), point(0, v1, z1), pane)
        for x in (t if first else t[1:]):
            d.beam(point(x, v, z), point(x, v1, z1), .32, SILVER)


def skywalk(d):
    path = skywalk_path()
    for i, (a, b) in enumerate(zip(path, path[1:])):
        _vault(d, a, b, 3, 12.8, 2.72, True, i == 0)
    # Glazed joints enclose the direction changes. No full-height support
    # can occupy the rail cut, including beneath the two long diagonal spans.
    for u, v in path[1:-1]:
        d.block(u-3.07, v-3.07, u+3.07, v+3.07, 8.5, 9.72, FASCIA, FRAME, FRAME)
        d.block(u-3, v-3, u+3, v+3, 9.72, 14.2, 'atrium', FRAME)
        d.block(u-2.57, v-2.57, u+2.57, v+2.57, 14.2, 15.72, GLASS, SILVER)
    # The original mapped east gallery (way 366983679) provides the walls
    # up to 15 m. Cap it from the tower at Lower Simcoe to Union Station.
    d.block(248, -119, 262.5, -102, 15, 21.2, 'atrium', FRAME)
    d.block(251.5, -122, 259, -118, 15, 22.4, FASCIA, SILVER)
    d.block(250, -118, 261, -104, 21.2, 21.8, FRAME, GLASS)
    for x in (250, 255.5, 261):
        d.beam((x, -118, 22), (x, -104, 22), .47, SILVER)
    _vault(d, (262, -113), (302, -113.5), 5.3, 15, 4.9, first=True)
    _vault(d, (302, -113.5), (399, -115), 4.63, 15, 4.9)
    for x in (301, 384):
        d.block(x-1.4, -123, x+1.4, -118, 15, 16.5, FASCIA, SILVER)
    d.block(398.8, -120, 405, -109, 15, 19, 'atrium', FRAME)


BUILDERS = (cbc, simcoe_place, rbc_centre, ritz_carlton, td_terrace, front_300,
            intercontinental, front_277, mtcc_north, skywalk)


def add(mesh, placement):
    """Emit the district through the same material and shadow pass as the city."""
    uses = {simcoe_place: 'office', rbc_centre: 'office', ritz_carlton: 'ritz',
            td_terrace: 'office', front_300: 'home', front_277: 'office',
            intercontinental: 'hotel'}
    for builder in BUILDERS:
        detail = Detail(mesh, placement)
        builder(detail)
        with facade(mesh, uses.get(builder, 'public')):
            detail.flush()

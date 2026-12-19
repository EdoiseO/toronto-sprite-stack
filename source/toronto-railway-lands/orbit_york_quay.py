"""The terminal warehouse and arts buildings at York Quay. See YORK-QUAY.md.

Coordinates are local metres, with positive u along Queens Quay and positive
v towards the water. The basis is shared with the Bremner blocks to the north.
"""
import math

import numpy as np

from orbit_materials import facade
from orbit_southcore import (
    _Site, _rect, _rgb, _equipment, _membrane, _plant, _curtain,
    C, S, SILVER, CHARCOAL, SEAM, ROOF, MOSS, GLASS, CLEAR, WOOD, LAMP,
)

TERMINAL = 'Queens Quay Terminal'
CENTRE = 'Harbourfront Centre'
GALLERY = 'Survey block 461194'
CONCERT = 'Survey block 461178'
PAVILION = 'Survey block 461176'
PARCELS = {
    TERMINAL: (357, 423, 469, 620),
    CENTRE: (175, 241, 436, 545),
    GALLERY: (244, 290, 521, 600),
    CONCERT: (126, 172, 543, 588),
    PAVILION: (169, 196, 516, 537),
}


def reserve(name, heights, x, y):
    """Clear the original cells and leave neighbouring building groups intact."""
    if name not in PARCELS:
        return heights
    left, right, back, front = PARCELS[name]
    u, v = C*x-S*y, S*x+C*y
    replace = (u > left) & (u < right) & (v > back) & (v < front)
    return np.where(replace, 0, heights)


CONCRETE = (0xd9c7ab, 0x514952)
CORNICE = (0xeee0c6, 0x716459)
SILL = (0xaa967c, 0x41353b)
BRONZE = (0x62564a, 0x2f2832)
ZINC = (0x52847e, 0x29444a)
JADE = (0x729e91, 0x344f4e)
AZURE = (0x8bb4c5, 0x395e79)
SKY = (0xa4cad6, 0x5588a6)
STEEL = (0xe2e6e4, 0x5e6f84)
PORCELAIN = (0xf0eee4, 0xafbec9)
BRICK = (0xa15442, 0x572e2c)
CLAY = (0x844234, 0x392432)
RUST = (0xb8634b, 0x603b35)
RED = (0xbf4038, 0xad4339)
BLUE = (0x235b86, 0x284c69)
WATER = (0x549eae, 0x246174)


def _pairs(data):
    """Unpack two RGB integers per texel into the two scene atlases."""
    data = np.asarray(data, np.uint32)
    return tuple(((a[..., None] >> [16, 8, 0]) & 255).astype(np.uint8)
                 for a in (data[..., 0], data[..., 1]))


def _type(word, horizontal=True):
    """Hand-drawn 5×7 capitals for the stack and the small terminal fascia."""
    letters = {
        'A': (14, 17, 17, 31, 17, 17, 17), 'E': (31, 16, 16, 30, 16, 16, 31),
        'H': (17, 17, 17, 31, 17, 17, 17), 'I': (14, 4, 4, 4, 4, 4, 14),
        'L': (16, 16, 16, 16, 16, 16, 31), 'M': (17, 27, 21, 21, 17, 17, 17),
        'N': (17, 25, 21, 21, 19, 17, 17), 'O': (14, 17, 17, 17, 17, 17, 14),
        'P': (30, 17, 17, 30, 16, 16, 16), 'Q': (14, 17, 17, 17, 21, 18, 13),
        'R': (30, 17, 17, 30, 20, 18, 17), 'S': (15, 16, 16, 14, 1, 1, 30),
        'T': (31, 4, 4, 4, 4, 4, 4), 'U': (17, 17, 17, 17, 17, 17, 14),
        'W': (17, 17, 17, 21, 21, 21, 10), 'Y': (17, 17, 10, 4, 4, 4, 4),
        "'": (4, 4, 8, 0, 0, 0, 0), ' ': (0,)*7,
    }
    glyphs = []
    for ch in word:
        bit = np.asarray(letters[ch])[:, None] & (1 << np.arange(4, -1, -1))
        glyphs.append(np.pad(bit != 0, ((0, 1), (0, 1))) if ch != ' ' or horizontal
                      else np.zeros((3, 6), bool))
    return np.concatenate(glyphs, axis=1 if horizontal else 0)


def _strip(site, a, b, z, depth, thickness, material, top=None):
    """Extrude a cornice outwards from an edge of any orientation."""
    a, b = np.asarray(a), np.asarray(b)
    dx, dy = (b-a)/math.dist(a, b)
    n = depth*np.array([dy, -dx])
    c, d = a+n, b+n
    site.wall(a, c, z, z+thickness, material)
    site.wall(c, d, z, z+thickness, material)
    site.wall(d, b, z, z+thickness, material)
    site.quad((*c, z+thickness), (*d, z+thickness), (*a, z+thickness), top or material)
    site.quad((*c, z), (*a, z), (*d, z), SILL)


def _warehouse_windows(count, seed):
    """Seven office levels, with narrow three-light windows above stone aprons."""
    j, i = np.indices((7*8, count*12))
    window = np.random.default_rng(seed).integers(0, 100, (7, count))
    key = window[j//8, i//12]
    data = np.empty((*j.shape, 2), np.uint32)
    data[:] = CONCRETE
    x, y = i % 12, j % 8
    glass = (x >= 1) & (x < 11) & (y >= 2) & (y < 7)
    data[glass] = (0x4b6c84, 0x182c3e)
    data[glass & (key % 4 == 0)] = (0x66869a, 0x1d3345)
    data[glass & (key < 18), 1] = 0xc18d63
    data[glass & (key < 9), 1] = 0xffdfa3
    data[glass & (key > 92), 1] = 0x91bbce
    data[glass & ((x == 4) | (x == 7) | (y == 6))] = BRONZE
    data[(x >= 1) & (x < 11) & (y == 1)] = SILL
    data[y == 0] = CORNICE
    return _pairs(data)


def _warehouse(site):
    # The original plate had 10 by 23 bays on a nominal 6.1 m grid. The
    # south edge now follows the sloping shoreline south of the clock axis.
    ring = [(357.75, 477), (418.75, 477), (418.75, 616), (357.75, 605.75)]
    site.walls(ring, 0, 6.125, 1, 'lobby')
    site.lid(ring, 30, CONCRETE)
    for i, (a, b) in enumerate(zip(ring, np.roll(ring, -1, axis=0))):
        bays = (10, 23, 10, 22)[i]
        site.wall(a, b, 6.125, 29.5, _warehouse_windows(bays, i+1))
        site.wall(a, b, 29.5, 30., CONCRETE)
        axis = (b-a)/math.dist(a, b)
        for j, p in enumerate(np.linspace(a, b, bays+1)):
            # At the north entry the two central bays are behind the tower.
            if i == 0 and 4 <= j <= 6:
                continue
            w = .65 if j % 5 == 0 else .41
            _strip(site, p-axis*w, p+axis*w, 0, .48, 29.5, CONCRETE, CORNICE)
            _strip(site, p-axis*(w+.12), p+axis*(w+.12), 0, .62, 1.2, SILL)
        _strip(site, a, b, 5.675, .75, .45, CORNICE)
        _strip(site, a, b, 28.75, .625, .45, CORNICE)
        _strip(site, a, b, 29.75, .9, .4, CORNICE)
    for x in (361, 367, 373, 379, 398, 404, 410, 416):
        site.box(x, 476.9, .35, 4.5, .75, 4.8, BRONZE, SILL)
        for side in (-1, 1):
            site.box(x+side*1.05, 476.45, .7, 1.92, .3, 4, GLASS, LAMP)


def _clock(site):
    """Pale enamel dials facing Queens Quay and York Slip. Role 16 adds hands."""
    x, y = 388.25, 475.5
    site.box(x, 475.25, 0, 16, 11.5, 30, CONCRETE, SILL)
    site.box(x, 475.5, 30, 13.5, 11.75, 1., SILL, CORNICE)
    site.box(x, y, 31, 10.75, 10.75, 10.5, CONCRETE, SILL)
    site.box(x, y, 41.5, 11.25, 11.25, .5, CORNICE)
    site.box(x, y, 42, 8.75, 8.75, .5, ZINC, JADE)
    for step in (-4., -2., 0., 2., 4.):
        site.box(x+step, y+5.375, 31., .625, .75, 10.5, CORNICE)
        site.box(x-5.375, y+step, 31., .75, .625, 10.5, CORNICE)
    for side in (-1, 1):
        for j, w in enumerate((.45, .55, .8)):
            u = x+side*(6.4+j*.57)
            site.box(u, 469.5, 0, w, .5, 30.5-j*.875, SILL if j == 1 else CORNICE)
        for v in (470.25, 472.625, 475.):
            site.box(x+side*8., v, 1., .5, .75, 28.875, CORNICE)
        site.box(x+side*5.1, 470.17, 30, .86, 1., 11.88, CORNICE)
        site.box(x+5.17, y+side*5., 30, .75, .75, 11.88, CORNICE)
    for u in np.linspace(x-5, x+5, 7):
        site.box(u, 469.35, 7, 1.1, .42, 21.6, BRONZE)
        for z in np.arange(7.25, 28, 3.1):
            site.box(u, 469.025, z, .8, .25, 2.5, GLASS)
        site.box(u, 469.125, 28.6, 1.2, .5, .55, CORNICE)
        site.box(u, 469.25, .3, 1.4, .75, 4.9, GLASS)
    for u in (-6, 6):
        site.box(x+u, 467., 0, .55, .55, 5.65, SILL)
    site.box(x, 467.875, 5.5, 17., 5.125, .5, ZINC, SKY)
    site.deck(x, 467.875, 5.5, 17., 5.125, SILL, underside=True)
    for u in np.arange(-8, 9, 2):
        site.box(x+u, 467.875, 6., .25, 5.25, .25, JADE)
    # Both dials share a single atlas patch. Keep the image y-axis downward
    # so the renderer can reuse the Toronto hour and minute hand directions.
    j, i = np.indices((48, 48))-23.5
    r = np.hypot(i, j)
    ticks = (r > 13.5) & (r < 17) & (abs(np.sin(6*np.arctan2(j, i))) < .28)
    dial = np.empty((48, 48, 2), np.uint32)
    dial[:] = CONCRETE
    dial[r < 22] = SILL
    dial[r < 20] = BRONZE
    dial[r < 18.5] = (0xf2edcf, 0xffe0a6)
    dial[ticks | (r < 1.8)] = CHARCOAL
    start = site.mesh.atlas([im.reshape(-1, 3) for im in _pairs(dial)])
    faces = []
    for u, v in ((0, -1), (1, 0)):
        p = np.array([x+u*5.65, y+v*5.65, 36.25])
        right = np.array([v*3.875, -u*3.875, 0.])
        up = np.array([0., 0., 3.875])
        faces.append((p-right+up, p+right+up, p-right-up))
    site.mesh.append(np.asarray(faces) @ site.transform, 48, 48, start, 16)
    # Roof flag on the north tower, visible in the management photographs.
    site.box(x, y, 42.5, .25, .25, 6.75, BRONZE, CORNICE)
    flag = np.full((11, 22, 2), RED, np.uint32)
    flag[:, 5:17] = PORCELAIN
    for row, bits in enumerate((0, 16, 16, 56, 186, 511, 254, 124, 16, 16, 0)):
        flag[row, 6:15][(bits & (1 << np.arange(9))) > 0] = RED
    a, b = (x, y, 46.625), (x+4.25, y+.625, 46.625)
    site.quad(a, b, (x, y, 48.875), _pairs(flag))
    site.quad(b, a, (x+4.25, y+.625, 48.875), _pairs(flag))


def _atrium(site, centre, direction, radius, top, letters=False):
    """A faceted glass bow and a lower, projecting curved entrance canopy."""
    cx, cy = centre
    axis = np.array(direction, float)/np.linalg.norm(direction)
    out = np.array([axis[1], -axis[0]])
    arc = np.linspace(-1, 1, 11)
    shape = np.array([centre+radius*a*axis+4*(1-a*a)*out for a in arc])
    for i, (a, b) in enumerate(zip(shape, shape[1:])):
        site.wall(a, b, 0, top, _curtain(math.dist(a, b), round(top/3.5), 'crown', i, 3))
        site.wall(a, b, top, top+.65, JADE)
        _strip(site, a, b, 4.5, 2., .4, ZINC, SKY)
        site.box(*a, 0, .34, .34, top+.65, SILVER)
    site.lid(shape, top+.65, SKY, step=.28)
    if letters:
        word = _type("QUEEN'S QUAY TERMINAL")
        fascia = _pairs(np.where(word[..., None], PORCELAIN, ZINC))
        # The strip follows the bowed glass with a matching type segment
        # per face. Its first column is at the visitor's left.
        for i in range(1, 9):
            p, q = shape[i]+out*.3, shape[i+1]+out*.3
            lo, hi = round((8-i)*word.shape[1]/8), round((9-i)*word.shape[1]/8)
            site.wall(p, q, 5.125, 6.125, tuple(a[::-1, lo:hi][:, ::-1] for a in fascia))


def _residences(site):
    """Two narrow wings, staggered balcony cut-outs and a garden open to sky."""
    for side, outer, south in ((-1, 364, 602), (1, 412.5, 605.5)):
        inner = outer-side*14.5
        u, v = (inner+outer)/2, (490+south)/2
        depth = south-490
        site.box(u, v, 30, 14.5, depth, 1.5, SEAM, SILVER)
        for level in range(4):
            z = 31.5+level*3.125
            # The deck extends past the glass line at the balcony recesses.
            site.box(u, v, z, 14.75, depth+.38, .375, SILVER, CORNICE)
            site.deck(u, v, z, 14.75, depth+.38, SEAM, underside=True)
            lo, hi = z+.375, z+3.125
            glass = _curtain(depth, 1, 'ice', level+1, 14+side)
            site.wall((inner, v+side*depth/2), (inner, v-side*depth/2), lo, hi, glass)
            site.wall((u-7.25, 490), (u+7.25, 490), lo, hi,
                      _curtain(14.5, 1, 'ice', level+1, 21+side))
            site.wall((u+7.25, south), (u-7.25, south), lo, hi,
                      _curtain(14.5, 1, 'ice', level+1, 41+side))
            edges = np.linspace(v-side*depth/2, v+side*depth/2, 19)
            for i, (a, b) in enumerate(zip(edges, edges[1:])):
                balcony = (i+level//2+side) % 4 == 1 or (i in (0, 17) and level > 1)
                x = outer-side*(2.25 if balcony else 0)
                panes = _curtain(abs(b-a), 1, 'ice', i+level*19, 11+side)
                panes[0][:] = (panes[0].astype(int)*2+_rgb(SKY[0]))//3
                site.wall((x, a), (x, b), lo, hi, panes)
                if balcony:
                    site.wall((outer, a), (x, a), lo, hi, ZINC)
                    site.wall((x, b), (outer, b), lo, hi, JADE)
                    site.wall((outer, a), (outer, b), lo, lo+.875, AZURE)
                    site.wall((outer, a), (outer, b), lo+.875, lo+1.125, STEEL)
                    if (level+i) % 3:
                        site.box(x+side, a+side, lo, .9, .9, .5, CONCRETE, MOSS)
                else:
                    site.box(outer, a, lo, .4, .45, hi-lo, STEEL)
        site.box(u, v, 44., 15., depth+.5, .875, JADE, ZINC)
        # A recessed service floor and green sheet-metal perimeter at the top.
        site.box(u, v, 44.875, 10.75, depth-4, 1., GLASS, _membrane(10.75, depth-4))
        for y in (v-37, v+37):
            _equipment(site, u, y, 45.875, 6, 13, 1.25, horizontal=False)
        for y in np.arange(505, 594, 9):
            site.box(u+side*5.8, y, 44.875, .55, 6.5, .55, JADE, SILVER)
    # The former model inverted this structure and put its highest floors
    # in the middle of the light well. Keep a continuous garden below.
    site.box(388.25, 551.5, 30, 19.5, 89., .75, ZINC, MOSS)
    site.deck(388.25, 551.5, 30.875, 2.5, 88., CORNICE)
    for sign in (-1, 1):
        u = 388.25+5.65*sign
        for i, y in enumerate((514, 522, 541, 550, 558, 578, 587)):
            _plant(site, u+sign*(i % 2), y, 30.75, .72+.1*(i % 4))
            site.box(u-sign*2, y, 30.75, .5, .5, .875, SEAM, LAMP)
        # Small reflecting basins beside the footpath and raised atrium roof.
        site.box(u, 532, 30.75, 6.5, 10., .65, SILL, WATER)
        site.box(u, 567, 30.75, 6.5, 10., 1.38, ZINC, SKY)
        for y in range(563, 572, 2):
            site.box(u, y, 32.125, 6.8, .25, .25, SILVER)
    for y, z in ((504, 34.5), (536, 37.625), (572, 34.5), (594, 40.75)):
        site.box(388.25, y, z, 20, 2.875, .5, ZINC, CONCRETE)
        site.deck(388.25, y, z, 20, 2.875, SEAM, underside=True)
        for sign in (-1, 1):
            site.box(388.25, y+sign*1.375, z+.5, 20, .25, 1., AZURE, STEEL)


def _terminal(site):
    _warehouse(site)
    _clock(site)
    _residences(site)
    _atrium(site, (357.75, 586), (0, -1), 11., 27.5, letters=True)
    _atrium(site, (418.75, 539), (0, 1), 11., 24.)
    _atrium(site, (389, 610.9), (-61, -10.25), 11., 27.5)
    for side in (-1, 1):
        x = 388.25+side*16
        for y in (485, 607 if side == 1 else 602):
            site.box(x, y, 30., 9., 3., 1.25, ZINC, SKY)
        for y in (496, 524, 578):
            site.box(388.25+side*27.75, y, 30., 2., 6., .75, SILL, MOSS)


def _solar(site, x, y, z, width, rows):
    """Tilt successive blue photovoltaic racks towards the water."""
    j, i = np.indices((12, round(width*4)))
    seams = (i % 4 == 0) | (j % 6 == 0)
    cells = np.where(seams[..., None], (0x61798e, 0x273847), (0x273f5e, 0x101f30))
    panel = _pairs(cells)
    for k in range(rows):
        v = y+3.75*k
        site.box(x, v, z, width, 2.75, .18, CHARCOAL)
        site.box(x, v-1.25, z+.18, width, .25, .625, SEAM)
        a = (x-width/2, v-1.375, z+.875)
        b = (x+width/2, v-1.375, z+.875)
        c = (x-width/2, v+1.375, z+.25)
        site.quad(a, b, c, panel)


def _centre(site):
    """Harbourfront Centre, including the north-east doors and the craft wing."""
    # The east face carries the existing three-dimensional Harbourfront sign.
    site.panes(_rect(218.5, 484., 39., 56.), 0, 6.25, 1, 'lobby')
    site.box(218.5, 484., 6.25, 39., 56., 10.5, CHARCOAL, _membrane(39., 56.))
    for y in np.linspace(457, 511, 19):
        site.box(199., y, .35, .7, .5, 16.625, SEAM, SILVER)
        site.box(238., y, .35, .7, .5, 16.625, SEAM, SILVER)
    for u in (199., 238.):
        site.box(u, 484., 6., .75, 56., .45, ROOF, SILVER)
        site.box(u, 484., 14.5, .75, 56., 1.25, GLASS, SILVER)
        site.box(u, 484., 16.25, .75, 56., .5, SEAM, SILVER)
    for y in (464, 503.5):
        for z in (7.5, 10.75):
            site.box(238., y, z, .45, 11., 2., GLASS, SEAM)
    # The main entry faces the passage off Lower Simcoe. The sidewalk
    # between the canopy columns and the road continues to the workshop.
    site.box(239.25, 461.5, 5.25, 3.75, 10., .55, STEEL, SKY)
    site.deck(239.25, 461.5, 5.25, 3.75, 10., LAMP, underside=True)
    for y in (457, 466):
        site.box(240.75, y, 0, .4, .45, 5.25, SILVER)
    for y in np.arange(458, 466, 1.75):
        site.box(238.25, y, .2, .5, 1.5, 3.75, GLASS)
        site.box(238.625, y+.625, 1., .22, .25, 1.25, LAMP)
    site.panes(_rect(218.5, 446.75, 37., 18.5), 0, 6., 1, 'lobby')
    site.panes(_rect(218.5, 446.75, 37., 18.5), 6., 14.875, 2, 'reveal')
    site.box(220.5, 450, 14.875, 27, 12, .5, SEAM, ROOF)
    for x in np.arange(200, 238, 3.7):
        site.box(x, 437.5, 0., .42, .75, 15., CHARCOAL, SILVER)
    site.panes(_rect(188., 447.25, 24., 18.5), 0, 10.75, 2, 'lobby',
               _membrane(24, 18.5))
    site.panes(_rect(197.75, 484., 3., 55.), 0, 11.75, 2, 'lobby')
    site.panes(_rect(209.5, 526.75, 17., 29.5), 0, 9.625, 2, 'lobby')
    site.panes(_rect(226., 524., 16., 24.), 0, 14.375, 3, 'reveal')
    for x in (204, 210, 216):
        site.box(x, 541.5, 0., .75, 1., 9.875, SILVER)
    for x in (209, 228):
        _solar(site, x, 459, 16.75, 15., 14)
    _equipment(site, 218.5, 480.5, 16.75, 3., 12., 1., horizontal=False)
    _solar(site, 220, 446.5, 15.375, 22., 2)
    _solar(site, 226., 515., 14.375, 11., 5)
    # Low freestanding pavilion separating the west lawn and concert stage.
    site.panes(_rect(182., 525., 22., 16.), 0, 6.75, 1, 'lobby',
               _membrane(22, 16))
    _equipment(site, 182, 524, 6.75, 7, 4, 1.)


def _stack(site):
    """White vertical lettering is embedded in the round brick chimney."""
    centre = np.array([278., 563.5])
    angle = (np.arange(18)-.5)*math.pi/9
    circle = np.column_stack((np.cos(angle), np.sin(angle)))
    letters = _type('THE POWER PLANT', horizontal=False)[::-1, ::-1]
    inscription = np.pad(letters[:, 1:].repeat(3, axis=1), ((0, 0), (6, 6)))
    j, i = np.indices((len(inscription), 9))
    mortar = ((i+(j//3 % 2)*2) % 5 == 0) & (j % 3 == 0)
    brick = np.where(mortar[..., None], CLAY, BRICK)
    for radius, lo, hi, ink in (
            (3.375, 0, 14.625, CLAY), (3.25, 14.625, 15.125, SILL),
            (2.875, 15.125, 37., BRICK), (3., 37., 37.5, CLAY),
            (3.125, 37.5, 38.125, RUST), (3., 38.125, 38.5, CLAY)):
        ring = centre+radius*circle
        for k, (a, b) in enumerate(zip(ring, np.roll(ring, -1, axis=0))):
            material = ink
            if ink == BRICK:
                wall = brick.copy()
                band = (k+1) % 9
                if band < 3:
                    wall[inscription[:, 9*band:9*(band+1)]] = PORCELAIN
                material = _pairs(wall)
            site.wall(a, b, lo, hi, material)
        site.lid(ring, hi, CLAY, step=.3)
    site.lid(centre+circle*2.35, 38.625, (0x373136, 0x151727), step=.25)


def _industrial(site, x, y, width, depth, top, windows):
    """Brick buttresses, dark steel sashes and projecting lintels."""
    site.box(x, y, 0, width, depth, top, BRICK, _membrane(width, depth))
    ring = _rect(x, y, width, depth)
    for i, (a, b) in enumerate(zip(ring, np.roll(ring, -1, axis=0))):
        dx, dy = (b-a)/math.dist(a, b)
        axis, out = np.array([dx, dy]), np.array([dy, -dx])
        count = round(math.dist(a, b)/4.5)
        for j, p in enumerate(np.linspace(a, b, count+1)):
            _strip(site, p-axis*.34, p+axis*.34, 0, .45, top-.25, RUST, CLAY)
            if j == count or i not in windows:
                continue
            span = math.dist(a, b)/count
            left = p+axis*1.05+out*.2
            right = p+axis*(span-1.05)+out*.2
            site.wall(left, right, 3., top-2.75, _curtain(span, 3, 'reveal', j, 4))
            _strip(site, left, right, 2.75, .25, .35, SILL)
            _strip(site, left, right, top-2.75, .25, .375, CLAY)
        _strip(site, a, b, top-.65, .625, .65, CLAY, SILL)


def _plant_gallery(site):
    """The theatre, low connecting lobby, gallery and former boiler chimney."""
    _industrial(site, 268., 533., 36., 22., 23.25, (0, 3))
    site.deck(268., 533., 23.375, 28., 14., _membrane(28, 14))
    _equipment(site, 266., 533., 23.375, 12., 6., 1.5)
    site.panes(_rect(268., 552.5, 28., 17.), 0, 10.875, 2, 'lobby')
    site.box(266., 552.5, 10.875, 18., 17., 1., SEAM, SKY)
    for y in range(545, 561, 3):
        site.box(266., y, 11.875, 18., .375, .25, STEEL)
    site.box(282., 552., 4.75, 4.25, 14., .65, CHARCOAL, AZURE)
    for y in (547., 551., 555.):
        site.box(282.25, y, .25, .7, 3.25, 4., GLASS)
        site.box(282.625, y, 4.25, .25, 3.75, .4, LAMP)
    site.box(286.25, 537., 3., .625, 7., 11., RED)
    for z in (5, 7, 9):
        site.box(286.625, 537., z, .25, 4.5, .625, PORCELAIN)
    _industrial(site, 265., 577., 37., 32., 14.375, (1, 2, 3))
    # The gallery's light well runs north to south under a glazed clerestory.
    site.box(265., 577., 14.375, 6.25, 26., 1., SEAM, SKY)
    for side in (-1, 1):
        u = 265.+side*3.125
        a, b, c = (265., 577.-side*13, 16.625), (u, 577.-side*13, 15.375), (
            265., 577.+side*13, 16.625)
        site.quad(a, b, c, AZURE)
    for y in range(565, 591, 3):
        site.box(265., y, 16.5, .625, 1., .25, STEEL)
    for x in (253., 276.):
        _equipment(site, x, 582., 14.375, 6., 10., 1.5, horizontal=False)
    _stack(site)
    for y in (558, 561, 564):
        site.box(285., y, 0, 1.5, 2.75, .5, CLAY, MOSS)
        _plant(site, 285., y, .5, .58)


def _concert(site):
    """A quarter-circle amphitheatre opening southwest to the lake."""
    cx, cy = 163., 550.
    site.box(159.5, 549., 0, 21., 12., 8.75, CHARCOAL, _membrane(21, 12))
    site.box(166.5, 559., 0, 7., 9., 8.75, CHARCOAL, SEAM)
    site.box(156., 557., 0, 14., 14., 1.25, SEAM, WOOD)
    site.box(159., 552., 8.75, 22., 17., 1., SEAM, _membrane(22., 17.))
    _equipment(site, 164, 548., 9.75, 7, 4, 1.25)
    for x in (149., 162.):
        site.box(x, 560., 1.25, .625, .625, 8.25, STEEL)
        site.box(x, 559., 4.25, 1.5, 1.5, 3., CHARCOAL)
    for i in range(5):
        site.box(151.+2*i, 555.5, 7., .875, .875, .625, SEAM, LAMP)

    def point(angle, radius, z):
        return np.array([cx-radius*math.cos(angle), cy+radius*math.sin(angle), z])

    def profile(r):
        return 9.375+3.25*math.sin(math.pi*(r-10)/28)

    # Open-air seating. Each bank faces inwards, and two wider gaps form
    # radial aisles. The solid roof in the old survey filled this entire bowl.
    edges = np.linspace(0, math.pi/2, 13)
    for row, radius in enumerate(np.arange(16, 34, 1.75)):
        height = .5+row*.25
        for j, (a, b) in enumerate(zip(edges, edges[1:])):
            if j in (3, 8):
                continue
            p, q = point(a, radius, height), point(b, radius, height)
            middle = (a+b)/2
            back = point(middle, 1.15, 0)-point(middle, 0, 0)
            site.quad(p, q, p+back, SEAM)
            site.quad(q, p, q-[0, 0, height], CHARCOAL)
            site.quad(q+back, p+back, q+back+[0, 0, .675], BLUE)
            site.quad(p+back, q+back, p+back+[0, 0, .675], SEAM)
    # Faceted canopy with a curved radial section, pale steel truss and
    # interleaved skylight strips. The deck is open along the entire lake arc.
    radii = np.linspace(11., 36., 10)
    for j, (a, b) in enumerate(zip(edges, edges[1:])):
        for r, s in zip(radii, radii[1:]):
            p, q = point(a, s, profile(s)), point(b, s, profile(s))
            mid = (a+b)/2
            inward = point(mid, r-.2, profile(r))-point(mid, s, profile(s))
            ink = (0x93b6c5, 0x38536a) if j % 3 else (0xc4d7d8, 0x536a7b)
            site.quad(q, p, q+inward, ink)
            site.quad(p, q, p+inward, AZURE)
            if j % 2 == 0:
                side = np.array([math.sin(a), math.cos(a), 0.])*.42
                first = p+[0, 0, .2]
                last = point(a, r, profile(r)+.2)
                site.quad(first, last, first+side, STEEL)
        p, q = point(a, 36, profile(36)), point(b, 36, profile(36))
        for dz in (-1.75, -.125):
            site.quad(q+[0, 0, dz], p+[0, 0, dz], q+[0, 0, dz+.375], STEEL)
        # Cross-bracing on the exposed curved rim.
        for k in (-1, 1):
            a0 = q+[0, 0, -.875+.7*k]
            a1 = p+[0, 0, -.875-.7*k]
            site.quad(a0, a1, a0+[0, 0, .25], STEEL)
    for a in edges[::3]:
        x, y, z = point(a, 35.875, profile(36))
        site.box(x, y, 0, .625, .625, z+.25, STEEL)
        site.box(x, y, z-1.75, .875, .875, .42, LAMP)


def add(mesh, placement):
    site = _Site(mesh, placement)
    # _clock directly emits two live role-16 dials. Only the buffered static
    # geometry goes into a façade range. Reuse its atlas and phase for the
    # next block so that the window patterns and texture offsets stay stable.
    _terminal(site)
    with facade(mesh, 'terminal'):
        site.flush()
    site.points.clear()
    site.atlas.clear()
    _centre(site)
    _plant_gallery(site)
    _concert(site)
    with facade(mesh, 'public'):
        site.flush()

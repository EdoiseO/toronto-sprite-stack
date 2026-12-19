"""Bathurst Quay Common, Ireland Park and the City Waterfront Building.

Local u runs towards the promenade and v along the banks to Ireland Park.
Only the exposed 1929 bin walls belong to the architectural wash. See BATHURST.md.
"""
import math

import numpy as np

from orbit_materials import facade
from orbit_southcore import _Site, _rect, _rgb


ORIGIN = (-735, 827)
ANGLE = -32
C, S = math.cos(math.radians(ANGLE)), math.sin(math.radians(ANGLE))
SOUTH = (3, 30.5)
RADIUS = 4.25
PITCH_U, PITCH_V = 8.25, 7.75
_LOTS = {}
for bounds, ids, names in (
    ((-12, 18, -14, 52), (460649,), ()),
    ((2, 18, -58, -10), (951574,), ()),
    ((-92, -42, 43, 60), (460650, 460651), ('City block 9 / 21',)),
    ((-39, 11, -152, -62), (460656,), ('City block 8 / 20',)),
):
    aliases = (f'{prefix} {i}' for i in ids for prefix in ('Survey block', 'City tower'))
    for label in (*names, *aliases):
        _LOTS[label] = bounds


def local(x, y):
    dx, dy = x-ORIGIN[0], y-ORIGIN[1]
    return C*dx + S*dy, -S*dx + C*dy


def reserve(name, heights, x, y):
    """Clear the measured buildings only. Keep the ferry slip and nearby blocks."""
    if name not in _LOTS:
        return heights
    u, v = local(x, y)
    a, b, c, d = _LOTS[name]
    cut = (u > a) & (u < b) & (v > c) & (v < d)
    return np.where(cut, np.zeros((), dtype=heights.dtype), heights)


class _Quay(_Site):
    def __init__(self, mesh, placement):
        super().__init__(mesh, placement)
        self.transform, origin = placement(*ORIGIN, 0, ANGLE, 1)
        self.offset = origin @ self.transform.T

    def quad(self, p, q, r, material):
        super().quad(*(np.asarray((p, q, r)) + self.offset), material)


# Concrete in the mineral finish installed during the restoration.
CAST = (0xc6bfb1, 0x404657)
CAP = (0xdedacf, 0x51596b)
SHADE = (0x918e85, 0x313849)
JOINT = (0x686961, 0x1f2838)
ROOF = (0x838686, 0x283544)
RIM = (0xb9bec0, 0x43556b)
METAL = (0x59676d, 0x273345)
STEEL = (0x364751, 0x152134)
GLASS = (0x486981, 0x162a3a)
SKY = (0x7396ad, 0x2d4254)
WARM = (0x678596, 0xe9b174)
LAMP = (0xf0dabc, 0xffcc8c)
BRICK = (0xaa624a, 0x4c302f)
BUFF = (0xcca578, 0x584538)


def _paired(pixels):
    return tuple(((pixels[..., i, None] >> [16, 8, 0]) & 255).astype(np.uint8)
                 for i in (0, 1))


def _outline():
    """One watertight perimeter. Stop each circular arc where its neighbour starts."""
    a, b = math.acos(PITCH_U/(2*RADIUS)), math.asin(PITCH_V/(2*RADIUS))
    points, shading = [], []
    # East row and middle of south face. Rotate through 180° for the other half.
    for sign in (1, -1):
        for i in range(6):
            if i < 5:
                x, y = PITCH_U, (i-2)*PITCH_V
                lo, hi = (a-math.pi if not i else -b), (math.pi-a if i == 4 else b)
            else:
                x, y = 0, PITCH_V*2
                lo, hi = a, math.pi-a
            n = math.ceil((hi-lo)*RADIUS/.9)
            for k in range(n):
                t = lo + (hi-lo)*k/n
                points.append((SOUTH[0]+sign*(x+RADIUS*math.cos(t)),
                               SOUTH[1]+sign*(y+RADIUS*math.sin(t))))
                # Recesses stay legible even when the sun is nearly overhead.
                shading.append(min(k, n-k-1, 3))
    return np.array(points), shading


def _bins(site):
    ring, shading = _outline()
    folds = ((0x928e85, 0x292f3e), (0xaba599, 0x343a4a), (0xb9b3a6, 0x3c4251), CAST)
    for p, q, i in zip(ring, np.roll(ring, -1, axis=0), shading):
        site.wall(p, q, 1, 30.5, folds[i])
    with facade(site.mesh, 'malt'):
        site.flush()
    # Keep the shared footing and the scalloped roof out of the floodlights.
    for p, q in zip(ring, np.roll(ring, -1, axis=0)):
        site.wall(p, q, 0, 1, SHADE)
        site.wall(p, q, 30.5, 30.95, CAP)
    site.lid(ring, 30.95, ROOF, step=.38)
    for i in (-1, 1):
        x = SOUTH[0] + i*PITCH_U
        for j in range(-2, 3):
            y = SOUTH[1] + j*PITCH_V
            site.box(x, y, 30.95, 1.75, 1.5, .48, SHADE, RIM)
            site.box(x, y, 31.43, 1.2, 1.1, .18, METAL)


def _lettering():
    """Two rows of mineral-painted lettering on the north bank. Never emissive."""
    glyph = {
        'A': (14, 17, 17, 31, 17, 17, 17), 'C': (15, 16, 16, 16, 16, 16, 15),
        'D': (30, 17, 17, 17, 17, 17, 30), 'E': (31, 16, 16, 30, 16, 16, 31),
        'G': (15, 16, 16, 23, 17, 17, 15), 'I': (14, 4, 4, 4, 4, 4, 14),
        'L': (16, 16, 16, 16, 16, 16, 31), 'M': (17, 27, 21, 21, 17, 17, 17),
        'N': (17, 25, 21, 21, 19, 17, 17), 'O': (14, 17, 17, 17, 17, 17, 14),
        'T': (31, 4, 4, 4, 4, 4, 4), '.': (0, 0, 0, 0, 0, 0, 12), ' ': (0,)*7,
    }
    image = np.empty((71, 96, 2), np.uint32)
    image[:] = CAST
    for line, z in [('CANADA MALTING', 54), ('CO. LIMITED', 45)]:
        text = np.hstack([np.asarray(glyph[ch])[:, None] >> np.arange(5, -1, -1) & 1
                          for ch in line])[:, 1:]
        i = (image.shape[1]-text.shape[1])//2
        # Orbit quads start at the bottom and increase toward the viewer's left.
        image[z:z+7, i:i+text.shape[1]][text[::-1, ::-1] != 0] = (0x463930, 0x141923)
    return _paired(image)


def _windows(bays, rows=1, base=CAST, lit=False, tall=False):
    """Deep steel frames and paired panes under the headhouse lintels."""
    j, i = np.indices((rows*9, bays*8))
    face = np.empty((*j.shape, 2), np.uint32)
    face[:] = base
    a, b = i % 8, j % 9
    bay = i//8 + j//9*5
    light = (a >= 1) & (a < 6) & (b >= 1) & (b < (8 if tall else 6))
    face[light] = GLASS
    face[light & (bay % 3 != 1)] = SKY
    if lit:
        face[light & (bay % 3 == 0)] = WARM
    face[light & ((a == 3) | (b == 4))] = STEEL
    face[(a <= 6) & (b == 0)] = SHADE
    return _paired(face)


def _storey(site, x, y, w, d, lo, hi, rows=1, base=CAST, lit=False, tall=False):
    ring = _rect(x, y, w, d)
    for p, q in zip(ring, np.roll(ring, -1, axis=0)):
        bays = max(1, round(math.dist(p, q)/3.8))
        site.wall(p, q, lo, hi, _windows(bays, rows, base, lit, tall))
    site.deck(x, y, hi, w, d, ROOF)


def _headhouse(site, x, y, w, d, z, height):
    """Process towers, where the original survey's peak heights actually belong."""
    site.box(x, y, z, w, d, height-z-13, CAST, SHADE)
    _storey(site, x, y, w, d, height-13, height-.6, rows=3)
    site.box(x, y, height-.6, w+.4, d+.4, .6, CAP, ROOF)
    site.deck(x, y, height+.16, w-1.2, d-1.2, SHADE)
    site.box(x-w*.2, y, height, 1.5, 1.5, .72, METAL, RIM)
    for side in (-1, 1):
        # Tall service risers in the shadow of the projecting corner piers.
        for f in (-.4, .4):
            site.box(x+side*w/2, y+f*d, z, .42, .63, height-z-.6, CAP)
        site.box(x+side*(w/2+.36), y+d*.3, z, .35, .35, height-z-2, METAL)


def _elevators(site):
    # South catwalk, scale house and stepped lift towers stop short of the
    # promenade connection. Its former conveyor spans have been removed.
    _storey(site, 3, 30, 11.4, 39.2, 30.95, 36.5)
    site.box(3, 30, 36.5, 11.9, 39.6, .5, CAP, ROOF)
    site.box(3, 31, 37, 1.3, 34, .33, RIM, SHADE)
    site.box(3, 8.4, 0, 17, 13.2, 31, CAST)
    _headhouse(site, 3.5, 6.2, 9.5, 12.2, 0, 54.4)
    _headhouse(site, -5, 3.5, 7, 6, 0, 51.7)
    _storey(site, 9.65, 5, 2.7, 8, 29, 48, rows=4, base=SHADE)
    site.box(-1.55, 4.1, 0, 1.3, 8.5, 48.5, SHADE, RIM)
    # North bins are completely hidden inside a rectangular concrete envelope.
    _storey(site, 10, -36.5, 12, 39, 0, 4.3, tall=True)
    ring = _rect(10, -36.5, 12, 39)
    sign = _lettering()
    for i, (p, q) in enumerate(zip(ring, np.roll(ring, -1, axis=0))):
        site.wall(p, q, 4.3, 38.1, sign if i in (1, 3) else CAST)
    site.box(10, -36.5, 38.1, 12.4, 39.4, .44, CAP, SHADE)
    _storey(site, 10, -36.5, 12, 39, 38.54, 45.45)
    site.box(10, -36.5, 45.45, 12.48, 39.5, .55, CAP, ROOF)
    site.deck(10, -36.5, 46.15, 11.2, 38, SHADE)
    for y in range(-52, -20, 6):
        site.box(8.4, y, 46.15, 1.7, 1.6, .5, METAL, RIM)
    _headhouse(site, 12, -13, 8, 8, 0, 62.1)
    _headhouse(site, 6, -13, 4, 8, 0, 57.5)
    site.box(10.4, -8.73, 0, 1.05, .5, 53, SHADE, RIM)


def _mural():
    """A tiny lake and skyline study for the waterfront centre's public art."""
    y, x = np.indices((18, 40))
    image = np.empty((*x.shape, 2), np.uint32)
    image[:] = (0x7fb7c5, 0x365969)
    image[(x-11)**2+(y-12)**2 <= 17] = (0xf9be53, 0x815337)
    for i, h in enumerate((3, 6, 4, 7, 5, 8, 4, 6, 4, 3)):
        image[(x//4 == i) & (y < 4+h)] = ((0x52848a, 0x234454), (0x306081, 0x1b394b))[i % 2]
    image[(x == 19) | ((abs(x-19) <= 1) & (y == 13))] = (0xd35a48, 0x79363b)
    image[y <= 3] = (0x378da3, 0x24445f)
    image[(x % 13 < 6) & (y == 1)] = (0x7ac5cb, 0x446c7e)
    image[(x % 16 < y-3) & (y <= 9)] = CAP
    return _paired(image)


def _school(site):
    """Three brick levels shared by the neighbourhood centre and schools."""
    ring = np.array([(-35, -138.5), (-3.5, -149.5), (9, -147), (9.5, -138), (.5, -86),
                     (.5, -65.5), (-8, -65.5), (-8, -64), (-35, -64), (-35, -74),
                     (-29.5, -74), (-29.5, -89), (-35, -89)])
    for p, q in zip(ring, np.roll(ring, -1, axis=0)):
        bays = max(1, round(math.dist(p, q)/4.1))
        site.wall(p, q, 0, 4.8, _windows(bays, base=BRICK, lit=True, tall=True))
        site.wall(p, q, 4.8, 5.25, BUFF)
        site.wall(p, q, 5.25, 13.9, _windows(bays, 2, BRICK) if bays > 1 else BRICK)
        site.wall(p, q, 13.9, 14.5, RIM)
    site.lid(ring, 14.5, ROOF)
    # Recessed Éireann Quay entrance, brick piers and mural panels.
    for y in range(-137, -104, 4):
        site.box(-35.2, y, 0, .58, .75, 5.13, BRICK, BUFF)
    for x in (-33, -29, -25, -21, -17, -13, -9):
        site.box(x, -63.84, 0, .74, .5, 5.12, BRICK, BUFF)
    site.box(-32.3, -81.5, 0, 5.4, 15, 10.8, BRICK, ROOF)
    site.box(-35.25, -81.5, 0, .55, 8.6, 4.3, STEEL)
    site.wall((-35.65, -77.5), (-35.65, -85.5), .1, 4.2, _windows(3, base=METAL, lit=True, tall=True))
    site.box(-35.8, -81.5, 4.3, 2.4, 12.8, .44, BUFF, RIM)
    for y in (-74.8, -88.2):
        site.box(-35.5, y, 0, 1.4, 1.3, 10.95, BRICK, RIM)
    site.wall((-35.2, -90.5), (-35.2, -102.5), 6.1, 13.3, _mural())
    site.wall((-11, -63.8), (-26, -63.8), 6.1, 13.3, _mural())
    # The 2021 retrofit put 100 kW of PV here. Sloped rows break the
    # silhouette from above. Frames and cells share a texture on each row.
    for n, x, y, w in [(10, -21, -134, 17), (5, -4, -136, 11)]:
        j, i = np.indices((8, w*4))
        cells = np.empty((*j.shape, 2), np.uint32)
        cells[:] = (0x365373, 0x142339)
        cells[(i % 4 == 0) | (j == 0)] = (0x789099, 0x2b3648)
        panel = _paired(cells)
        for k in range(n):
            v = y+4.2*k
            site.quad((x-w/2, v, 15.4), (x+w/2, v, 15.4), (x-w/2, v+2.4, 14.74), panel)
            site.wall((x-w/2, v), (x+w/2, v), 14.5, 15.4, METAL)
    site.box(-17, -77, 14.5, 13, 11.5, 2.4, SHADE, RIM)
    for x in (-21, -17, -13):
        site.box(x, -77, 16.9, 3.1, 5, .66, METAL, STEEL)
        for y in (-78, -76):
            site.box(x, y, 17.56, 1.6, 1.35, .24, SHADE)
    for y in (-111, -101, -91):
        site.box(-6, y, 14.5, 4.6, 4.6, 1.5, RIM, METAL)
        site.box(-6, y, 16, 3.4, 3.4, .27, STEEL)


def _rail(site, x, y, z, w, d):
    ring = _rect(x, y, w, d)
    for a, b in zip(ring, np.roll(ring, -1, axis=0)):
        n = math.ceil(math.dist(a, b)/3.5)
        for u, v in np.linspace(a, b, n, endpoint=False):
            site.box(u, v, z, .22, .22, 1.05, METAL)
        site.wall(a, b, z+.9, z+1.1, METAL)
        site.wall(b, a, z+.9, z+1.1, METAL)


def _corleck(site):
    """Former Canada Malting offices and the new double-height event hall."""
    _storey(site, -81.25, 51, 17.5, 11, 0, 8.45, 2, BUFF, lit=True, tall=True)
    site.box(-81.25, 51, 8.45, 17.9, 11.45, .56, CAP, ROOF)
    _storey(site, -62.75, 51, 19.5, 12, 0, 9.4, 1, BUFF, lit=True, tall=True)
    site.box(-62.75, 51, 9.4, 20.1, 12.4, .6, CAP, ROOF)
    site.deck(-62.75, 51, 10.15, 18, 10.8, (0xb08b67, 0x574440))
    _rail(site, -62.75, 51, 10.13, 18, 10.8)
    site.box(-70, 53.5, 10.15, 3.6, 5, 2.2, METAL, RIM)
    site.box(-48, 53, 0, 8, 6.5, 9.1, BUFF, RIM)
    site.box(-48, 53, 9.1, 8.45, 7.1, .34, CAP, ROOF)
    site.wall((-43.8, 50), (-43.8, 56), .2, 8.65, _windows(2, 2, BUFF))
    for v in (49.6, 56.4):
        site.box(-48, v, 2.7, 5.4, .32, 4.6, GLASS)
    # Art Deco entrance on the park side and adjacent level entry.
    site.box(-73.4, 45.2, 0, 4.7, 1.2, 9.5, CAP, RIM)
    site.box(-73.4, 44.4, .62, 3.1, .55, 7.9, GLASS)
    for u in (-74.6, -73.4, -72.2):
        site.box(u, 44, .6, .22, .33, 8.3, BUFF)
    site.box(-73.4, 44.54, 3.4, 4.7, 1.24, .42, RIM)
    site.box(-79, 45.1, 0, 3.8, .8, 3.3, STEEL)
    for j in range(4):
        site.box(-73.4, 44.05+j*.27, 0, 4.6, .36, .18*(j+1), CAP)
    # Flanking stair enclosures with rounded steel returns and recessed glazing.
    for x, y, side in [(-89.4, 51, -1), (-53, 50.5, 1)]:
        t = np.linspace(0, math.pi, 14)
        ring = np.c_[x+side*np.sin(t)*1.96, y-3*np.cos(t)]
        if side < 0:
            ring = ring[::-1]
        for j, (p, q) in enumerate(zip(ring, ring[1:])):
            site.wall(p, q, 0, 9.8, SKY if j % 3 == 1 else METAL)
            site.wall(p, q, 9.8, 10.7, RIM)
        site.lid(ring, 10.7, RIM, step=.3)


def _memorial(site):
    """Ireland Park. Split columns, glass beacon and five bronze silhouettes."""
    stone = (0x555051, 0x292733)
    rough = (0x3c4144, 0x1b2029)
    bronze = (0x4e4536, 0x543929)
    glass = (0xa0b8b5, 0xb3dbc7)
    # A broken wall at the western end. Small cuts in the Kilkenny limestone
    # take light from below, with a warmer texture on the recessed faces.
    for i, h in enumerate((1.8, 2.7, 3.3, 4.4, 4.8, 4.2, 3.35, 2.9, 2.2)):
        x, y = -21.8+i*1.48, 54+.29*i+.37*(i % 3)
        site.box(x, y, 0, 1.24, 1.8, h, stone if i % 2 else rough, SHADE)
        site.box(x+.7, y, 0, .32, .54, h*.73, (0x928b7c, 0x9c784f))
        site.box(x, y+.2, h, 1.08, 1.18, .47, stone, SHADE)
    # The translucent stacked cylinder is separate from the silo illumination.
    a = np.arange(16)*(2*math.pi/16)
    ring = np.c_[-16+np.cos(a)*1.22, 61+np.sin(a)*1.22]
    for i, (p, q) in enumerate(zip(ring, np.roll(ring, -1, axis=0))):
        site.wall(p, q, 0, .54, stone)
        site.wall(p, q, .54, 6.1, glass if i % 4 else (0x819a9b, 0x80b5ab))
        site.wall(p, q, 6.1, 6.45, RIM)
    site.lid(ring, 6.45, glass, step=.25)
    # Recessed bench lighting faces the grassy eastern part of the memorial.
    site.box(3, 65.7, 0, 22, .85, .62, stone, SHADE)
    for u in (-5, 0, 5, 10):
        site.wall((u-.3, 65.1), (u+.3, 65.1), .14, .41, LAMP)
    for x, y, h in [(-5, 59, 1.67), (-1, 56.5, 1.34), (4, 60, 1.84), (10, 57, 2)]:
        for hand in (-1, 1):
            site.box(x, y+hand*.18, 0, .26, .21, h*.51, bronze)
            if x == 10:
                # The taller figure faces the city with outstretched arms.
                for j in range(3):
                    site.box(x, y+hand*(.39+.25*j), h*.76+.22*j, .21, .3, .3, bronze)
            else:
                site.box(x+.1, y+hand*.34, h*.47, .23, .19, h*.32, bronze)
        site.box(x, y, h*.49, .39, .58, h*.36, bronze)
        site.box(x+.07, y, h*.85, .35, .33, h*.18, bronze)
    # Fifth figure low on the lawn.
    site.box(5, 55.5, 0, 1.5, .53, .4, bronze)
    site.box(5.73, 55.6, .16, .37, .32, .32, bronze)


def add(mesh, placement):
    site = _Quay(mesh, placement)
    _bins(site)
    with facade(mesh, 'public'):
        _elevators(site)
        _corleck(site)
        _school(site)
        _memorial(site)
        site.flush()

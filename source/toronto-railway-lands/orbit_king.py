"""King Street venues, Festival Tower and a dated view of Forma East.

Dimensions in metres along the local street grid. Vertical digital signs
are drawn in clock/marquees.js. The projecting rails, canopies and lamps
under those signs live here with their buildings. See KING.md.
"""
import math

import numpy as np

from orbit_front_east import _cap
from orbit_materials import facade
from orbit_north import (Detail, _patch, windows, FRAME, SILVER, FASCIA, IRON, ROOF,
                         GLASS, STONE, PALE, LAMP, COOL, RED, BRONZE, HEDGE, GARDEN)
from orbit_roofs import local


TIFF = 'Bell Lightbox / Festival Tower'
WALES = 'Princess of Wales Theatre'
ALEX = 'Royal Alexandra Theatre'
FORMA = 'Survey block 460980'
PARCELS = {
    TIFF: (-183, -542, -87, -493, (26, 158)),
    WALES: (-72, -557, 49, -495, (12, 20, 22, 36)),
    ALEX: (97.55, -551, 126, -499, (28,)),
    FORMA: (62, -558, 98.5, -496, (30,)),
}


def reserve(name, heights, x, y):
    """Remove the four old plates without changing the source roof grid."""
    if name not in PARCELS:
        return heights
    u, v = local(x, y, 0, 0)
    left, back, right, front, tiers = PARCELS[name]
    mask = ((u > left) & (u < right) & (v > back) & (v < front)
            & np.isin(heights, tiers))
    return np.where(mask, 0, heights)


def prepare(name, d, n, x, y, yaw, unit):
    """Keep the existing Roy Thomson Hall anchor and replace its voxel skirt."""
    if name == 'concert':
        return np.zeros_like(d[:1]), np.zeros_like(n[:1])
    return d, n


INK = (0x2a3544, 0x0d1521)
CHARCOAL = (0x4c5358, 0x192132)
TEAL = (0x6793a0, 0x1c4150)
ICE = (0xa6c6ca, 0x3a576e)
PEARL = (0xd7dcda, 0x374559)
RUBY = (0xb53232, 0xa42735)
BRICK = (0x9d5449, 0x392431)
REDSTONE = (0x793f3a, 0x291c26)
CREAM = (0xead9b9, 0x62504b)
SAND = (0xc2a683, 0x453741)
BRASS = (0xb18a49, 0x8a6035)
BULB = (0xf2d98c, 0xffdd9f)
SLATE = (0x586575, 0x202f47)
COPPER = (0x77988f, 0x244553)


def _text(word, ink, paper):
    # Original pixel capitals, upright in the front-facing wall atlas.
    letters = {'A': '25755', 'E': '74647', 'H': '55755', 'L': '44447',
               'M': '57755', 'N': '57775', 'O': '25552', 'R': '65655',
               'S': '34216', 'T': '72222', 'X': '55255', 'Y': '55222',
               'D': '65556', ' ': '00000', '3': '71217', '5': '74616',
               '0': '75557', '2': '71247', '6': '34757'}
    pixels = _patch(paper, 7, 4*len(word)+1)
    for i, ch in enumerate(word):
        mask = np.array(list(letters[ch]), int)[:, None] >> [2, 1, 0] & 1
        pixels[1:6, i*4+1:i*4+4][mask > 0] = ink
    return pixels[::-1, ::-1]


def _doors(d, centre, y, width, bays, top, metal=IRON):
    """Glazed pairs with a transom, central pulls and illuminated jambs."""
    jamb = _patch(metal, 13, 12*bays)
    j, i = np.indices(jamb.shape[:2])
    pane = (j > 0) & (j < 12) & (j != 9) & (i % 12 > 0) & (i % 12 != 6)
    jamb[pane] = (0x49616e, 0xc38658)
    jamb[pane & (j > 9)] = (0x789199, 0xfce6aa)
    jamb[pane & (j < 3)] = (0x354454, 0x7e533f)
    jamb[(j > 3) & (j < 7) & np.isin(i % 12, (4, 8))] = BRASS
    d.wall((centre+width*.5, y), (centre-width*.5, y), .17, top, jamb)
    for x in np.linspace(centre-width*.5, centre+width*.5, bays+1):
        d.beam((x, y, 0), (x, y, top), .29, metal)


def _canopy(d, centre, wall, front, width, low, high, trim, soffit, bulbs):
    """Leave the outer fascia blank for the live sign on the player."""
    a, b = centre-width*.5, centre+width*.5
    d.block(a, wall, b, front, low, high, trim, IRON, soffit)
    for z in (low+.05, high-.05):
        d.beam((a, front, z), (b, front, z), .22, trim)
    for u in np.linspace(a+.53, b-.53, bulbs):
        d.beam((u, wall, low-.18), (u, front-.23, low-.18), .24, soffit)
        d.block(u-.15, front-.67, u+.15, front-.36, low-.35, low-.16, BULB, BULB, BULB)
    for x in (a+.4, b-.4):
        d.beam((x, front-.32, high), (x, wall, high+1.16), .19, trim)


def _service(d, x, y, z, count=2):
    d.block(x, y, x+count*3+2, y+5.3, z, z+.68, FASCIA, FRAME)
    d.plant(x+1, y+.83, z+.68, count)


def _poster(d, centre, y, low, width, height, seed):
    """Abstract show card with a gloss border and illuminated foot."""
    back, bright, accent = [((0x183852, 0x172955), (0xe88c43, 0xff9562), COOL),
                            ((0x5d2035, 0x5b1138), (0xcf5c61, 0xe55568), BULB),
                            ((0x245664, 0x135059), (0xe1b148, 0xe6a548), PALE)][seed % 3]
    pixels = _patch(back, 29, 17)
    b, a = np.indices(pixels.shape[:2])
    pixels[(a-8)**2+(b-15)**2 < 45] = bright
    pixels[(b > 6) & (b < 22) & (((a+seed*3+b) % 7) < 2)] = back
    pixels[23:25, 2:15] = pixels[4, 2:15] = accent
    pixels[2, 4:13] = bright
    pixels[[0, -1]] = pixels[:, [0, -1]] = IRON
    d.wall((centre+width*.5, y), (centre-width*.5, y), low, low+height, pixels)


def lightbox(d):
    """Five-storey TIFF home, suspended red booth and public roof terrace."""
    d.block(-179.5, -540.3, -90.4, -500.75, 0, 14.48, 'atrium', IRON, floors=3)
    d.block(-179.5, -508.6, -126, -497.16, 0, 14.48, 'lobby', FRAME, floors=3)
    d.block(-96.7, -511.2, -90.4, -497.36, 0, 14.48, 'lobby', IRON, floors=3)
    # Deep columns frame the recessed three-storey atrium on King.
    for u in (-178.3, -160.7, -154.15, -126.1, -97.35, -91.07):
        y = -499.57 if -127 < u < -97 else -496.85
        d.block(u-.68, y-1.95, u+.68, y, 0, 14.49, FRAME, SILVER)
    for u in range(-175, -127, 5):
        d.beam((u, -497, .27), (u, -497, 14.42), .27, SILVER)
    d.wall((-126, -496.84), (-179.46, -496.84), 4.1, 4.65, CHARCOAL)
    d.wall((-126, -496.78), (-179.46, -496.78), 9.2, 9.51, SILVER)
    d.wall((-173.7, -496.64), (-177.7, -496.64), 4.71, 6.5, _text('350', COOL, IRON))
    # A folded red zinc box within the atrium, seen through vertical ribs.
    d.block(-121.53, -500.82, -99.5, -500.1, 8.03, 12.15, RUBY, RED)
    d.wall((-99.9, -499.9), (-121.16, -499.9), 8.46, 11.72, windows('lobby', 21, 1, 11))
    d.block(-116.03, -500.06, -104.97, -499.79, 8.29, 12, INK, IRON)
    for u in (-124.5, -122.3, -99.1, -97.54):
        d.beam((u, -499.55, 6.85), (u, -499.55, 14.3), .31, SILVER)
    for i, u in enumerate((-123.76, -98.25, -156.37)):
        y = -496.68 if i == 2 else -499.48
        _poster(d, u, y, 1, 2.63, 4.1, i)
    _doors(d, -110.5, -500.49, 17.6, 6, 4.73)
    _canopy(d, -110.5, -500.93, -498.06, 24.3, 5.08, 6.96, CHARCOAL, SILVER, 13)
    # Suspended film boxes and the continuous bands of office glazing.
    d.block(-179.61, -540.87, -90.03, -497.13, 14.5, 25.96,
            'shield', FRAME, FASCIA, floors=2)
    for z, panel in [(14.6, IRON), (19.76, SILVER), (25.85, PALE)]:
        d.beam((-179.5, -497.07, z), (-90.16, -497.07, z), .68, panel, .83)
        d.beam((-90.16, -497.07, z), (-90.16, -540.62, z), .56, panel)
    fins = _patch(FASCIA, 13, 110)
    fins[:, ::3] = FRAME
    fins[::5] = CHARCOAL
    d.block(-161.17, -506.7, -135.8, -496.79, 15.38, 24.84, fins, FRAME, IRON)
    d.block(-178.74, -521.32, -170.35, -496.92, 15.11, 24.92, fins, FRAME)
    for i in range(7):
        u = -130.08+i*5.62
        d.beam((u, -496.79, 15), (u, -496.79, 25.8), .32, PEARL)
    # Terrace steps climb from the flat cinema roof to Festival Tower.
    d.block(-178, -535.6, -137.8, -513.1, 25.96, 29.45, IRON, ROOF)
    d.block(-175.65, -531.3, -139.3, -515.23, 29.45, 30.12, FASCIA, FRAME)
    for x in (-173.6, -162.82, -151.84):
        _service(d, x, -529.2, 30.12, 2)
        d.block(x, -521.8, x+7.63, -518.73, 30.12, 30.79, SILVER, GLASS)
    d.block(-160.38, -509.12, -154.27, -497.92, 25.96, 34.6, fins, FRAME)
    d.block(-151.9, -509.74, -126, -498.3, 25.96, 26.65, STONE, PALE)
    for i in range(23):
        x = -149.37+i*.75
        d.block(x, -508.95, x+.76, -500.37, 26.65, 26.96+i*.34, PEARL, STONE)
    for v in (-508.91, -500.48):
        d.beam((-149.31, v, 27.82), (-132, v, 35.39), .24, SILVER)
        for i in range(0, 23, 3):
            x = -149.01+i*.75
            z = 26.93+i*.34
            d.beam((x, v, z), (x, v, z+1.13), .19, SILVER)
    d.block(-132.15, -509.32, -126.48, -499.95, 26.65, 34.66, FRAME, STONE)
    d.block(-124.4, -507, -109.25, -499.47, 25.96, 26.54, STONE, GARDEN)
    d.block(-124.4, -499.7, -109.25, -498.6, 25.96, 27.06, BRONZE, HEDGE)
    for a, b in [(-179, -161.5), (-153, -133), (-125, -90.77)]:
        d.wall((b, -497.74), (a, -497.74), 25.96, 27.47, ICE)
        d.beam((a, -497.74, 27.54), (b, -497.74, 27.54), .21, SILVER)


def festival_tower(d):
    """80 John. A stepped 42-storey slab with projecting fritted glass."""
    # The eastern end extends farther towards King than the two west bays.
    ring = [(-127.55, -536.62), (-105.58, -536.62), (-105.58, -539.73),
            (-93.68, -539.73), (-93.68, -507.87), (-105.4, -507.87),
            (-105.4, -510.12), (-131.37, -510.12), (-131.37, -517.48),
            (-127.55, -517.48)]
    bottom, top = 25.96, 150.28
    for k, p in enumerate(ring):
        q = ring[(k+1) % len(ring)]
        d.wall(p, q, bottom, top, windows('loft', math.dist(p, q), 42, k))
        d.beam((*p, bottom), (*p, top+.46), .59, IRON)
        d.beam((*p, top+.38), (*q, top+.38), .73, FRAME)
    _cap(d, ring, top, ROOF)
    # A few long blades run behind the balcony guards. Projecting slabs
    # leave deep slots for moving solar shade across the south and east.
    for u, v in [(-119, -509.9), (-116.45, -509.9), (-106, -509.9),
                 (-103, -507.63), (-96.52, -507.63)]:
        d.beam((u, v, 26), (u, v, top+.36), .42, SILVER)
    guard = _patch(ICE, 5, 44)
    guard[1:4] = (0x83a8b8, 0x254156)
    guard[1:4, 3::7] = FRAME
    guard[-1] = PEARL
    for i in range(42):
        z = bottom+i*(top-bottom)/42
        for a, b, v in [(-130.94, -118.86, -510.04), (-116.19, -105.73, -510.04),
                        (-104.98, -94.08, -507.92)]:
            # One profile per slab. A separate upright rail makes the
            # glass read from above without a full second set of boxes.
            d.block(a, v-.25, b, v+1.46, z, z+.27, PEARL, SILVER, FASCIA)
            d.wall((b, v+1.38), (a, v+1.38), z+.27, z+1.4, guard)
        d.block(-93.83, -536.03, -92.1, -513.05, z, z+.29, SILVER, FRAME, FASCIA)
        d.wall((-92.21, -536.03), (-92.21, -513.05), z+.29, z+1.41, guard)
        for y in (-533, -523.42):
            d.block(-129.04, y, -127.36, y+5.9, z, z+.26, FRAME, SILVER, IRON)
            d.wall((-128.92, y+5.9), (-128.92, y), z+.26, z+1.39, TEAL)
    # Two stepped metal screens and a thin east projection at roof level.
    screen = _patch(IRON, 13, 36)
    screen[:, ::4] = FASCIA
    screen[[0, 6, -1]] = FRAME
    d.block(-126.53, -536.34, -105.78, -517.61, top, 156.06, screen, ROOF)
    d.block(-105.46, -539.41, -93.88, -517.24, top, 157.91, TEAL, FRAME)
    d.block(-130.89, -517.44, -95.29, -510.58, top, 155.45, screen, FRAME)
    for u in (-123, -114):
        _service(d, u, -516.63, 155.45, 1)
    d.block(-124.81, -532.85, -108.04, -530.08, 156.06, 156.76, IRON, FRAME)
    for v in (-537.18, -529.65, -521.83):
        d.block(-104.71, v, -94.91, v+3.57, 157.91, 158.32, FASCIA, GLASS)
    d.block(-94.82, -538.93, -94.2, -538.31, 157.91, 158.6, RED, RED)


def _masonry(brick, trim, bays, floors, seed=0, arches=False):
    """Glazed heritage bays, masonry courses and a heavy top cornice."""
    j, i = np.indices((floors*16, bays*14))
    x, y = (i % 14)-6.5, j % 16
    a = _patch(brick, *i.shape)
    a[(j % 4 == 0) & (i % 7 == j % 3)] = trim
    a[(y == 1) | (y == 15)] = trim
    pane = (abs(x) < 4.7) & (y > 2) & (y <= 12)
    if arches:
        arch = np.hypot(x, np.maximum(0, y-8))
        a[(arch < 5.75) & (y > 2)] = trim
        pane &= arch < 4.87
    tone = (i//14*41+j//16*53+seed*37) % 101
    a[pane] = (0x476177, 0x172335)
    a[pane & (tone % 7 < 3)] = (0x607d86, 0x1f3645)
    a[pane & (tone < 34), 1] = 0xe6b878
    a[pane & ((abs(x) < 1) | (y == 9))] = INK
    a[(abs(x) < 5.7) & (y == 2)] = trim
    if arches:
        a[(abs(x) < 1.25) & (y == 14)] = CREAM
    return a


def _warehouse(d, a, b, v, top, material, bays, floors, *, anderson=False):
    """City 460973 includes the low neighbours on both sides of the theatre."""
    d.block(a, -554, b, v, 0, top, _masonry(material, STONE, bays, floors), ROOF)
    d.wall((b, v+.23), (a, v+.23), 3.9, top,
           _masonry(material, CREAM, bays, floors-1, 5, anderson))
    d.wall((b, v+.26), (a, v+.26), .15, 3.66, windows('lobby', b-a, 1, 2))
    for u in np.linspace(a+.44, b-.44, bays+1):
        d.block(u-.35, v-.21, u+.35, v+.65, 0, top+.36, material, CREAM)
    for z, w in ((3.83, .77), (top-1.2, .72), (top, 1.1)):
        d.beam((a, v+.25, z), (b, v+.25, z), w, CREAM, .44)
    if anderson:
        bay = (b-a)/bays
        for x in (a+bay*.5, b-bay*.5):
            d.block(x-bay*.48, v-2.1, x+bay*.48, v+.59, top-.63, top+1.16, STONE, CREAM)
            for sign in (-1, 1):
                d.beam((x+bay*.51*sign, v+.39, top+.77), (x, v+.39, top+1.76),
                       .69, CREAM, .44)
    d.block(a+1.3, -550.84, a+3.17, -549.14, top, top+3.1, material, BRICK)
    _service(d, a+4.2, -537.4, top)
    for y in (-547, -523, -513):
        d.block(a+3, y, b-3, y+3.7, top, top+.66, FASCIA, GLASS)
        for x in np.linspace(a+3.5, b-3.5, 5):
            d.beam((x, y, top+.72), (x, y+3.7, top+.72), .25, SILVER)


def theatre_row(d):
    # Keep each retained warehouse independent of the fly tower.
    _warehouse(d, -69.8, -49.78, -500.32, 15.65, (0xc3a283, 0x493844), 5, 4)
    _warehouse(d, -3.75, 19.5, -501.47, 18.6, (0xd4c1a0, 0x544237), 5, 5, anderson=True)
    _warehouse(d, 19.55, 45.28, -501.91, 15.7, BRICK, 6, 4)


def princess_of_wales(d):
    """300 King. Stair towers, projecting double-sided blade and loggia."""
    # Back-of-house brick is deliberately mostly opaque. The full height
    # belongs to the stage house and tapers down towards the theatre lobby.
    courses = _patch(BRICK, 42, 71)
    courses[2::5] = (0x895048, 0x352532)
    courses[:, ::14] = REDSTONE
    d.block(-49.42, -553.92, -4, -512.29, 0, 13.76, BRICK, ROOF)
    d.block(-43.32, -537.68, -11.11, -506.49, 13.76, 24.03, courses, FASCIA)
    d.block(-42, -552.74, -12.66, -535.63, 13.76, 35.84, courses, ROOF)
    for y in (-552.77, -535.6):
        d.beam((-42.33, y, 35.85), (-12.43, y, 35.85), .74, REDSTONE)
    # A small original colour composition distinguishes the mural wall.
    j, i = np.indices((43, 78))
    mural = _patch((0x854947, 0x43243b), 43, 78)
    for x, y, colour in [(14, 7, (0x53798c, 0x1e3f5f)), (33, 21, (0xc77842, 0x8e4735)),
                         (57, 31, (0x5f8b72, 0x235248)), (61, 4, (0x6a506c, 0x402553))]:
        wave = np.hypot(i-x, j-y)
        mural[(wave > 9) & (wave < 15)] = colour
    d.wall((-40.54, -553.06), (-13.75, -553.06), 15.38, 33.65, mural)
    for x in (-38.65, -23.6):
        _service(d, x, -530.36, 24.03, 2)
        d.block(x, -549.8, x+6.3, -544.77, 35.84, 36.63, FASCIA, IRON)
    for x in (-39.33, -33, -26.65, -20.3):
        d.block(x, -520.3, x+5.31, -514.72, 24.03, 25.12, FASCIA, FRAME)
    # Stair shafts flank the horizontal glass of the lobby.
    d.block(-49.47, -513, -3.95, -502.43, 0, 14.67, 'atrium', FRAME, floors=3)
    for left, right, top in [(-49.47, -42.48, 20.49), (-11.29, -3.95, 21.8)]:
        mid = (left+right)*.5
        d.block(left, -512.86, right, -500.42, 0, top, (0x998e80, 0x372d31), ROOF)
        d.block(mid-2.41, -501.22, mid+2.41, -499.89, 0, top-.65,
                'lobby', STONE, floors=5)
        d.block(mid-2.56, -509.45, mid+2.56, -503.82, top, top+.51, FRAME, GLASS)
        for z in (4.4, 8, 11.6, 15.2):
            d.beam((mid-2.59, -499.74, z), (mid+2.59, -499.74, z), .53, STONE, .44)
        for x in (left+.4, right-.4):
            d.beam((x, -500.21, 0), (x, -500.21, top), .88, STONE)
        _poster(d, mid, -499.19, 6.07, 3.42, 8.68, round(top))
    _doors(d, -27.1, -502.14, 22.3, 7, 3.84, BRONZE)
    # Dark feathered glass and the open upper loggia underneath a flat slab.
    for x in np.linspace(-41.92, -11.9, 13):
        d.beam((x, -502.17, 5.86), (x, -502.17, 14.82), .26, IRON)
    d.block(-42.47, -507.75, -11.29, -504.37, 14.67, 18.24, 'lobby', FASCIA)
    d.block(-42.53, -503.21, -11.25, -500.94, 14.23, 14.73, STONE, FRAME, BRONZE)
    d.block(-42.57, -507.25, -11.24, -500.98, 18.12, 18.68, STONE, FRAME, BRONZE)
    for x in np.linspace(-41.71, -12, 8):
        d.beam((x, -501.41, 14.64), (x, -501.41, 18.16), .49, STONE)
    d.beam((-42.35, -502.07, 15.76), (-11.32, -502.07, 15.76), .24, BRONZE)
    d.beam((-42.48, -502.13, 9.68), (-11.29, -502.13, 9.68), .55, FASCIA)
    _canopy(d, -27.1, -502.7, -498.98, 26.33, 4.03, 5.74, BRONZE, IRON, 17)
    # Two blade panels use opposite normals in the dynamic sign pass.
    d.block(-27.38, -502.57, -26.82, -498.95, 6.15, 13.41, INK, BRASS, BRASS)
    for z in (6.27, 13.25):
        d.beam((-27.1, -502.57, z), (-27.1, -498.95, z), .66, BRASS, .25)
    for i in range(8):
        z = 6.56+i*.91
        d.block(-27.27, -498.98, -26.93, -498.75, z, z+.26, BULB, BULB)
    for u in (-40.81, -13.64):
        _poster(d, u, -501.78, .66, 1.87, 2.81, int(-u))


def royal_alexandra(d):
    """260 King. Three-part Beaux-Arts front, auditorium and fly tower."""
    # Tall rear stage and the lower auditorium are brick. The stone
    # entrance block projects from this wider volume towards King Street.
    fly = _patch(BRICK, 48, 67)
    fly[2::4, ::7] = REDSTONE
    fly[:, ::14] = (0x854537, 0x342330)
    d.block(99.54, -549.04, 123.2, -536.4, 0, 27.15, fly, FASCIA)
    d.block(99.81, -536.5, 123.78, -515.1, 0, 17.55,
            _masonry(BRICK, REDSTONE, 6, 3, 5, True), ROOF)
    d.wall((123.77, -514.83), (99.82, -514.83), 4, 17.55, fly)
    for z in (16.73, 17.64):
        d.beam((99.54, -515.04, z), (124, -515.04, z), .86, CREAM, .48)
    for sign in (-1, 1):
        x = 111.94+sign*11.27
        d.beam((x, -548.8, 26.9), (x, -536.46, 26.9), .9, REDSTONE)
        d.beam((x, -536.4, 17.53), (x, -515.1, 17.53), .83, CREAM, .48)
    for i in range(3):
        inset = 2.24+i*1.41
        d.block(99.7+inset, -517.06, 123.97-inset, -514.85,
                17.76+i*.53, 18.36+i*.53, BRICK, CREAM)
    for x in (102.2, 114.66):
        _service(d, x, -530.2, 17.55)
        d.block(x, -546.13, x+6.4, -541.2, 27.15, 27.93, REDSTONE, FRAME)
    # Low masonry wings flank the recessed triple doors. Each rises to
    # a pair of sash windows under the second-floor balustrade.
    d.block(105.72, -515.43, 118.18, -502.67, 0, 10.48, STONE, ROOF)
    for x in (103.33, 120.57):
        d.block(x-2.33, -515.58, x+2.33, -503.76, 0, 8.99,
                _masonry(SAND, CREAM, 2, 2), FRAME)
        _poster(d, x, -503.5, 1.02, 2.52, 3.13, int(x))
        for side in (-1, 1):
            u = x+side*2.06
            d.block(u-.24, -504.46, u+.24, -503.58, 0, 9.44, SAND, CREAM)
            for z in np.arange(.75, 8.92, 1.03):
                d.block(u-.34, -503.85, u+.34, -503.39, z, z+.31, CREAM, CREAM)
        d.block(x-2.42, -515.2, x+2.42, -503.27, 8.98, 9.54, CREAM, SAND)
    d.wall((118.08, -502.38), (105.81, -502.38), .2, 4.05, INK)
    _doors(d, 111.95, -502.08, 8.47, 3, 3.81, BRONZE)
    _canopy(d, 111.95, -502.88, -500.14, 11.91, 4.02, 6.04, BRASS, REDSTONE, 14)
    # Three French doors sit beneath a deep cornice, a raised tablet
    # and the copper-edged mansard with a row of arched dormers.
    d.wall((117.74, -502.51), (106.15, -502.51), 5.7, 9.83,
           _masonry(SAND, CREAM, 3, 1, 2, True))
    for x in np.linspace(106.36, 117.54, 4):
        d.block(x-.32, -502.78, x+.32, -502.04, 5.86, 9.84, STONE, CREAM)
        d.block(x-.48, -502.93, x+.48, -501.93, 9.36, 9.84, CREAM, SAND)
    for z, w, h, tone in [(9.95, 1.12, .44, CREAM), (10.37, .77, .48, SAND),
                           (11.57, .72, .28, CREAM)]:
        d.beam((105.56, -502.38, z), (118.34, -502.38, z), w, tone, h)
    for x in np.linspace(105.92, 117.98, 19):
        d.beam((x, -502.47, 10.43), (x, -502.47, 11.49), .27, CREAM)
    d.block(107.94, -502.87, 115.96, -501.96, 10.51, 11.98, SAND, CREAM)
    d.wall((115.83, -501.76), (108.07, -501.76), 10.66, 11.84,
           _text('ROYAL ALEXANDRA', INK, CREAM))
    for sign in (-1, 1):
        d.beam((111.95+sign*4.26, -502.34, 11.7), (111.95, -502.34, 12.55),
               .64, CREAM, .35)
    # Continuous sloped roof planes, inset at eaves on the exposed sides.
    d.block(106.65, -515.17, 117.25, -504.68, 10.48, 14.64, SLATE, FASCIA)
    d.wall((118.24, -502.9), (105.66, -502.9), 10.53, 14.64, SLATE, (0, -1.81))
    for sign in (-1, 1):
        x = 111.95+sign*6.25
        a, b = (-515.22, -503.02) if sign == 1 else (-503.02, -515.22)
        d.wall((x, a), (x, b), 10.53, 14.64, SLATE, (-.97*sign, 0))
    for u in (107.95, 111.95, 115.95):
        d.block(u-1.07, -505, u+1.07, -503.29, 12.11, 14.07, BRONZE, COPPER)
        d.wall((u+.75, -503.08), (u-.75, -503.08), 12.18, 13.99,
               _masonry(BRONZE, CREAM, 1, 1, 0, True))
        theta = np.linspace(0, np.pi, 8)
        for p, q in zip(theta, theta[1:]):
            d.beam((u+1.1*np.cos(p), -503.19, 13.87+.69*np.sin(p)),
                   (u+1.1*np.cos(q), -503.19, 13.87+.69*np.sin(q)), .25, CREAM)


def _hall_rim(t, angle):
    """Surveyed lower rim and upper drum, bowed out at the skirt."""
    # City 461069 has rings of 70.8 and 52.2 m. Most of the inward
    # turn is low down before the glass becomes almost vertical.
    r = 26.12+9.28*(1-t)**2.07
    return np.array([181.84+.44*t+r*math.cos(angle),
                     -415.76-.23*t+r*math.sin(angle), 6.93+21.84*t])


def _hall_glass(k, level):
    j, i = np.indices((10, 18))
    a = 2*np.pi*(k+.5)/44
    refl = .54*np.cos(3*a-1.1)+.29*np.sin(a*7)+level*.021
    colours = [(0x446175, 0x132940), (0x618396, 0x1e3a55),
               (0x7399a3, 0x214c61), (0x9eb8bb, 0x36516d)]
    tone = colours[np.digitize(refl, [-.3, .02, .52])]
    panel = _patch(tone, 10, 18)
    # Alternate diagonal cuts align with the raised ribs.
    x = (i+.5)/18
    y = ((j+.5)/10+level % 2)/2
    alternate = (k+level//2) % 2 == 1
    if alternate:
        x = 1-x
    if level < 3 and (k//2) % 4 in (0, 1):
        panel[:, :, 1] = 0xb58354 if level == 0 else 0x715344
        panel[i % 8 == 0, 1] = 0x233549
    if level > 2 and (k+level//2) % 11 == 3:
        panel[x < y, 1] = 0x466b8e
    panel[abs(x-y) < .035] = (0x54677b, 0x203045)
    panel[j == 0] = (0x657f91, 0x27394c)
    return panel


def roy_thomson(d):
    """60 Simcoe Street. Continuous glass skirt and an exposed diamond net."""
    # Original anchor retained. Centre the promenade and canopy on the
    # three measured City rings instead of the centroid of the square.
    d.block(145.72, -452.23, 220.45, -379.1, 0, 6.77, 'lobby', FRAME)
    d.block(145.18, -452.51, 220.82, -378.89, 5.77, 6.94, FASCIA, SILVER, IRON)
    for j in range(4):
        a, b = [(145.59, -452.32), (220.59, -452.32), (220.59, -379), (145.59, -379),
                (145.59, -452.32)][j:j+2]
        for point in np.linspace(a, b, 15)[:-1]:
            d.beam((*point, .24), (*point, 5.92), .89, SILVER)
        d.wall(a, b, 6.94, 8.14, ICE)
        d.beam((*a, 8.22), (*b, 8.22), .22, IRON)
    # Main entrance faces Simcoe under a broad concrete canopy.
    d.block(219.77, -428.5, 221.75, -401.43, 0, 4.82, 'atrium', FRAME)
    d.block(220.1, -429.23, 223.78, -400.82, 4.41, 5.74, FRAME, SILVER, PEARL)
    for v in np.linspace(-427.5, -402.51, 7):
        d.beam((223.14, v, .1), (223.14, v, 4.49), .51, SILVER)
        d.beam((222.28, v, 4.33), (223.64, v, 4.33), .21, BULB)
    d.wall((224.04, -427.1), (224.04, -402.9), 4.45, 5.71,
           _text('ROY THOMSON HALL', COOL, INK))
    for u in (149, 204.3):
        d.block(u, -450.3, u+11.78, -447.6, 6.94, 7.41, BRONZE, HEDGE)
        d.block(u, -383.9, u+11.78, -381.38, 6.94, 7.41, BRONZE, HEDGE)
    # Centre each chord on the next one. Its upper edge laps the two
    # neighbouring chords by a few centimetres as the glass tapers in.
    sectors = 44
    turn = math.tau/sectors
    for level in range(12):
        a, b = level/12, (level+1)/12
        for k in range(sectors):
            th = k*turn
            p, q = _hall_rim(a, th), _hall_rim(a, th+turn)
            r, s = _hall_rim(b, th), _hall_rim(b, th+turn)
            # Extrusion past adjoining edges survives 1/8 m snapping.
            over = (q-p)/np.linalg.norm(q-p)*.13
            top = (r+s+p-q)*.5
            d.quad(p-over, q+over, top-over, _hall_glass(k, level))
    for k in range(sectors):
        a = k*turn
        for i in range(6):
            # Each junction forks both ways, tracing the glass diamonds
            # through two rings of panes to the next junction.
            if (i+k) % 2:
                continue
            for sign in (-1, 1):
                mid = _hall_rim((i+.5)/6, a+turn*sign*.5)
                d.beam(_hall_rim(i/6, a), mid, .26, SILVER)
                d.beam(mid, _hall_rim((i+1)/6, a+turn*sign), .26, SILVER)
        for t in (0, 1/6, 1):
            d.beam(_hall_rim(t, a), _hall_rim(t, a+turn), .42, FRAME)
    # Silver annular parapets follow the roof circles as seen from the CN
    # observation deck. Keep the middle flat, with just a few service vents.
    for r, floor, top, tone in [(26.06, 28.7, 29.57, FRAME),
                                (24.98, 29.57, 30.05, SILVER),
                                (21.76, 30.05, 30.44, ROOF)]:
        ring = [(182.28+r*math.cos(k*turn), -415.99+r*math.sin(k*turn))
                for k in range(sectors)]
        _cap(d, ring, top, tone)
        for k, p in enumerate(ring):
            q = ring[(k+1) % sectors]
            d.wall(p, q, floor, top, SILVER)
            if r > 26:
                d.beam((*p, top), (*q, top), .42, PEARL)
    for u in (169.88, 188.32):
        d.block(u, -421.43, u+6.42, -420.09, 30.44, 30.85, FASCIA, FRAME)
        d.block(u, -412.2, u+6.42, -410.88, 30.44, 30.85, FASCIA, FRAME)


# Forma East is a dated construction view. The July 2026 survey shows
# rail-climbing screens at the first shift between floors 38 and 39.
FORMA_CLAD = 20
FORMA_FLOOR = 38
CONCRETE = (0xb8b6a9, 0x343644)
HOIST = (0xd4973c, 0x674332)
SAFETY = (0xce612e, 0x873e2b)


def _floor(n):
    return 4.7*n if n <= 4 else 18.8+(n-4)*3.29


def _folded_steel(d, v, side):
    # Canted horizontal stainless panels hide a portion of the recessed
    # glass on each level. Alternate eight profiles along the 30 m edge.
    metal = [PEARL, SILVER, FRAME, (0xafb6b9, 0x384455),
             (0xd7d9d7, 0x3a4552), (0x909ca6, 0x293444)]
    for j in range(4, FORMA_CLAD):
        for i in range(10):
            pattern = (i+j//2) % 8
            def depth(k):
                return .32+.69*(math.sin(.93*k+.49*j)+1)*.5
            a = np.array([65.15+3.01*i, v+side*depth(i)])
            b = np.array([65.15+3.01*(i+1), v+side*depth(i+1)])
            if side > 0:
                a, b = b, a
            z = _floor(j)+.1
            width = 1.22+.27*math.sin(pattern*.83)
            shift = (0, side*(.47+.14*math.cos(pattern)))
            d.wall(a, b, z, z+width, metal[(pattern+j//4) % 6], shift)
            d.wall(np.add(a, shift), np.add(b, shift), z+width, z+width+.52,
                   metal[(pattern+3) % 6], (0, -.54*side))


def _crane(d, height):
    """Stationary tower crane over the active slab, entirely above the site."""
    x, y = 85.3, -529
    deck = height+23.5
    ring = [(x-1.13, y-1.13), (x+1.13, y-1.13), (x+1.13, y+1.13), (x-1.13, y+1.13)]
    for k, a in enumerate(ring):
        b = ring[(k+1) % 4]
        d.beam((*a, height-.35), (*a, deck), .35, HOIST)
        for n in range(7):
            z = height+n*3.35
            p, q = (a, b) if n % 2 else (b, a)
            d.beam((*p, z), (*q, z+3.35), .22, HOIST)
    d.block(x-2.4, y-2.35, x+2.47, y+2.35, deck-.24, deck+.66, INK, HOIST, SAFETY)
    d.block(x-2.67, y+.4, x-.48, y+2.27, deck+.66, deck+3.35, GLASS, PEARL)
    # A counterweight at the short end and two high stays define the jib.
    for dy in (-.8, .8):
        d.beam((x-36, y+dy, deck+1.06), (x+12, y+dy, deck+1.06), .33, HOIST)
    d.beam((x-36, y, deck+2.86), (x+12, y, deck+2.86), .31, HOIST)
    for k in range(16):
        u = x-36+k*3
        for dy in (-.8, .8):
            d.beam((u, y+dy, deck+1.06), (u+1.5, y, deck+2.86), .23, HOIST)
            d.beam((u+1.5, y, deck+2.86), (u+3, y+dy, deck+1.06), .23, HOIST)
    d.block(x+7.61, y-1.3, x+11.81, y+1.3, deck-1.61, deck+1.1, FRAME, CONCRETE, IRON)
    for u in (-1.4, 1.4):
        d.beam((x+u, y, deck+1.2), (x, y, deck+8.04), .31, HOIST)
    for u in (-27, -14, 10):
        d.beam((x, y, deck+8.04), (x+u, y, deck+2.9), .17, IRON)
    d.block(x-.34, y-.34, x+.34, y+.34, deck+7.93, deck+8.56, RED, RED)
    d.block(x-36.25, y-.48, x-35.71, y+.47, deck+.93, deck+1.65, RED, RED)


def forma(d):
    """July 2026 construction stage of Forma East, replacing City 460980."""
    # No apartment lights above the dark podium. Only occasional work
    # lamps, the hoist and the tower crane remain bright after dark.
    night_glass = windows('loft', 32, 4, 21)
    night_glass[:, :, 1] = 0x192333
    d.block(64.38, -555.36, 96.47, -500.85, 0, _floor(4), night_glass, CONCRETE)
    d.block(63.62, -541.2, 65.17, -503.07, 0, 4.27, CHARCOAL, FASCIA)
    d.block(64.43, -501.35, 96.41, -500.1, 0, 3.1, INK, FRAME)
    for u in range(66, 97, 5):
        d.beam((u, -500.02, 0), (u, -500.02, 3.57), .26, SILVER)
    # The metallic north and south faces differ from the smooth east and
    # west glass walls. The western projection is several floors ahead.
    for width, height, x0, v0, x1, v1 in [
            (30, FORMA_CLAD, 65.15, -551.64, 95.25, -504),
            (13, FORMA_CLAD+3, 62.95, -540.58, 65.41, -527.24)]:
        skin = windows('loft', width, height-4, width)
        skin[:, :, 1] = 0x132031
        skin[1::7, :, 1] = 0x19283d
        d.block(x0, v0, x1, v1, _floor(4), _floor(height), skin, CONCRETE, IRON)
    for v, side in [(-551.64, -1), (-504, 1)]:
        _folded_steel(d, v, side)
    # The unfinished upper half is open between columns. Avoid extending
    # the curtain wall, tenancies or a hypothetical crown above it.
    top = _floor(FORMA_FLOOR)
    core = _patch(CONCRETE, 18, 13)
    core[::3, 4] = core[::3, 9] = INK
    d.block(74.54, -537.1, 86.9, -519, _floor(FORMA_CLAD), top+2.4, core, CONCRETE)
    for u in np.linspace(66.13, 94.42, 5):
        for v in (-550.7, -504.87):
            d.beam((u, v, _floor(FORMA_CLAD)), (u, v, top), .92, CONCRETE)
    for u in (65.92, 94.48):
        for v in np.linspace(-542.63, -512.17, 5):
            d.beam((u, v, _floor(FORMA_CLAD)), (u, v, top), .98, CONCRETE)
    for j in range(FORMA_CLAD+1, FORMA_FLOOR+1):
        z = _floor(j)
        d.block(65.18, -551.54, 95.26, -504.15, z-.43, z, CONCRETE, FRAME, FASCIA)
        if j > FORMA_CLAD+3:
            d.block(63.06, -540.42, 65.19, -527.23, z-.43, z, CONCRETE, FRAME, FASCIA)
        for v in (-551.18, -504.58):
            d.beam((65.47, v, z+.91), (95, v, z+.91), .18, SAFETY)
        if j % 4 == 0:
            d.block(79.8, -519.3, 80.56, -518.72, z+1.61, z+2.21, LAMP, LAMP)
    # Staggered climbing screens describe the start of the first shift.
    screen = _patch((0x497a9e, 0x193145), 12, 35)
    screen[::4] = FRAME
    screen[:, ::5] = SILVER
    screen[10] = SAFETY
    for x0, x1, v, step in [(64.3, 78.85, -503.58, 0), (79, 95.8, -503.58, 2.93),
                             (64.3, 82, -552.19, 1.12), (82.16, 95.8, -552.19, 0)]:
        d.block(x0, v-.36, x1, v+.36, top-8+step, top+2.67+step, screen, HOIST, FASCIA)
        d.block(x0+.21, v-1.46, x1-.21, v+1.46, top-7.8+step, top-7.42+step,
                SAFETY, FRAME, IRON)
    for u in (64.76, 95.61):
        for k in range(4):
            v = -551.45+k*11.78
            d.block(u-.32, v, u+.32, v+11.61, top-9+(k % 2)*3, top+3+(k % 2)*3,
                    screen, HOIST)
    # Temporary external hoist on the western side.
    d.block(62.91, -518.94, 65.22, -516.1, 0, top+1.56, IRON, FRAME)
    for z in (39.4, 104.96):
        d.block(62.42, -519.19, 65.12, -515.64, z, z+2.66, HOIST, SILVER, IRON)
    _crane(d, top)


BUILDERS = {
    lightbox: 'public',
    festival_tower: 'home',
    theatre_row: 'office',
    princess_of_wales: 'public',
    royal_alexandra: 'public',
    roy_thomson: 'public',
    forma: 'home',
}


def add(mesh, placement):
    for builder, use in BUILDERS.items():
        d = Detail(mesh, placement)
        builder(d)
        with facade(mesh, use):
            d.flush()

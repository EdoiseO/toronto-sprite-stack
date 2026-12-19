"""The MetroCentre ensemble, two Wellington neighbours and 123 Front.

Site coordinates are metres in the −16° street grid around the CN Tower.
See WELLINGTON.md for sources, discrepancies and intentional reductions.
"""
import math

import numpy as np

from orbit_front_east import _cap
from orbit_materials import facade
from orbit_north import (Detail, _patch, windows, FASCIA, IRON, SILVER, GLASS, FRAME,
                         ROOF, RED, COOL, LAMP, PALE, STONE, GARDEN, HEDGE, BRONZE)
from orbit_roofs import local


CITI = 'Citigroup Place'
KING = 'Survey block 461068'
WELLINGTON = 'Survey block 461071'
HALL = 'Metro Hall'
INN = 'Survey block 460749'
FLATS = 'Survey block 460748'

# Several neighbouring survey blocks touch. Only replace the relevant
# parts of the named blocks, including their 2 m raster border.
PARCELS = {
    CITI: (347, -177, 423, -140, (84,)),
    KING: (10, -480, 78, -439, (72,)),
    WELLINGTON: (11, -386, 79, -346, (74,)),
    HALL: (-66, -460, 45, -363, (20, 104, 110, 112, 114, 120)),
    INN: (-220, -326, -190, -286, (66,)),
    FLATS: (-246, -324, -216, -298, (42, 46)),
}


def reserve(name, heights, x, y):
    """Leave the original survey grid intact for deterministic sampling."""
    if name not in PARCELS:
        return heights
    u, v = local(x, y, 0, 0)
    left, back, right, front, tiers = PARCELS[name]
    occupied = ((u >= left) & (u <= right) & (v >= back) & (v <= front)
                & np.isin(heights, tiers))
    return np.where(occupied, 0, heights)


PINK = (0xc6a596, 0x453b49)
GRANITE = (0xe0c2b0, 0x514351)
SHADOW = (0x987c73, 0x372f3b)
JADE = (0x518577, 0x214654)
GREEN = (0x7eaf9f, 0x377070)
TEAL = (0x518e90, 0x153b47)
MIDNIGHT = (0x304253, 0x101926)
IVORY = (0xd3c3aa, 0x4b4241)
TERRA = (0xaf6746, 0x4e3035)


def _name(word, ink, ground):
    # Narrow 3 × 5 wayfinding lettering. Wall texture columns run towards
    # the left when viewed from outside and rows run from grade upwards.
    caps = {'A': '25755', 'C': '34443', 'D': '65556', 'E': '74647',
            'H': '55755', 'I': '72227', 'L': '44447', 'M': '57755',
            'N': '57775', 'O': '25552', 'R': '65655', 'S': '34216',
            'T': '72222', ' ': '00000', '2': '71247', '0': '75557',
            '5': '74616', '3': '71217', '6': '34757'}
    strip = _patch(ground, 7, 4*len(word)+1)
    for i, ch in enumerate(word):
        mask = np.array(list(caps[ch]), int)[:, None] >> [2, 1, 0] & 1
        strip[1:6, 1+i*4:4+i*4][mask > 0] = ink
    return strip[::-1, ::-1]


def _office(span, floors, seed, kind='metro'):
    """Curtain wall drawn in 6 × 7 texel bays. Projecting piers are geometry."""
    residential = kind in ('inn', 'flat')
    nx = max(1, round(span / (2.4 if residential else 3.1)))
    y, x = np.indices((floors*7, nx*6))
    floor, room, i, j = y//7, x//6, x % 6, y % 7
    low, high, post, apron = {
        'metro': ((0x387275, 0x102c38), (0x699c99, 0x173747), JADE, PINK),
        'hall': ((0x3b7c85, 0x122f42), (0x79a9ac, 0x1c3a51), JADE, GRANITE),
        'citi': ((0x394d61, 0x121f34), (0x657d92, 0x1f2d46), IRON, IVORY),
        'inn': ((0x26394e, 0x0e1828), (0x476882, 0x1c2c3d), MIDNIGHT, MIDNIGHT),
        'flat': ((0x567a8e, 0x152037), (0x83a3b4, 0x25354a), IRON, STONE),
    }[kind]
    day = _patch(low, *x.shape)
    wave = (room + floor//4 + seed) % 9
    day[(wave < 4) ^ ((seed+room*3+floor//3) % 11 < 3)] = high
    group = room if residential else (room+floor % 2)//2
    tone = (group*29+floor*43+group*floor*7+seed*61+floor//7*17) % 101
    live = tone < (30 if residential else 34)
    cold = (tone % 5 < (1 if residential else 2))
    day[live & cold, 1] = 0x9cc9e1
    day[live & ~cold, 1] = 0xe5b582
    day[(tone % 11 < 4) & (j >= 5)] = high
    day[i == 0] = post
    day[j == 0] = apron
    if kind in ('metro', 'hall'):
        day[j == 1] = SHADOW
        day[j == 6] = TEAL
        day[(i == 0) & (room % 3 == 0)] = GRANITE
    elif kind == 'citi':
        day[j == 1] = (0xb5a390, 0x3a363d)
        day[j == 6] = SILVER
    elif residential:
        day[(i == 3) & (j > 0)] = post
        day[(tone % 3 == 1) & (i == 5)] = apron
        if kind == 'inn':
            day[(i == 0) & (room % 3 == 0)] = FRAME
    return day


def _edges(ring):
    points = np.asarray(ring, float)
    u, v = points.T
    if np.sum(u*np.roll(v, -1)-v*np.roll(u, -1)) < 0:
        points = points[::-1]
    for k, p in enumerate(points):
        q = points[(k+1) % len(points)]
        yield k, p, q, math.dist(p, q)


def _storeys(d, ring, low, high, floors, kind, coping=STONE, *, roof=ROOF, seed=0):
    for k, p, q, width in _edges(ring):
        pane = (_office(width, floors, k+3+seed, kind) if low > 0
                else windows('lobby', width, floors, k+1+seed))
        d.wall(p, q, low, high, pane)
        d.beam((*p, high), (*q, high), .61, coping, .68)
    if roof is not None:
        _cap(d, ring, high, roof)


def _terrace(d, a, b, v, z):
    """A raised seat wall and planting strip on the public edge."""
    d.block(a, v, b, v+1.8, z, z+.62, GRANITE, STONE)
    d.block(a+.28, v+.24, b-.28, v+1.56, z+.62, z+1.08, HEDGE, GARDEN)
    d.block(a+.45, v+1.65, b-.45, v+2.08, z+.24, z+.54, SHADOW, BRONZE)


def _awning(d, left, right, start, end, z, trim=SILVER):
    """Projected glazed awning with thin roof ribs and a light strip."""
    v0, v1 = min(start, end), max(start, end)
    d.block(left, v0, right, v1, z-.38, z, trim, GLASS, IRON)
    for u in np.linspace(left, right, max(3, round((right-left)/2))):
        d.beam((u, start, z+.12), (u, end, z+.12), .27, trim)
    d.beam((left+.45, end, z-.43), (right-.45, end, z-.43), .18, LAMP)
    for u in (left+.68, right-.68):
        d.beam((u, end+(start-end)*.26, 0), (u, end+(start-end)*.26, z), .63, trim)


def _citi_sign(d, a, b):
    """Tiny fascia with the two top-floor signs' measured aspect ratio."""
    panel = _patch(MIDNIGHT, 15, 23)
    glyph = _name('CITI', COOL, MIDNIGHT)[::-1, ::-1]
    panel[6:13, 3:20] = glyph
    for x in range(4, 19):
        y = 1+round(.074*(x-11)**2)
        panel[y:y+2, x] = RED
    d.wall(a, b, 71.85, 75.99, panel[::-1, ::-1])


def citigroup(d):
    """123 Front Street West. The two diagonal ends frame a deep notch."""
    ring = [(349, -175), (369.2, -175), (379.8, -164.7), (389.2, -164.7),
            (389.2, -175), (400.1, -175), (420, -155), (420, -143.5),
            (399.6, -143.5), (397.8, -145.3), (381.5, -145.3),
            (379.7, -143.5), (369, -143.5), (349, -163)]
    _storeys(d, ring, 0, 6.7, 1, 'citi', IVORY, roof=None)
    _storeys(d, ring, 6.7, 76.7, 19, 'citi', IVORY)
    # Granite corner blades turn with the diagonals. Two ends retain
    # their dark glazing above the canopy. The middle reads as an atrium.
    for k, a, b, length in _edges(ring):
        if k in (2, 3, 9):
            delta = b-a
            near = np.array([delta[1], -delta[0]])*.29/length
            d.wall(a+near, b+near, 6.8, 76.2, windows('atrium', length, 19, k))
            for p in np.linspace(a+near, b+near, 5):
                d.beam((*p, 6.4), (*p, 76.7), .36, SILVER)
        else:
            d.beam((*a, 0), (*a, 77.4), .94, IVORY)
            if length > 14:
                for t in (.14, .86):
                    p = a+(b-a)*t
                    d.beam((*p, 0), (*p, 6.72), 1.03, STONE)
        d.beam((*a, 76.92), (*b, 76.92), .81, IVORY, 1.16)
        d.beam((*a, 70.84), (*b, 70.84), .49, STONE, .55)
    # Mechanical enclosures sit back from both chamfers, keeping the
    # stair core and skylight separate from the broad office plate.
    louvers = _patch(FASCIA, 15, 31)
    louvers[1::3] = IRON
    louvers[:, ::10] = SILVER
    for x, y in [(354, -173), (396, -156)]:
        d.block(x, y, x+13, y+10, 76.7, 80.4, louvers, FRAME)
        d.block(x+1, y+1.6, x+11, y+8.4, 80.4, 81.1, IVORY, FASCIA)
        d.plant(x+1.45, y+3.12, 81.1, 3)
        d.block(x+11.2, y+.8, x+11.67, y+9.3, 80.4, 81.4, SILVER, FRAME)
    d.block(369, -162.7, 399.1, -155.2, 76.7, 78, FASCIA, FRAME)
    d.block(374, -153, 386, -147.5, 76.7, 79.6, louvers, ROOF)
    for u in (376, 380, 384, 388):
        d.block(u, -162, u+3.6, -155.8, 78, 78.5, SILVER, GLASS)
        d.beam((u+.15, -162, 78.62), (u+3.44, -162, 78.62), .27, FRAME)
    _citi_sign(d, (356.02, -175.36), (362.19, -175.36))
    _citi_sign(d, (413.04, -143.16), (406.87, -143.16))
    # The porch stays within the street recess. Low glazing and alternating
    # awnings distinguish the shops from the tower lobby.
    d.block(378.6, -170.3, 389.16, -164.2, 0, 5.7, 'lobby', FRAME)
    _awning(d, 377.4, 390.24, -169.84, -174.15, 5.85)
    _awning(d, 350.2, 367.6, -174.7, -177.3, 4.15, IVORY)
    for u in (377.5, 387):
        _terrace(d, u, u+3, -176.8, 0)
    # A stone terrace lies against the eastern point, facing York Street.
    d.block(420, -160.3, 423.4, -143.6, 0, .36, IVORY, STONE)
    for v in (-159, -150):
        d.block(421.55, v, 422.9, v+4.5, .36, .88, BRONZE, HEDGE)


def residence_inn(d):
    """255 Wellington. Dark room bays over a red masonry base."""
    ring = [(-218.35, -323.7), (-192.7, -323.7), (-192.7, -289.8),
            (-217.8, -289.8), (-217.8, -299.6), (-214.6, -299.6),
            (-214.6, -314.2), (-218.35, -314.2)]
    _storeys(d, ring, 0, 5.16, 1, 'inn', TERRA, roof=None)
    _storeys(d, ring, 5.16, 62.5, 20, 'inn', FRAME)
    # The west wall faces the blank party wall of 263. Keep the two
    # corner stacks glazed and recess the warm masonry spine between them.
    brick = _patch(TERRA, 143, 29)
    brick[::7] = (0x924c3a, 0x3a2533)
    brick[4::14, 2::4] = (0xc07a55, 0x543135)
    d.wall((-214.86, -299.63), (-214.86, -314.23), 0, 62.5, brick)
    d.wall((-192.4, -315), (-192.4, -299.1), 0, 16.4, windows('brick', 16, 5, 9))
    d.block(-195.8, -316, -192.16, -313.8, 0, 63, TERRA, STONE)
    for x in (-217.8, -213.8, -197.4, -193.2):
        d.block(x-.33, -324.19, x+.33, -323.5, 0, 62.55, FASCIA, SILVER)
    for x in (-218.1, -214.4, -196.7):
        d.block(x, -324.7, x+1.16, -322.8, 0, 5.56, TERRA, STONE)
    _awning(d, -213.55, -198.24, -323.43, -326.54, 4.9, IRON)
    d.wall((-212, -324), (-201.1, -324), 5.61, 7.46,
           _name('RESIDENCE INN', COOL, MIDNIGHT))
    # A light stone header over the main curtain wall carries the name.
    d.block(-216.9, -323.8, -194.5, -315, 62.5, 66.4, IVORY, ROOF)
    d.wall((-214.45, -324.08), (-196.73, -324.08), 63.85, 66.08,
           _name('RESIDENCE INN', MIDNIGHT, IVORY))
    d.wall((-209.3, -324.08), (-201.1, -324.08), 62.72, 63.86,
           _name('MARRIOTT', (0x962d34, 0xf96f5e), IVORY))
    d.block(-210.4, -315.25, -200.7, -295.1, 62.5, 63.6, FASCIA, FRAME)
    for v in (-313, -306, -300):
        d.plant(-209.1, v, 63.6)
    d.block(-198.4, -316.1, -196.6, -299.2, 62.5, 63.4, IRON, SILVER)
    d.block(-202.4, -300.7, -197.2, -299.1, 62.5, 63.4, IRON, FRAME)


def wellington_flats(d):
    """263 Wellington. Two balcony stacks beside the Residence Inn."""
    d.block(-244.3, -321.9, -219.05, -302.6, 0, 5, 'lobby', STONE)
    d.block(-236, -302.6, -227.4, -300.5, 0, 42.2, 'loft',
            FRAME, floors=13)
    ring = [(-244.3, -321.9), (-219.05, -321.9), (-219.05, -302.6), (-244.3, -302.6)]
    _storeys(d, ring, 5, 42.2, 12, 'flat', STONE)
    # The two projecting balcony stacks, separated by an inset strip
    # of pale concrete, read differently from the hotel room grid.
    for level in range(12):
        z = 5+level*3.1
        for a, b in [(-243.82, -236.3), (-227.43, -219.62)]:
            d.block(a, -323.81, b, -321.7, z, z+.33, STONE, SILVER, FASCIA)
            d.wall((a, -323.71), (b, -323.71), z+.33, z+1.44, TEAL)
            d.beam((a, -323.71, z+1.43), (b, -323.71, z+1.43), .21, SILVER)
        d.block(-236, -300.6, -227.4, -299.4, z, z+.29, STONE, SILVER, FASCIA)
        d.wall((-227.4, -299.48), (-236, -299.48), z+.29, z+1.3, TEAL)
    for x in (-236.1, -227.65):
        d.block(x-.38, -322.32, x+.38, -321.76, 0, 42.7, STONE, PALE)
    _awning(d, -236, -227.9, -321.8, -324.7, 4.22, IRON)
    d.wall((-233.48, -322.2), (-230.53, -322.2), 5.2, 6.85, _name('263', COOL, IRON))
    d.block(-241.4, -317, -221.45, -305.5, 42.2, 43.18, FASCIA, ROOF)
    d.block(-236, -318, -227.72, -309.02, 43.18, 46.22, IRON, FRAME)
    d.plant(-225.8, -313.5, 43.18, 1)
    d.plant(-240.3, -313.5, 43.18, 1)


def _lattice(d, x0, x1, v, low, top, panels, lean=0):
    """Open green steelwork over the opaque louvres of the penthouse."""
    height = top-low
    for z in np.linspace(low, top, max(3, round(height/1.8)+1)):
        offset = v+lean*(z-low)/height
        d.beam((x0, offset, z), (x1, offset, z), .38, GREEN)
    for x in np.linspace(x0, x1, panels+1):
        d.beam((x, v, low), (x, v+lean, top), .41, JADE)


def _lantern(d, x, y, width, depth, base, top):
    """Four glazed pitches. Each row insets over the row below."""
    rise = top-base
    # Tapering quads cannot be represented directly in the fixed-point
    # format. Short glass rows sit behind a continuous hip and ridge.
    steps = max(5, round(rise*2))
    glass = _patch(TEAL, 3, 24)
    glass[0] = GREEN
    glass[:, ::4] = JADE
    glass[1:, 1::8] = (0x669da5, 0x396b80)
    def ring(t):
        u, v = width*.5*(1-t*.73), depth*.5*(1-t*.82)
        return np.array([[x-u, y-v], [x+u, y-v], [x+u, y+v], [x-u, y+v]])
    for j in range(steps):
        a, b = ring(j/steps), ring((j+1)/steps)
        for k, p in enumerate(a):
            q = a[(k+1) % 4]
            delta = (b[k]+b[(k+1) % 4]-p-q)*.5
            d.wall(p, q, base+rise*(j/steps), base+rise*((j+1)/steps), glass, delta)
    foot, tip = ring(0), ring(1)
    d.lid(*tip[0], *tip[2], top, GREEN)
    for k, p in enumerate(foot):
        j = (k+1) % 4
        d.beam((*p, base), (*tip[k], top), .59, GREEN)
        d.beam((*tip[k], top), (*tip[j], top), .43, SILVER)
        for t in (.25, .5, .75):
            a, b = p+(foot[j]-p)*t, tip[k]+(tip[j]-tip[k])*t
            d.beam((*a, base), (*b, top), .32, JADE)


def _metro_wing(d, x, y, side, crown):
    """Mirror the rounded street corners and the stepped courtyard side."""
    def grid(u, v):
        return x+u, y+side*v

    def at(u, v, z):
        return (*grid(u, v), z)

    def block(u0, v0, u1, v1, low, high, wall, roof):
        a, b = grid(u0, v0)
        c, e = grid(u1, v1)
        d.block(a, min(b, e), c, max(b, e), low, high, wall, roof)

    # The projections on the courtyard side leave both axial walks open.
    plan = [(-23.4, -17.2), (23.4, -17.2), (23.4, -15), (25.6, -15),
            (25.6, -9.9), (31.2, -9.9), (31.2, 10.5), (30.8, 12.8),
            (29.5, 14.8), (27.1, 16.6), (24.65, 17.28), (-24.65, 17.28),
            (-27.1, 16.6), (-29.5, 14.8), (-30.8, 12.8), (-31.2, 10.5),
            (-31.2, -9.9), (-25.6, -9.9), (-25.6, -15), (-23.4, -15)]
    ring = [grid(u, v) for u, v in plan]
    eave = crown-12.4
    seed = 11 if side > 0 else 31
    _storeys(d, ring, 0, 6.8, 1, 'metro', PINK, roof=None, seed=seed)
    _storeys(d, ring, 6.8, eave, 15, 'metro', GRANITE, seed=seed)
    for k, p, q, width in _edges(ring):
        d.beam((*p, 5.96), (*q, 5.96), .84, SHADOW, .62)
        d.beam((*p, eave-1.12), (*q, eave-1.12), .8, PINK, 1.35)
        if width > 8:
            n = max(2, int(round(width/8.35)))
            for point in np.linspace(p, q, n+1):
                d.beam((*point, 0), (*point, 6.42), 1.14, GRANITE)
                d.beam((*point, 6.7), (*point, eave-.62), .63, PINK)
    # Glazed vertical slots at each end of the central strip.
    for sign in (-1, 1):
        u = 14.5*sign
        block(u-1.06, 17, u+1.06, 17.74, 6.8, eave+.56, TEAL, GREEN)
        for du in (-1, 1):
            d.beam(at(u+du, 17.71, 6.8), at(u+du, 17.71, eave+.7), .45, GRANITE)
        block(25.9*sign-2.15, -6.8, 25.9*sign+2.15, 10.8, eave, eave+1.1, PINK, ROOF)
        d.plant(x+25.9*sign-1.56, y-2, eave+1.1, 1)
    _awning(d, x-10.5, x+10.5, y+16.87*side, y+19.76*side, 5.93, JADE)
    _awning(d, x-6.32, x+6.32, y-16.82*side, y-19.61*side, 5.75, GREEN)
    for front in (1, -1):
        z = 4.6 if front > 0 else 4.4
        block(-7.55, 16.94*front, 7.55, 17.82*front, 0, z, 'lobby', JADE)
        text = '200' if side > 0 else '225'
        d.wall(grid(1.91*side*front, 18*front), grid(-1.91*side*front, 18*front),
               3.14, 4.59, _name(text, COOL, IRON))
    for left in (-23.6, 13.4):
        _terrace(d, x+left, x+left+10.1, y+18.76*side-1, 0)
    # Shallow hip screens wrap the service houses. The upper ridge is
    # deliberately open so the frame reads against sky from the square.
    louvers = _patch(JADE, 14, 41)
    louvers[1::3] = (0x366357, 0x17313a)
    louvers[:, ::8] = GREEN
    block(-21.8, -11.1, 21.8, 10.2, eave, eave+4.25, louvers, ROOF)
    block(-12.9, -7.5, 12.9, 7.5, eave+4.25, eave+8.27, louvers, JADE)
    for end in (-1, 1):
        v = 11.55*end
        _lattice(d, x-22, x+22, y+v*side, eave+.31, eave+6.55, 17, -2.25*end*side)
        _lattice(d, x-13.6, x+13.6, y+8*end*side,
                 eave+5.52, crown-.25, 12, -3.3*end*side)
        d.beam(at(-13.76, 4.7*end, crown-.25), at(13.76, 4.7*end, crown-.25),
               .43, GREEN)
        for a in (-21.8, 21.8):
            d.beam(at(a, 11.55*end, eave), at(a, 9.3*end, eave+6.55), .49, GREEN)
    for u in np.linspace(-13.5, 13.5, 9):
        d.beam(at(u, -4.7, crown-.25), at(u, 4.7, crown-.25), .44, JADE)
    for u in (-21.14, 14.68):
        d.plant(x+u, y-6, eave+4.25)
        d.plant(x+u, y+2, eave+4.25)
    for u in (-13.48, 13.48):
        for v in (-4.7, 4.7):
            d.beam(at(u, v, crown-.26), at(u, v, crown+.18), .34, RED)


def king_tower(d):
    """225 King Street West, north lip of David Pecaut Square."""
    _metro_wing(d, 43.46, -459.97, -1, 71.9)


def wellington_tower(d):
    """200 Wellington Street West, the companion office building."""
    _metro_wing(d, 44.23, -366.67, 1, 74)


def metro_hall(d):
    """55 John Street. The central rounded tower steps back over the square."""
    base = [(-60, -457), (-13, -457), (-13, -444), (-9, -444),
            (-9, -432), (29.3, -432), (29.3, -427), (34.8, -427),
            (38.28, -423), (40.7, -417.8), (42.2, -414), (42.2, -411.6),
            (40.7, -407.7), (38.53, -402), (34.8, -399), (29.3, -399),
            (29.3, -394.2), (-8.5, -394.2), (-8.5, -380.8),
            (-12.6, -380.8), (-12.6, -367.4), (-59.2, -367.4),
            (-59.2, -380.7), (-63.5, -380.7), (-63.5, -443.2), (-60, -443.2)]
    _storeys(d, base, 0, 5.2, 1, 'hall', GRANITE, roof=None)
    _storeys(d, base, 5.2, 16.54, 3, 'hall', GRANITE)
    # Lower stone shoulders face the public walks to King and Wellington.
    for k, p, q, length in _edges(base):
        if length > 11:
            for a in np.linspace(p, q, round(length/6)+1):
                d.beam((*a, 0), (*a, 5.52), 1.15, PINK)
                d.beam((*a, 5.52), (*a, 16.7), .76, GRANITE)
        if 7 <= k <= 13:
            # A shallow curved canopy follows the entrance rotunda.
            mid = (p+q)*.5
            unit = mid-(29, -413)
            unit /= np.linalg.norm(unit)
            a, b = p+unit*1.55, q+unit*1.55
            d.beam((*a, 5.3), (*b, 5.3), 3.7, GREEN, .56)
            d.beam((*a, 0), (*a, 5.21), .87, GRANITE)
            d.beam((*(a+unit), 5), (*(b+unit), 5), .23, LAMP)
    d.wall((42.55, -420.5), (42.55, -405.4), 5.87, 8.06, _name('METRO HALL', COOL, JADE))
    d.block(-64.1, -424.2, -63.2, -402, 0, 5.61, 'lobby', SHADOW)
    d.block(-67.3, -424.45, -63.4, -401.6, 5.4, 5.93, GREEN, GLASS, IRON)
    d.wall((-67.55, -406.55), (-67.55, -420), 4.94, 6.64, _name('METRO HALL', COOL, JADE))
    for y in (-423.5, -415.7, -410.28, -402.43):
        d.beam((-66.8, y, 0), (-66.8, y, 5.42), .81, GRANITE)
    # Two low roof gardens and the glazed winter garden on the square.
    for y in (-454.3, -391.6):
        d.block(-57.3, y, -15.2, y+21.2, 16.54, 16.91, PINK, FRAME)
        d.block(-55.2, y+1.4, -46.1, y+19.6, 16.91, 17.62, BRONZE, GARDEN)
        d.block(-45.1, y+1.4, -17.23, y+4.8, 16.91, 17.57, PINK, HEDGE)
        d.block(-42.4, y+6.4, -24.1, y+17.5, 16.91, 18.53, FASCIA, GLASS)
        for u in range(-42, -24, 3):
            d.beam((u, y+6.38, 18.72), (u, y+17.56, 18.72), .36, GREEN)
        d.plant(-22.48, y+9.36, 16.91, 1)
    _lantern(d, 18.9, -413.1, 22, 28.5, 16.54, 22.86)
    for y in (-431, -397):
        d.block(11, y, 27.45, y+2.14, 16.54, 17.15, FASCIA, GREEN)
    # The western annex ends at the first setback. Its upper roof is
    # exposed along John, behind the barrel of the tower.
    annex = [(-63.6, -430.72), (-43.8, -430.72), (-43.8, -394.84),
             (-63.6, -394.84)]
    _storeys(d, annex, 16.54, 74, 14, 'metro', PINK)
    d.block(-62, -425, -56.8, -400, 74, 75.8, FASCIA, FRAME)
    for y in (-423, -414.8, -406.6):
        d.plant(-61.05, y, 75.8, 1)
    # City survey 460758 contains the curved perimeter and a raised
    # 17 m service spine overlooking David Pecaut Square.
    tower = [(-4.05, -421.5), (-4.05, -403.9), (-10.55, -403.9),
             (-14.8, -398.6), (-18.4, -396.3), (-23, -394.4), (-28, -393.7),
             (-33.05, -393.3), (-37.3, -393.8), (-41.3, -395.1), (-45.5, -396.7),
             (-49.35, -399.3), (-52.3, -402.6), (-54.2, -406.55), (-55.07, -411.8),
             (-54.67, -416.4), (-53.02, -420.2), (-50.26, -424.18), (-46.7, -427.01),
             (-42.6, -429.23), (-37.52, -430.89), (-31.3, -431.85),
             (-25.64, -431.3), (-20.96, -430.15), (-16.8, -428.23),
             (-13.4, -425.42), (-10.55, -421.5)]
    _storeys(d, tower, 16.54, 106.55, 22, 'hall', GRANITE)
    for _, p, q, _ in _edges(tower):
        start = 74 if p[0] < -44 else 16.54
        d.beam((*p, start), (*p, 106.64), .6, GRANITE)
        d.beam((*p, 103.5), (*q, 103.5), .46, JADE, .62)
        if p[0] >= -44:
            d.beam((*p, 26.82), (*q, 26.82), .74, GRANITE, .86)
    # A narrow pink granite frame separates the two vertical glass ribbons.
    for v in (-421.52, -418.1, -412.7, -407.3, -403.88):
        d.block(-4.4, v-.44, -3.42, v+.44, 16.54, 120.45, PINK, GRANITE)
    d.block(-20.8, -421.35, -4.01, -404.05, 106.55, 120.63, 'atrium', GREEN, floors=3)
    d.wall((-3.18, -420.47), (-3.18, -404.9), 101.4, 105.15,
           _name('TORONTO', COOL, JADE))
    # The original height field treated the 104–114 m centre as several
    # pits. Step inward and UP towards an open green pyramidal crown.
    centre = np.array([-31.45, -412.55])
    ring = (np.asarray(tower[3:-2])-centre)*[.83, .85]+centre
    for _, p, q, length in _edges(ring):
        panes = _patch(TEAL, 10, max(3, round(length*2)))
        panes[1::3] = JADE
        panes[:, ::4] = GREEN
        d.wall(p, q, 106.55, 113.22, panes)
        d.beam((*p, 106.55), (*p, 114.06), .51, GREEN)
        d.beam((*p, 113.52), (*q, 113.52), .43, GREEN)
    _cap(d, ring, 113.22, JADE)
    d.block(-43.5, -422.84, -21, -402.22, 113.22, 114.36, JADE, TEAL)
    _lantern(d, -32.43, -412.58, 22.15, 20.14, 114.36, 127.76)
    # Glazed access cover and narrow ribs, beneath the lantern.
    d.block(-18.43, -417.4, -7.6, -407.65, 120.63, 120.95, JADE, TEAL)
    for u in (-17.65, -14.53, -11.4, -8.28):
        d.beam((u, -417.18, 121.04), (u, -407.94, 121.04), .26, GREEN)
    for y in (-421, -405):
        d.block(-6.84, y, -6.39, y+.45, 120.63, 121.03, RED, RED)


BUILDERS = {
    citigroup: 'office',
    king_tower: 'office',
    wellington_tower: 'office',
    metro_hall: 'public',
    residence_inn: 'hotel',
    wellington_flats: 'home',
}


def add(mesh, placement):
    """Batch each site into the existing day and night building atlas."""
    for builder, use in BUILDERS.items():
        body = Detail(mesh, placement)
        builder(body)
        with facade(mesh, use):
            body.flush()

"""Model both sides of Bremner in the rotating camera. See SOUTHCORE.md.

All plans below use the downtown street grid. U increases along Bremner toward
York and V south toward the lake. Walls are registered quads, while deep roof
openings use the same merged voxels as the rest of the district.
"""
import math

import numpy as np

from orbit_materials import facade

from orbit_landmarks import Model
from orbit_map import way


ANGLE = -16
C, S = math.cos(math.radians(16)), math.sin(math.radians(16))
SFC = 'Bremner Tower / PwC Tower / Delta Toronto'
OFFICE = '16 York'
ICE = 'Ice East / Ice West'
TEN = 'Ten York'
INFINITY = 'Survey block 461188'
TELUS = 'TELUS Harbour / Scotiabank Arena / Air Canada Centre east facade'

# Tight envelopes around just the occupied cells of each surveyed parcel.
# The western half of the ÏCE survey includes the two southern Infinity wings.
PARCELS = {
    SFC: (247, 438, -11, 74), OFFICE: (346, 434, 100, 155),
    ICE: (251, 433, 152, 264), TEN: (337, 437, 264, 304),
    INFINITY: (250, 331, 102, 173), TELUS: (468, 560, 10, 68),
}


def reserve(name, heights, x, y):
    """Replace these buildings without erasing the arena on the same block."""
    if name not in PARCELS:
        return heights
    left, right, back, front = PARCELS[name]
    u, v = C*x-S*y, S*x+C*y
    replace = (u > left) & (u < right) & (v > back) & (v < front)
    if name == TELUS:
        # The 10 and 12 m eastern galleries belong to the arena. Only the
        # 18 m service strip and the 122–134 m stepped office are ours.
        replace &= (heights >= 122) | ((heights == 18) & (u < 550) & (v < 23))
    return np.where(replace, 0, heights)


def _outline(ident):
    """Rounded local metres from the repository's OSM building:part rings."""
    x, y = np.asarray(way(ident)[:-1]).T
    ring = np.column_stack((C*x-S*y, S*x+C*y))
    if np.dot(x, np.roll(y, -1)) < np.dot(y, np.roll(x, -1)):
        ring = ring[::-1]
    return ring


def _rect(x, y, w, d):
    return np.array([(x-w/2, y-d/2), (x+w/2, y-d/2),
                     (x+w/2, y+d/2), (x-w/2, y+d/2)])


def _rgb(value):
    return (value >> 16, (value >> 8) & 255, value & 255)


# Day and night pairs. Keep the glass visibly bluer than the stone and trim
# so the renderer can distinguish them when the camera moves past a tower.
SILVER = (0xc6d1d1, 0x52667a)
PORCELAIN = (0xe5e7e1, 0x657283)
CHARCOAL = (0x41474d, 0x161e2a)
SEAM = (0x506274, 0x142434)
STONE = (0xa19c93, 0x3f4247)
ROOF = (0x818b91, 0x243240)
MOSS = (0x859567, 0x233531)
BRANCH = (0x615442, 0x282731)
PINE = (0x3d614e, 0x182e31)
CEDAR = (0x647d54, 0x24392c)
GLASS = (0x5688a4, 0x253f58)
CLEAR = (0x86b7ca, 0x447897)
WOOD = (0xb08965, 0x80553b)
LAMP = (0xe4d5b9, 0xffd692)
ICE_LIGHT = (0xcedce1, 0x98dafa)
MARKER = (0xba4c4b, 0xff372f)

# Base curtain, spandrel and trim. The tonal changes run in banks of bays.
SKINS = {
    'delta':   (0x6999b6, 0x7899ac, 0xabc2cb),
    'reveal':  (0x254866, 0x193047, 0x487899),
    'bremner': (0x487d94, 0x305468, 0x7197a7),
    'pwc':     (0x75a5bb, 0x496d83, 0xacc0c6),
    'telus':   (0x457690, 0x779eae, 0xa0b7be),
    'york':    (0x507c91, 0x3a5b6d, 0x7fa4b6),
    'ice':     (0x759dab, 0xb2c3c4, 0x627e8b),
    'ten':     (0x52829b, 0x48647a, 0x9eb7c7),
    'grand':   (0x75929e, 0x9da7a3, 0x5c717a),
    'simcoe':  (0x617e8e, 0xc1bbae, 0x819292),
    'lobby':   (0x49788c, 0x354958, 0xa3b2b2),
    'crown':   (0x83b7c9, 0x6995ab, 0xc1d0d6),
}


def _curtain(width, levels, skin, face, phase, north=False):
    """A room or office bay owns one light. Mullions stay dark after sunset."""
    flats = skin in ('ice', 'ten', 'grand', 'simcoe')
    lobby = skin == 'lobby'
    hotel = skin == 'delta'
    bays = max(1, round(width / (2.35 if lobby or hotel else 2.85)))
    rows = 7 if lobby else 4 if flats else 5
    j, i = np.indices((levels*rows, bays*4))
    k, b = j//rows, i//4
    # Separate per-floor occupancy from broad patches of sky on the glass.
    seed = 71*phase+19*face
    group = b//(1 if hotel or flats else 3)
    # Hash a suite, so adjacent rooms agree without whole lit floors.
    key = (seed*73 + k*1993 + group*9176).astype(np.uint32)
    key = ((key >> 16) ^ key) * 0x45d9f3b
    key = ((key >> 16) ^ key) * 0x45d9f3b
    code = ((key >> 16) ^ key).astype(np.int64) % 101
    glint = ((k//5*19+b//2*37+seed) % 7-3)*4 + ((b*29+k*5+seed) % 7-3)*2
    glint += (face*11+phase) % 21 - 11
    pane, belt, frame = SKINS[skin]
    day = np.clip(_rgb(pane)+glint[..., None], 0, 255).astype(np.uint8)
    night = np.broadcast_to([21, 39, 58], day.shape).astype(np.int16)
    night += ((glint//3)[..., None])
    night = night.astype(np.uint8)
    lit = code < (68 if lobby else 38 if hotel else 26 if flats else 28)
    if skin in ('reveal', 'crown'):
        lit = np.zeros_like(lit)
        night[:] = _rgb(0x19324b if skin == 'reveal' else 0x355b72)
    warm = (code+face*11+k*7) % 11 < (9 if flats or lobby or hotel else 4)
    bright = (code+b*5) % 7 < 3
    if not lobby:
        # Blinds break up both the reflected sky and late-day office lights.
        lowered = (code % 13 < 2) & (j % rows >= rows-2)
        day[lowered] = np.clip(day[lowered].astype(int) + 21, 0, 255)
        lit &= ~lowered
    night[lit & warm] = _rgb(0xb38058)
    night[lit & warm & bright] = _rgb(0xffd593)
    night[lit & ~warm] = _rgb(0x5485a6)
    night[lit & ~warm & bright] = _rgb(0xa7d8e7)
    if hotel:
        # Horizontal white bands on the north mass and individual scattered
        # white panels on the folded south and side elevations.
        white = ((k % 5 == 1) & ((b+phase) % 8 < 6) if north else
                 (k*29+b*37+k*b*2+seed) % 97 < 5)
        day[white], night[white] = map(_rgb, PORCELAIN)
    divider = i % 4 == 0
    day[divider], night[divider] = _rgb(frame), _rgb(0x2b4154)
    spandrel = j % rows == 0
    day[spandrel], night[spandrel] = _rgb(belt), _rgb(0x2a3949 if flats else 0x172938)
    if skin == 'crown':
        night[divider] = _rgb(0x80abc3)
    if lobby:
        sill = (j % rows == rows-1) & ~divider
        day[sill] = _rgb(0xb0c5c7)
        night[sill] = _rgb(0xf7cf91)
    return day, night


class _Site:
    """Batch single-colour trims and panel textures into a single mesh chunk."""
    def __init__(self, mesh, placement):
        self.mesh, self.placement = mesh, placement
        self.transform, _ = placement(0, 0, 0, ANGLE, 1)
        self.points, self.atlas, self.texels = [], [], {}
        self.phase = 0

    def quad(self, p, q, r, material):
        if isinstance(material[0], int):
            if material not in self.texels:
                patch = [np.array([_rgb(rgb)], np.uint8) for rgb in material]
                self.texels[material] = self.mesh.atlas(patch)
            start, w, h = self.texels[material], 1, 1
        else:
            h, w = material[0].shape[:2]
            start = self.mesh.atlas([a.reshape(-1, 3) for a in material])
        self.points.append((p, q, r))
        self.atlas.append((w, h, start))

    def flush(self):
        w, h, first = np.asarray(self.atlas).T
        self.mesh.append(np.asarray(self.points) @ self.transform, w, h, first, 1)
        self.points.clear()
        self.atlas.clear()

    def wall(self, p, q, lo, hi, material):
        self.quad((*p, lo), (*q, lo), (*p, hi), material)

    def deck(self, x, y, z, w, d, material, underside=False):
        a, b, _, c = _rect(x, y, w, d)
        if underside:
            b, c = c, b
        self.quad((*a, z), (*b, z), (*c, z), material)

    def box(self, x, y, lo, w, d, h, side, top=None):
        ring = _rect(x, y, w, d)
        for p, q in zip(ring, np.roll(ring, -1, axis=0)):
            self.wall(p, q, lo, lo+h, side)
        self.deck(x, y, lo+h, w, d, side if top is None else top)

    def lid(self, polygon, z, ink, step=.5):
        # Orbital faces are parallelograms. Follow a non-rectangular parapet
        # with half-metre strips ending just beyond the matching glass edge.
        x, y = np.asarray(polygon).T
        dx, dy = np.roll(x, -1)-x, np.roll(y, -1)-y
        count = math.ceil(np.ptp(y)/step)
        for i in range(count):
            d = np.ptp(y)/count
            v = y.min()+(i+.5)*d
            hits = (y > v) != (y+dy > v)
            edges = np.sort(x[hits]+(v-y[hits])*dx[hits]/dy[hits])
            for a, b in zip(edges[::2], edges[1::2]):
                self.deck((a+b)/2, v, z, b-a+.32, d+.2, ink)

    def walls(self, ring, lo, hi, levels, skin):
        self.phase += 1
        for i, (p, q) in enumerate(zip(ring, np.roll(ring, -1, axis=0))):
            pattern = skin[i] if isinstance(skin, tuple) else skin
            if pattern in SKINS:
                width = math.dist(p, q)
                pattern = _curtain(width, levels, pattern, i, self.phase, i == 0)
            self.wall(p, q, lo, hi, pattern)

    def panes(self, ring, lo, hi, levels, skin, trim=ROOF):
        self.walls(ring, lo, hi, levels, skin)
        if len(ring) == 4 and len(set(np.asarray(ring)[:, 0])) == 2:
            a, _, b, _ = ring
            self.deck(*(np.add(a, b)/2), hi, *np.subtract(b, a), trim)
        else:
            self.lid(ring, hi, trim)


def _membrane(w, d):
    """Seams, edge flashings and a service walk visible on larger roofs."""
    y, x = np.indices((round(d*2), round(w*2)))
    joint = (x % 18 == 6) | (y % 21 == 6)
    rim = (x < 2) | (y < 2) | (x > w*2-4) | (y > d*2-4)
    walk = (abs(y-d) < 2) | (abs(x-w) < 2) | rim
    tones = np.array([[*map(_rgb, pair)] for pair in (ROOF, (0x68747f, 0x1b2838),
                                                       (0xb5b5b1, 0x35404e))], np.uint8)
    pixels = tones[np.where(walk, 2, joint)]
    return pixels[:, :, 0], pixels[:, :, 1]


def _equipment(site, u, v, floor, w, d, h, *, horizontal=True, lamps=False):
    """A lift overrun, ribbed mechanical screen and paired condenser grilles."""
    site.box(u, v, floor, w, d, h-.25, SEAM, CHARCOAL)
    site.box(u, v, floor+h-.25, w+.35, d+.35, .25, SILVER, ROOF)
    for z in np.arange(floor+.6, floor+h-.4, .91):
        for side in (-1, 1):
            x = u+side*(w/2+.16)
            y = v+side*(d/2+.16)
            site.wall((u+side*w/2, y), (u-side*w/2, y), z, z+.28, ROOF)
            site.wall((x, v-side*d/2), (x, v+side*d/2), z, z+.28, ROOF)
    size = min(4.5, (w*.35 if horizontal else d*.35), .65*min(w, d))
    j, i = np.indices((15, 15))-7
    r = np.hypot(i, j)
    fan = (r < 7) & ((r > 5.75) | (r < 1.5) | (np.sin(np.arctan2(j, i)*5+r/3) > .25))
    grille = tuple(np.where(fan[..., None], _rgb(a), _rgb(b)).astype(np.uint8)
                   for a, b in zip(ROOF, CHARCOAL))
    for s in (-1, 1):
        x = u+s*w*.23 if horizontal else u
        y = v if horizontal else v+s*d*.23
        site.box(x, y, floor+h, size, size, .5, SILVER, grille)
        offset = w*.33 if not horizontal else d*.33
        x, y = (x, v+s*offset) if horizontal else (u+s*offset, y)
        site.box(x, y, floor+h, 4.5 if horizontal else .58,
                 .58 if horizontal else 4.5, .38, SEAM, SILVER)
        if lamps:
            site.box(u+s*(w/2-.5), v-d/2+.5, floor+h, .32, .32, 1., SEAM, MARKER)


def _plant(site, u, v, z, scale=1.):
    site.box(u, v, z, .45, .45, 2.*scale, BRANCH)
    for k, width in enumerate((3.3, 2.5, 1.4)):
        site.box(u, v, z+(1.25+k)*scale, width*scale, width*scale, scale, PINE, CEDAR)


def _garden(site, u, v, z, w, d, n=3):
    """Raised beds, a timber perimeter and a footpath between the two rows."""
    site.box(u, v, z, w, d, .42, STONE, WOOD)
    for sign in (-1, 1):
        y = v+sign*d*.25
        site.box(u, y, z+.42, w-1, d/2-1.25, .3, SILVER, MOSS)
        for k, x in enumerate(np.linspace(u-w*.38, u+w*.38, n)):
            shade = (k*7+sign+int(v)) % 5
            _plant(site, x, y+(shade-2)*.065*d/4, z+.72, .62+shade*.15)
        site.box(u+sign*(w/2-1.25), v, z+.42, .32, .32, .95, CHARCOAL, LAMP)


def _entrance(site, x, y, width, side=1, top=6.5):
    """Street-facing glazed doors with lit bronze frames under a thin canopy."""
    site.box(x, y+side*1.55, top, width+2, 3.7, .45, SEAM, CLEAR)
    site.deck(x, y+side*1.65, top, width+1.9, 3.4, WOOD, underside=True)
    site.box(x, y+side*3.45, top, width+2.1, .28, .23, LAMP)
    for offset in (-.48, -.24, 0, .24, .48):
        site.box(x+width*offset, y+side*.4, 0, .34, .9, top, SILVER)
    for sign in (-1, 1):
        site.box(x+sign*width*.12, y+side*.91, .15, width*.18, .25, 3.6, GLASS)
        site.box(x+sign*width*.033, y+side*1.09, 1.25, .19, .24, 1.14, LAMP)


def _delta(site):
    # The south glass bows out on the centre line. Two recessed dark-blue
    # slots separate the hotel wings. The north elevations have white strips.
    plan = [(253.5, 3.875), (281., 3.875), (281., 16.), (278.75, 16.),
            (278.75, 18.75), (280.5, 18.75), (280.5, 31.), (268.25, 33.75),
            (254.5, 30.625), (252.75, 18.75), (255.75, 18.75), (255.75, 16.),
            (253.5, 16.)]
    seam = {2, 3, 4, 9, 10, 11}
    skins = tuple('reveal' if j in seam else 'delta' for j in range(len(plan)))
    site.panes(plan, 16, 148, 43, skins)
    # The south screen projects above the roof. Keep a visible, recessed
    # service yard instead of closing the whole top with a blue rectangle.
    site.walls(_rect(267.25, 10, 27.5, 12.25), 148, 152, 1, 'crown')
    site.deck(267.25, 10., 151.6, 27.5, 12.25, ROOF)
    wing = plan[5:10]
    site.walls(wing, 148, 156.7, 2, 'crown')
    for p, q in zip(wing[:-1], wing[1:]):
        site.wall(p, q, 156.7, 157., SILVER)
    for v in (9., 22.5):
        _equipment(site, 267., v, 148 if v > 16 else 151.6, 15, 7, 3, lamps=v > 16)
    # Black stone floating above the recesses of the lobby on Lower Simcoe.
    site.panes(_rect(269.5, 31., 38., 71.), 0, 6., 1, 'lobby')
    site.panes(_rect(269.5, 32., 40., 75.), 6., 16., 2, 'reveal')
    for z, h in ((6., 1.5), (10.2, 1.3), (14.4, 1.6)):
        site.box(269.5, 32., z, 40.5, 75.5, h, CHARCOAL, ROOF)
    site.deck(269.5, 32., 6., 40.5, 75.5, CHARCOAL, underside=True)
    _entrance(site, 271., 66.5, 17., top=5.35)
    _garden(site, 269.5, 49., 16., 32., 24., 5)
    for side in (-1, 1):
        site.box(269.5+side*19.8, 32., 16., .46, 74., .8, SEAM, SILVER)
    site.box(269.5, 69., 16., 40., .5, .8, SEAM, SILVER)
    for i in range(7):
        site.box(254.+5*i, 64., 16., 2.5, .95, .74, WOOD, STONE)

    # The south elevation at SOCO has deep vertical stone reveals. A single
    # picture window returns onto Lower Simcoe above the glass lobby.
    site.box(269.5, 69.94, 6., 40., 1., 10.25, CHARCOAL, ROOF)
    for j in range(10):
        x = 251.4+3.93*j
        w = 1.62 if j in (1, 4, 8) else 2.79
        site.box(x, 70.53, 7., w, .30, 8.5, SEAM)
        site.wall((x+w/2-.12, 70.76),(x-w/2+.12, 70.76), 7.4, 14.72,
                  (0x293c49, 0x715c47) if j in (2,5,6) else (0x263847,0x203446))
        site.box(x, 70.78, 11.58, w-.13, .29, .19, CHARCOAL)
        site.box(x, 70.95, 14.73, w+.12, .88, .58, CHARCOAL)
    site.box(249.13,51.1,7.,.85,30.,8.66,CHARCOAL)
    site.box(248.56,51.1,8.23,.48,27.9,6.,GLASS)
    for v in np.arange(37.38,65.,3.9):
        site.box(248.19,v,8.13,.3,.26,6.31,SEAM)
    for x in (254.,258.3,280.,284.6):
        site.box(x,71.39,0.,3.7,1.27,.87,SEAM,CEDAR)
        site.box(x,71.39,.85,3.15,.89,.4,(0x97503b,0x573023),PINE)


def _offices(site):
    """The transverse 18 York tower and the north–south 120 Bremner tower."""
    # Link the roof gardens while keeping the loading court south of the link.
    site.panes(_rect(296., 19., 14., 29.), 0., 16., 3, 'lobby', MOSS)
    site.box(288.75, 19., 6., 1.2, 29., 10., CHARCOAL, ROOF)
    site.panes(_rect(367., 38., 128., 58.), 0., 16., 3, 'lobby')
    site.panes(_rect(324., 8., 40., 6.), 0., 16., 3, 'reveal')
    site.panes(_rect(325., 68., 44., 4.), 0., 16., 3, 'lobby')
    for u, v, w in ((325., 70., 44.), (389., 67., 84.)):
        site.box(u, v, 14.9, w, .85, 1.1, SEAM, SILVER)
        for x in np.arange(u-w/2+1, u+w/2, 7.):
            site.box(x, v, 0, .68, 1.14, 14.9, SILVER)
        _entrance(site, u, v, 21.)

    # East canopy at 18 York. The lower revolving doors and the soffit
    # line up with the open slot in the black upper frame.
    site.box(431.37,46.,0.,.97,22.25,10.62,CHARCOAL)
    site.box(432.01,46.,.32,.45,20.78,9.56,GLASS)
    site.box(434.33,46.,10.35,6.74,23.44,.72,CHARCOAL)
    site.deck(434.33,46.,10.32,6.74,23.44,ROOF,underside=True)
    for y in (36.12,55.88):
        site.box(433.22,y,0,1.64,1.44,10.74,SILVER)
    for x in np.arange(432.61,437.55,.84):
        site.box(x,46.,10.17,.29,18.,.24,SEAM)
    for y in (39.,42.5,46.,49.5,53.):
        site.box(435.46,y,10.11,1.69,.3,.26,LAMP)
        site.box(432.42,y,0,.38,.31,6.18,SEAM)
    site.box(433.01,46.,4.56,2.26,16.78,.5,SEAM,CLEAR)
    _garden(site, 386., 18., 16., 74., 12., 9)
    _garden(site, 353., 42., 16., 14., 29.)
    _garden(site, 296., 21., 16., 11., 17., 2)
    for pwc, x, y, w, d, hi, floors in (
            (False, 324.5, 36.5, 36.5, 61.5, 136., 27),
            (True, 396.5, 45.5, 66.5, 38.5, 118., 23)):
        plan = _rect(x, y, w, d)
        site.panes(plan, 16., hi-10, floors, 'pwc' if pwc else 'bremner')
        site.walls(plan, hi-10, hi, 2, 'crown')
        site.deck(x, y, hi-2.75, w, d, _membrane(w, d))
        for sign in (-1, 1):
            for t in (-1, 1):
                site.box(x+sign*(w/2-.14), y+t*(d/2-.14),
                         16., .62, .62, hi-16., SILVER)
            site.box(x, y+sign*(d/2), hi-.4, w+.5, .4, .4, SILVER)
        # Long blades on Bremner's side walls, paired horizontal rails on PwC.
        for sign in (-1, 1):
            if pwc:
                for z in np.linspace(16., hi-10, 9):
                    site.box(x, y+sign*d/2, z, w, .61, .33, SILVER)
            else:
                for v in np.linspace(y-d/2+4, y+d/2-4, 10):
                    site.box(x+sign*(w/2+.24), v, 16., .74, .37, hi-16., SILVER)
        if pwc:
            for v in (-10.5, 10.5):
                site.box(x, y+v, hi-2.75, 35., 2.75, .8, SEAM, CLEAR)
                for u in np.arange(-16., 17., 3.2):
                    site.box(x+u, y+v, hi-1.95, .33, 2.75, .25, SILVER)
            _equipment(site, x, y, hi-2.75, 31., 13., 2.25)
            for u in (-22, 22):
                _equipment(site, x+u, y, hi-2.75, 8., 18., 1.75, horizontal=False)
        else:
            for u in (-11.5, 11.5):
                site.box(x+u, y, hi-2.75, 3., 27., .65, SEAM)
                for v in np.arange(-11., 12., 3.):
                    site.box(x+u, y+v, hi-2.1, 2.45, 2.4, .6, ROOF, SILVER)
            _equipment(site, x, y, hi-2.75, 15., 29., 2.25, horizontal=False)
            for v in (-21., 21.):
                _equipment(site, x, y+v, hi-2.75, 22., 8., 1.75)


def _telus(site):
    # The office, north service strip and shorter east and rear volumes are
    # one city record with the arena. Stop before its adjoining low galleries.
    plan = [(469.75, 11.75), (548.5, 11.75), (548.5, 28.), (559., 28.),
            (559., 61.), (541., 61.), (541., 66.5), (475., 66.5),
            (475., 22.), (469.75, 22.)]
    site.panes(plan, 0, 13, 1, 'lobby', CHARCOAL)
    _entrance(site, 500, 66.5, 27., top=8.6)
    for x in np.arange(477., 541., 6.):
        site.box(x, 66.5, 0, .65, 1., 13., SILVER)
    ring = _rect(508., 45.25, 65., 40.)
    site.walls(ring, 13., 123., 27, 'telus')
    site.walls(ring, 123., 134., 2, 'crown')
    site.deck(508., 45.25, 132., 65., 40., _membrane(65., 40.))
    for u, v, w, d, top in ((508.5, 19.25, 46., 12., 132.),
                             (482.5, 19.25, 6., 12., 126.),
                             (540., 19.25, 17., 12., 128.),
                             (549.5, 45., 18., 31., 122.)):
        site.panes(_rect(u, v, w, d), 13., top, 28, 'telus')
        site.box(u, v, top, w*.86, d*.75, .35, SEAM, MOSS)
    # Strengthen the light vertical edge fins on the exposed corner.
    for x in (475.5, 477., 539., 540.5):
        site.box(x, 65.3, 13., .42, .9, 121., SILVER)
    for z in np.arange(15., 123., 12.):
        site.box(508., 65.35, z, 65., .4, .28, SILVER)
    for x in (487., 529.):
        site.box(x, 45., 132., 15., 31., .35, STONE, MOSS)
        _equipment(site, x, 50., 132.35, 7., 16., 1., horizontal=False)
    _equipment(site, 508., 43., 132., 19., 23., 1.5)


def _swoop(site):
    """Folded glass canopy along Bremner and York with a timber soffit."""
    for across in (True, False):
        count = 19 if across else 9
        def point(i, inset, dz):
            z = 10.8-3.8*math.sin(i*math.pi/count)+dz
            return (430.-i*4.25, 99.+inset, z) if across else (430.-inset, 106.+i*5., z)
        for i in range(count):
            left, right = (i+1, i) if across else (i, i+1)
            site.quad(point(left, 0, 0), point(right, 0, 0), point(left, 7., 0), CLEAR)
            site.quad(point(left, 0, -.6), point(left, 7., -.6), point(right, 0, -.6), WOOD)
            site.quad(point(left, 0, -.6), point(right, 0, -.6), point(left, 0, 0), PORCELAIN)
            site.quad(point(left, 0, .04), point(right, 0, .04), point(left, .21, .04), LAMP)
            x, y, z = point(i, 3.5, .03)
            site.box(x, y, z, .25 if across else 7., 7. if across else .25, .21, SILVER)


def _york(site):
    # Forty-foot wraparound lobby, marble piers and inset door sets.
    site.panes(_rect(389., 125., 72., 41.), 0, 11.38, 1, 'lobby')
    for x in np.arange(356., 426., 7.):
        site.box(x, 104.4, 0, .8, 1., 12., PORCELAIN)
    for v in np.arange(107., 146., 6.):
        site.box(425., v, 0, 1., .65, 12., PORCELAIN)
    for u in (378., 406.):
        site.box(u, 104., 0, 11., 1., 5., CHARCOAL, WOOD)
        for j in range(4):
            site.box(u+2.5*j-3.75, 103.5, 0, 2., .4, 4., GLASS, LAMP)
    _swoop(site)
    site.box(390., 127.5, 11.38, 81., 49., .62, PORCELAIN, MOSS)
    site.deck(390., 127.5, 11.38, 81., 49., WOOD, underside=True)
    _garden(site, 391., 147.5, 12., 71., 7.5, 11)
    for x in (352., 428.):
        for y in np.arange(111., 144., 6.):
            _plant(site, x, y, 12., .86)
    # The last eleven floors shift north and east beyond the main wall.
    for x, y, w, lo, hi, n in ((389.75, 125., 66.5, 12., 102., 20),
                               (392.25, 123., 68.5, 102., 149., 11)):
        site.panes(_rect(x, y, w, 35.5), lo, hi, n, 'york', SEAM)
        site.deck(x, y, lo, w, 35.5, SILVER, underside=True)
        for i in (-1, 1):
            for j in (-1, 1):
                site.box(x+i*(w/2-.18), y+j*17.75, lo, .54, .55, hi-lo, SILVER)
    site.walls(_rect(392.25, 123., 68.5, 35.5), 149., 157., 2, 'crown')
    site.deck(392.25, 123., 153., 68.5, 35.5, _membrane(68.5, 35.5))
    _equipment(site, 392., 123., 153., 33., 18., 2.5, lamps=True)
    for v in (111., 135.):
        for u in range(381, 405, 5):
            site.box(u, v, 153., 4., 3.5, .85, SEAM, CLEAR)
    for x in (368., 416.):
        _equipment(site, x, 123., 153., 10., 21., 1.5, horizontal=False)


def _balconies(site, ring, lo, hi, floors, visible, depth, rail):
    """Project selected stacks beyond the windows, including the underside."""
    edges = np.roll(ring, -1, axis=0)-ring
    normals = edges[:, ::-1]*[1., -1.]/np.linalg.norm(edges, axis=1)[:, None]
    for i in visible:
        j = (i+1) % len(ring)
        p, q = ring[i], ring[j]
        n = normals[i]*depth
        # Mitre adjoining guards to a common corner rather than leaving a
        # vertical crack between the projecting segments of a curved wall.
        a = p+(normals[i]+normals[i-1])*.5*depth if (i-1) % len(ring) in visible else p+n
        b = q+(normals[i]+normals[j])*.5*depth if j in visible else q+n
        for z in np.linspace(lo, hi, floors, endpoint=False):
            site.quad((*(p+n), z), (*(q+n), z), (*p, z), SILVER)
            site.wall(a, b, z, z+.38, PORCELAIN)
            site.wall(a, b, z+.38, z+1.16, rail)
            if (i-1) % len(ring) not in visible:
                site.wall(p, a, z, z+1.16, rail)
            if j not in visible:
                site.wall(b, q, z, z+1.16, rail)


def _ice_screen(site, u, v, z, west):
    """The perforations pass through the white crown down to an open terrace."""
    model = Model(76, 86, 12, .5)
    x, y, a = model.x, model.y, model.cells
    cap = model.colour(0xd5dedc, 0x617793)
    rail = model.colour(*SEAM)
    led = model.colour(*ICE_LIGHT)
    outline = (abs((x+.12*y)/16.5)**2.75 + abs(y/19.5)**2.75) < 1.
    # The paired decks have mirrored apertures above the mechanical level.
    for cx, cy, r in ((-7, -11, 3.3), (4.5, -10, 4.6), (-4., .5, 5.45),
                      (8., 1., 3.2), (-7, 11, 3.45), (4., 10., 4.3)):
        cx = -cx if west else cx
        rr = np.hypot(x-cx, y-cy)
        outline &= rr > r
    a[9:, outline] = cap
    for s in (-1, 1):
        for dy in (-6.5, 6.5):
            post = (abs(x-s*10.) < .5) & (abs(y-dy) < .5)
            a[:9, post] = rail
            a[8, post] = led
    model.emit(site.mesh, site.placement, C*u+S*v, -S*u+C*v, z-6., underside=True)


def _ice(site):
    # Keep the central court open under an elevated planted deck. The hole
    # admits light between the office garden and both residential lobbies.
    for u, v, w, d in ((384., 155.25, 78., 6.5), (352., 174., 11., 31.),
                       (407., 176., 41., 35.), (382., 201., 69., 17.),
                       (366., 215., 37., 15.)):
        site.box(u, v, 10.76, w, d, 1.24, PORCELAIN, MOSS)
        site.deck(u, v, 10.76, w, d, WOOD, underside=True)
    for u, v in ((353., 159.), (353., 182.), (373., 196.), (406., 201.),
                 (421., 164.), (395., 157.)):
        site.box(u, v, 0, 1.25, 1.25, 10.76, PORCELAIN)
        site.box(u, v, 9.5, 1.94, 1.94, .35, LAMP)
    site.box(372., 175., 0, 26., 31., .2, STONE)
    for y in (165., 173., 181.):
        for x in (363., 381.):
            site.box(x, y, .2, 4.8, 4.8, .62, STONE, MOSS)
            _plant(site, x, y, .82, 1.55)
    for west, ident, x, y, top, floors in (
            (True, 229484421, 365.25, 211.25, 196., 53),
            (False, 229484420, 410., 181.5, 228., 63)):
        ring = _outline(ident)
        site.panes(ring, 0., 12., 2, 'lobby', MOSS)
        site.panes(ring, 12., top, floors, 'ice')
        # Broken white balcony stacks follow the actual curved plates.
        selected = [i for i, (p, q) in enumerate(zip(ring, np.roll(ring, -1, axis=0)))
                    if (p[1]+q[1])/2 > y+5.5 or (p[0]+q[0])/2 < x-10.]
        _balconies(site, ring, 12., top, floors, selected, 1.15, CLEAR)
        _equipment(site, x, y, top, 11., 14., 4., horizontal=False, lamps=True)
        site.box(x, y, top, 20., 15., .75, SEAM, ROOF)
        _ice_screen(site, x, y, top+6., west)


def _infinity(site):
    # The curved 35-storey plates face the shorter bars across the courtyards.
    # Grand Trunk Crescent separates the northern and southern pairs.
    for u, v, w, d, top in ((290., 115., 76., 23., 14.),
                             (263.5, 149., 22., 45., 14.),
                             (317., 148., 18., 40., 14.),
                             (291.5, 203., 75., 20., 12.),
                             (265., 233., 21., 44., 12.),
                             (317., 226., 22., 29., 12.)):
        site.panes(_rect(u, v, w, d), 0., top, 3, 'lobby', STONE)
    for u, v, w, side in ((285., 103.5, 14., -1), (286., 193., 15., -1),
                           (286., 126.5, 13., 1)):
        _entrance(site, u, v, w, side=side)

    # Retail returns under the grey-green balconies. Keep the projecting
    # shop band off Bremner and the raised planter clear of Lower Simcoe.
    for x in np.arange(256.,325.,6.82):
        site.box(x,102.91,.25,6.66,1.32,4.91,CHARCOAL)
        site.box(x,102.16,.37,6.41,.31,3.46,(0x354e5b,0x937956))
        site.box(x-3.22,102.31,.15,.63,1.92,5.4,STONE)
        site.box(x,101.87,3.83,6.24,.46,.97,CHARCOAL)
    for y in np.arange(108.,167.,6.72):
        site.box(252.02,y,.36,1.27,6.62,4.62,CHARCOAL)
        site.box(251.23,y,.31,.38,6.29,3.46,(0x415c64,0x88705a))
        site.box(251.34,y+3.17,.21,1.92,.63,5.38,STONE)
    for z,h,ink in ((5.16,1.12,STONE),(6.3,.78,CLEAR),(7.1,.23,SEAM)):
        site.box(290.,102.34,z,76.2,2.94,h,ink)
        site.box(251.73,137.4,z,2.37,65.65,h,ink)
        for a in np.linspace(0.,math.pi/2,10):
            site.box(252.19-1.79*math.cos(a),104.15-2.87*math.sin(a),
                     z,1.16,1.08,h,ink)
    _garden(site, 285., 115., 14., 17., 15.)
    _garden(site, 285., 203., 12., 17., 14.)
    for ident, u, v, lo, hi, floors, wing in (
            (373849801, 314., 124., 14., 106., 30, False),
            (806645777, 263., 138., 14., 54., 12, True),
            (229484419, 315., 208., 12., 106., 30, False),
            (229484418, 265., 227., 12., 50., 12, True)):
        ring = _outline(ident)
        # Extend the curved bays to ground where they overhang a rectangular base.
        site.panes(ring, 0., lo, 3, 'lobby', STONE)
        site.panes(ring, lo, hi-3., floors, 'simcoe' if wing else 'grand')
        for p, q in zip(ring, np.roll(ring, -1, axis=0)):
            site.wall(p, q, hi-3., hi-2.4, SILVER)
        stacks = [i for i, (p, q) in enumerate(zip(ring, np.roll(ring, -1, axis=0)))
                  if math.dist(p, q) > 3 and ((q[1]-p[1] < 0) != wing)]
        _balconies(site, ring, lo, hi-3., floors, stacks, .95, GLASS)
        # Cut the longer elevations into strips of masonry and glass.
        for p in ring[::2]:
            site.box(*p, lo, .67, .67, hi-lo-2.4, STONE, SILVER)
        _equipment(site, u, v, hi-3., 11., 19., 2.5, horizontal=False)


def _ten(site):
    # The podium tapers west, between the Gardiner and Harbour Street.
    # Keep the north side off the express lanes even through the sharp tip.
    plan = [(339., 298.), (432.5, 266.), (435., 267.), (435., 302.),
            (344., 299.)]
    site.panes(plan, 0., 20., 6, 'ten')
    for k in range(1, 6):
        for p, q in [(plan[0], plan[1]), (plan[3], plan[4])]:
            outward = [0., -.23 if p[0] < q[0] else .23]
            site.wall(np.add(p, outward), np.add(q, outward), k*3.33, k*3.33+.35, SILVER)
    site.box(434., 283., 0., 3., 24., 14., SEAM, SILVER)
    for v in np.arange(272., 295., 2.8):
        site.box(435.5, v, .3, .4, 2.25, 13.25, GLASS, LAMP)
        site.box(435.7, v-1.12, .3, .5, .22, 13.4, SILVER)
    site.box(436.25, 283., 11.8, 3., 25., .7, SEAM, CLEAR)
    site.box(364., 294., 20., 15., 4., .35, STONE, MOSS)
    for x in (359., 365., 371.):
        _plant(site, x, 294., 20.35, .8)
    ring = _outline(301418952)
    site.panes(ring, 20., 213., 61, 'ten')
    # Projecting balconies at the western point have tall glass end screens.
    visible = [i for i, (p, q) in enumerate(zip(ring, np.roll(ring, -1, axis=0)))
               if max(p[0], q[0]) < 400.]
    _balconies(site, ring, 20., 213., 61, visible, 1.15, CLEAR)
    for ident in (1010840935, 1010840936):
        outside = _outline(ident)
        site.panes(outside, 20., 214., 61, 'ten', SILVER)
    # Keep the sloping LED cornice open around the mechanical terrace. Each
    # narrow panel follows its own section of the angled east and west walls.
    for p, q in zip(ring, np.roll(ring, -1, axis=0)):
        width = math.dist(p, q)
        count = math.ceil(width/1.8)
        for i in range(count):
            a, b = p+(q-p)*i/count, p+(q-p)*(i+1)/count
            height = 216.+8.*np.clip((a[0]-382.)/49., 0., 1.)
            site.wall(a, b, 213., height-.45, CLEAR if i % 3 else GLASS)
            site.wall(a, b, height-.45, height, ICE_LIGHT)
            if i % 2 == 0:
                site.box(*a, 213, .26, .26, height-213., ICE_LIGHT)
    _equipment(site, 415., 285., 213., 19., 10., 4., lamps=True)


def add(mesh, placement):
    """Emit one set of street-grid quads and both perforated sky canopies."""
    site = _Site(mesh, placement)
    for use, blocks in (('hotel', (_delta,)),
                        ('office', (_offices, _telus, _york)),
                        ('home', (_ice, _infinity, _ten))):
        for draw in blocks:
            draw(site)
        with facade(mesh, use):
            site.flush()

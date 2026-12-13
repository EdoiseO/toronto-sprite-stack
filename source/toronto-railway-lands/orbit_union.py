"""Front Street details, the train shed and nearby public art in the 3D view.

World units are metres. The station's local origin is the outer edge of its
central steps, with x east along Front Street and y pointing toward the tracks.
See UNION.md for the points, photographs and design approximations.
"""
from math import cos, sin, pi, radians

import numpy as np

from district_ground import local
from district_sites import front_coords

YAW = -16.02
PLAZA = front_coords(584., -95.5 + (2 - 54.5) * 1.36)
# Matching OpenStreetMap public-art points, longitude then latitude.
MONUMENT = local((-79.3807219, 43.6454597))
LEGENDS = local((-79.3797666, 43.6428846))
CONES = local((-79.3800492, 43.6433572))
TEMBO = local((-79.3790631, 43.6478847))
PASTURE = local((-79.3821977, 43.6474036))


def prepare_station(day, night):
    """Retain the headhouse, historical shed wings, platforms and their masks."""
    if day.shape != (31, 109, 264, 4) or night.shape != day.shape:
        raise ValueError("Union Station needs the registered 1.36 m grid")
    day, night = day.copy(), night.copy()
    for volume in (day, night):
        body = volume[:, :, 45:219]
        # Remove only the coarse colonnade, stairs and moat-cover panels.
        body[1:22, 2:15, 45:128] = 0
        for x in (20, 128):
            body[1:9, 3:12, x:x+26] = 0
        for x in (2, 169):
            body[1:7, 13:40, x:x+3] = 0
        body[5, 13:40, 168] = 0
        # Keep the unobstructed overhead volume for the new role-8 glazing.
        body[6:, 46:108, 63:112] = 0
    return day, night


# Adjacent daylight and night swatches keep the carved stone, lit reveals
# and steel readable after quantization into the city-wide texture palette.
COLOURS = {
    'limestone': ('c7b8a2', '845d39'), 'light': ('ddccb0', '9a714b'),
    'ledge': ('ae9d88', '544639'), 'dark': ('675e5b', '302d32'),
    'shadow': ('887769', '392d29'), 'reveal': ('524940', '262329'),
    'wash': ('d6c8b1', 'd7a85f'), 'carve': ('634f41', '473323'),
    'lobby': ('766e61', 'fac78c'), 'window': ('526370', '264661'),
    'glow': ('99b8be', 'ffe7a4'), 'chalk': ('e1e1d8', 'd7dad4'),
    'rail': ('425965', '25323e'), 'edge': ('97a6a7', '455261'),
    'metal': ('66838b', '344756'), 'bright': ('b4cacc', '7799aa'),
    'reflection': ('90bdce', '527e95'), 'pane': ('6f9cad', '335268'),
    'shimmer': ('aac5ca', 'a4c4c1'), 'glass': ('507a8d', '273e50'),
    'copper': ('548381', '255453'), 'slate': ('79848b', '333b48'),
    'slab': ('b6ada1', '443f42'), 'paver': ('ccc6b8', '5d544f'),
    'granite': ('837c78', '3a383b'), 'amber': ('ead4a1', 'ffc774'),
    'verdigris': ('518b80', '4e968e'), 'bronze': ('654d3d', '745039'),
    'sunlit': ('a47851', 'd39962'), 'oxide': ('914433', '703625'),
    'iron': ('554544', '342b2c'), 'lawn': ('719155', '29483c'),
    'turf': ('7a9a5c', '335245'), 'water': ('5b8b94', '355865'),
    'white': ('fff5d6', 'fff0bd'), 'red': ('ba3f3d', 'fb4845'),
    'mortar': ('96999c', '343947'), 'zinc': ('7c858d', '222c3e'),
    'pitched': ('617280', '1e2b3c'), 'rib': ('a9aeb3', '4d5a71'),
    'frame': ('9cafaf', '64451f'), 'pool': ('83bcc5', '74bacf'),
    'patina': ('7d6353', '996842'), 'gilt': ('906943', 'c8894c'),
}
PALETTE = np.array([[list(bytes.fromhex(value)) for value in pair]
                    for pair in COLOURS.values()], np.uint8)
SWATCH = {name:i for i, name in enumerate(COLOURS)}


class Details:
    """Batch planar trim at the exporter's 1/8 m precision, in one local frame."""
    def __init__(self, origin, yaw=YAW):
        self.origin = (*origin, 0)
        c, s = cos(radians(yaw)), sin(radians(yaw))
        self.axes = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.]])
        self.xyz, self.sizes, self.inks = [], [], []

    def face(self, corner, u, v, ink):
        self.xyz.append([corner, np.add(corner, u), np.add(corner, v)])
        if isinstance(ink, str):
            self.inks.append([SWATCH[ink]])
            self.sizes.append((1, 1))
        else:
            self.inks.append(ink.ravel())
            self.sizes.append(ink.shape[::-1])

    def box(self, x, y, z, w, d, h, ink, cap=None):
        """Base centre, with optional lighter stone along the top."""
        x, y = x-w/2, y-d/2
        zup = (0, 0, h)
        self.face((x, y, z), (w, 0, 0), zup, ink)
        self.face((x+w, y, z), (0, d, 0), zup, ink)
        self.face((x+w, y+d, z), (-w, 0, 0), zup, ink)
        self.face((x, y+d, z), (0, -d, 0), zup, ink)
        self.face((x, y, z+h), (w, 0, 0), (0, d, 0), cap if cap is not None else ink)

    def emit(self, mesh, role=1):
        w, h = np.array(self.sizes).T
        pixels = PALETTE[np.concatenate(self.inks)]
        start = mesh.atlas((pixels[:, 0], pixels[:, 1]))
        mesh.append(self.xyz @ self.axes + self.origin, w, h,
                    start+np.cumsum(w*h)-w*h, role)


def _pavers(rows, columns):
    j, i = np.indices((rows, columns))
    return np.where((i%16 == 0) | (j%10 == 0), SWATCH['slab'],
                    np.where((i*7+j*13)%19 < 6, SWATCH['slab'], SWATCH['paver']))


# Five-row cuts in the limestone. Read left to right from the north.
GLYPHS = {
    'A': (2, 5, 7, 5, 5), 'C': (7, 4, 4, 4, 7), 'D': (6, 5, 5, 5, 6),
    'F': (7, 4, 6, 4, 4), 'G': (7, 4, 5, 5, 7), 'I': (7, 2, 2, 2, 7),
    'K': (5, 5, 6, 5, 5), 'L': (4, 4, 4, 4, 7), 'N': (9, 13, 11, 9, 9),
    'O': (7, 5, 5, 5, 7), 'P': (7, 5, 7, 4, 4), 'R': (6, 5, 6, 5, 5),
    'S': (7, 4, 7, 1, 7), 'T': (7, 2, 2, 2, 2), 'U': (5, 5, 5, 5, 7),
    'W': (17, 17, 21, 21, 10), 'Y': (5, 5, 2, 2, 2), ' ': (0,)*5,
}


def _inscription(words):
    letters = []
    for ch in words:
        values = np.array(GLYPHS[ch])[:, None]
        width = 5 if ch == 'W' else 4 if ch == 'N' else 3
        letters.append((values >> np.arange(width-1, -1, -1)) & 1)
        letters.append(np.zeros((5, 1), dtype=int))
    return np.where(np.hstack(letters), SWATCH['carve'], SWATCH['light'])


def _portico(a):
    # The historic sill is 4 coarse cells above the drive. Preserve it
    # behind the long low flight of steps and between the three bridges.
    a.box(0, -4.6, 0., 226., 10., 1.38, 'granite', _pavers(10, 160))
    a.box(0, 11.15, 1.36, 110., 7.7, 4.08, 'shadow', 'limestone')
    for i in range(13):
        a.box(0, .3+i*.56, 1.36, 108., .6, (i+1)*4.08/13, 'ledge', 'light')
    for x in (-53.6, -32., -9., 9., 32., 53.6):
        for k in range(4):
            a.box(x, 1.+1.8*k, 2.05+.985*k, .32, .32, 1.04, 'rail')
        a.face((x-.15, .3, 2.7), (.3, 0, 0), (0, 7.25, 4.), 'rail')

    # Recess the pilasters, paired bronze doors and arched fanlights in the
    # shade behind the limestone columns. The arches are texture cutouts.
    a.box(0, 16.2, 5.44, 111., 2.9, 19.1, 'shadow')
    for k in range(11):
        j, i = np.indices((40, 19))
        arch = ((i-9)**2+(j-26)**2 <= 81) | (j < 26)
        lit = (j > 18) | (k in (1, 5, 9))
        pane = np.where(lit, SWATCH['lobby'], SWATCH['window'])
        pane[(i%5 == 4)|(j%8 == 2)|(i == 0)|(i == 18)] = SWATCH['reveal']
        a.face((k*9.6-51.8, 14.55, 5.45), (7.6, 0, 0), (0, 0, 17.4),
               np.where(arch, pane, SWATCH['limestone']))
    for x in np.linspace(-51., 51., 22):
        a.box(x, 10.25, 5.44, 3.15, 3.15, .8, 'ledge', 'light')
        # Faceted, shaded shafts with separate bases, neckings and abaci.
        for k in range(10):
            t, s = 2*pi*k/10, 2*pi*(k+1)/10
            u, v = 1.15*cos(t), 1.15*sin(t)
            tones = ('limestone', 'wash', 'light', 'limestone', 'wash')
            ink = np.full((22, 1), SWATCH[tones[k%5]])
            ink[::6] = SWATCH['ledge']
            a.face((x+u, 10.25+v, 6.24), (1.15*cos(s)-u, 1.15*sin(s)-v, 0),
                   (0, 0, 16.75), ink)
        a.box(x, 10.25, 22.9, 2.62, 2.62, .55, 'ledge')
        a.box(x, 10.25, 23.45, 3.46, 3.46, 1.03, 'light')
    a.box(0, 13.6, 24.48, 110., 13.8, .8, 'ledge')
    a.box(0, 13.6, 25.28, 109.4, 14.25, 3.75, 'light')
    for x, w, word, h in ((0, 28, 'UNION STATION', 2.85),
                       (35, 31, 'CANADIAN PACIFIC RAILWAY', 1.75),
                       (-35, 29, 'GRAND TRUNK RAILWAY', 1.75)):
        a.face((x+w/2, 6.29, 27.1+h/2), (-w, 0, 0), (0, 0, -h), _inscription(word))
    a.box(0, 13.5, 29., 112., 14.5, .95, 'limestone', 'limestone')
    _roof_details(a)
    for x in (-55., 55.):
        a.box(x, 13.3, 29.92, .68, 13.96, .56, 'ledge')
    for x in range(-52, 53, 4):
        a.box(x, 6.58, 28.82, .9, .45, .35, 'light')
    # Copper flashing, capstones and glazed rooflight ridges on the Hall.
    a.box(0, 35.25, 40.8, 77., 5.4, .5, 'rail', 'zinc')
    for slope in (-1, 1):
        j, i = np.indices((8, 154))
        panel = np.where((i%5 == 0)|(j%7 == 0), SWATCH['frame'], SWATCH['glass'])
        panel[(j==2)&(i%5!=0)] = SWATCH['shimmer']
        a.face((-38.5, 35.25+slope*2.7, 41.3 if slope<0 else 42.3),
               (77., 0, 0), (0, 2.7, -slope), panel)
    for x in (-38.5, 38.5):
        a.box(x, 35.25, 41.3, .42, 5.4, .75, 'edge')


def _roof_details(a):
    # Lead flashings and dark sheet-metal bays keep the long cornice
    # distinct from the engraved limestone band below it.
    j, i = np.indices((22, 272))
    top = np.where((i%6 == 0)|(j%10 == 0), SWATCH['rib'], SWATCH['zinc'])
    top[(j==0)|(j==21)] = SWATCH['mortar']
    a.face((-55., 7.75, 30.12), (110., 0, 0), (0, 9., 0), top)
    for sign in (-1, 1):
        x = sign*72.
        a.box(x, 35., 28.57, 29., 33.5, .4, 'pitched', 'zinc')
        for k in (-14., 14.):
            a.box(x+k, 35., 28.95, .48, 33.5, .5, 'mortar')
        for y in (20., 48.):
            a.box(x, y, 28.9, 27.5, .55, .46, 'ledge')
        for i in range(3):
            # Narrow banks of grilles, raised flues and service access.
            a.box(x+6*sign, 26.+i*4., 28.95, 5., 3., 1.1, 'metal', 'rib')
            a.box(x+6*sign, 26.+i*4., 30.03, 4., 2., .18, 'rail')
            a.box(x-4*sign, 32.+i*6., 28.95, 6., 4.75, .64, 'rail', 'glass')
            a.box(x-4*sign, 32.+i*6., 29.59, .5, 4.75, .18, 'metal')
        for k in (-5., 0., 5.):
            a.box(x+k, 45., 28.95, .8, 1., 1.78, 'mortar', 'dark')


def _moats(a):
    """Front, York and Bay Street steel rafters and folded glass panes."""
    for sign in (-1, 1):
        for side in (False, True):
            length = 35.25 if not side else 36.75
            x0, y0 = ((55.95*sign, 6.6) if not side else (112.8*sign, 15.))
            apex = 9.75 if not side else 7.8
            width = 5.4 if not side else 2.65
            # Both side canopies run south. Only the two front panes mirror.
            def frame(p, q, z):
                return (x0+q, y0+p, z) if side else (x0+p*sign, y0+q, z)
            def vector(p, q, z):
                return (q, p, z) if side else (p*sign, q, z)
            for i in range(7):
                p = i*length/7
                a.box(*frame(p, 0, 1.36), .45, .45, apex-1.36, 'rail')
                for slope in (-1, 1):
                    iy, ix = np.indices((12, 12))
                    pane = np.full((12, 12), SWATCH[('pane', 'reflection', 'shimmer')[(i+slope)%3]])
                    pane[(ix == 0)|(iy == 0)|(iy == 11)|(ix == (iy if i%2 else 11-iy))] = SWATCH['rail']
                    u, v = vector(length/7, 0, 0), vector(0, slope*width, -2.25)
                    flip = np.cross(u, v)[2] < 0
                    a.face(frame(p, 0, apex), v if flip else u, u if flip else v, pane.T if flip else pane)
    for sign in (-1, 1):
        # Ground-floor wayfinding along the side entrances inside both moats.
        background = _inscription('UNION')
        signboard = np.pad(background, ((2, 2), (3, 3)), constant_values=SWATCH['light'])
        signboard = np.where(signboard==SWATCH['carve'], SWATCH['glow'], SWATCH['rail'])
        a.box(sign*111.65, 32., 8.1, .56, 9.6, 3.35, 'rail')
        a.face((sign*112.12, 32+sign*4.75, 11.35), (0, -sign*9.5, 0), (0, 0, -3.15), signboard)
    for x in (-99., 99.):
        a.box(x, 1., 1.36, .6, .6, 4.75, 'rail')
        a.box(x, 1., 6., 2.7, .85, 1.8, 'red', 'light')
        a.box(x, 1., 7.8, 1.4, .8, .45, 'red')


def _atrium(a):
    """Deep trusses, alternate open panes and louvres above the platforms."""
    x0, width = -32.64, 66.64
    y0, depth = 59.84, 84.32
    for i in range(9):
        x = x0+i*width/8
        a.box(x, y0+depth/2, 20.7, .52, depth, .8, 'rail', 'bright')
        for j in range(10):
            y = y0+j*depth/10
            if i in (0, 8):
                a.box(x, y, 10.25, .55, .55, 10.5, 'edge')
                for z in (14.85, 16.35, 17.85, 19.35):
                    a.box(x, y+depth/20, z, .65, depth/10, .45, 'pane')
            if i == 8:
                continue
            # Narrow opaque faces reflect the sky. Gaps let the lit tracks
            # and moving trains read through the roof even on a phone.
            dx, dy = width/8, depth/10
            ink = ('glass', 'pane', 'shimmer', 'pane', 'reflection')[(i+2*j)%5]
            a.face((x, y, 21.), (dx, 0, 0), (0, 2.65, 0), ink)
            a.face((x, y+dy-1.7, 21.), (dx, 0, 0), (0, 1.7, 0), ink)
            a.face((x, y+2.65, 21.), (1.55, 0, 0), (0, dy-4.35, 0), 'glass')
            a.face((x+dx-1.65, y+2.65, 21.), (1.65, 0, 0), (0, dy-4.35, 0), ink)
            a.face((x+dx*.5-.14, y, 21.15), (.28, 0, 0), (0, dy, 0), 'edge')
            a.face((x, y+dy*.5-.14, 21.15), (dx, 0, 0), (0, .28, 0), 'metal')
            a.face((x, y, 15.3), (.38, 0, 0), (0, dy, 5.45), 'edge')
            if i%2:
                a.box(x+.42, y+dy/2, 18.2, .6, dy, .58, 'rail', 'glow')
            a.face((x, y, 20.75), (.38, 0, 0), (0, dy, -5.45), 'edge')
    for j in range(11):
        y = y0+j*depth/10
        a.box(.68, y, 20.7, width+.6, .55, .9, 'rail', 'bright')
        if j in (0, 10):
            for i in range(9):
                x = x0+i*width/8
                a.box(x, y, 10.25, .55, .55, 10.5, 'metal')
            for z in (13., 14.5, 16., 17.5, 19.):
                a.box(.68, y, z, width, .6, .54, 'glass', 'reflection')
        elif j%2:
            a.box(.68, y, 15., width, .6, .62, 'metal', 'glow')
    for x in (x0, x0+width):
        a.box(x, y0+depth/2, 12.8, .8, depth, .64, 'metal', 'glow')
    # Individual tie straps stop on either side of each existing smoke slot.
    for sign in (-1, 1):
        for i in range(10):
            x = sign*(41+12*i)
            for j in range(6):
                y = y0+13.6*j
                for start, dy, dz in ((0, 4.08, 3.48), (9.52, 4.08, -3.48)):
                    z = 13.75 if start == 0 else 17.23
                    a.face((x, y+start, z), (.52, 0, 0), (0, dy, dz), 'edge')


def _volume(mesh, placement, origin, shape, unit, painter, *, bottom=0, yaw=YAW):
    """Small public artworks use the same merged, indexed voxel faces as towers."""
    p = np.full(shape, -1, np.int16)
    painter(p)
    day, night = (np.zeros((*shape, 4), np.uint8) for _ in range(2))
    for i, volume in enumerate((day, night)):
        volume[p>=0, :3] = PALETTE[p[p>=0], i]
        volume[p>=0, 3] = 255
    mesh.voxel(day, night, placement(*origin, bottom, yaw, unit), 1, underside=True)


def _globe(p):
    """A raised-arm silhouette inside open bronze meridians, over a granite plinth."""
    p[:2, 3:21, 3:21] = SWATCH['granite']
    p[2:6, 5:19, 5:19] = SWATCH['dark']
    p[6:8, 4:20, 4:20] = SWATCH['granite']
    p[3:5, 4, 8:16] = SWATCH['sunlit']
    z, y, x = np.indices(p.shape) - np.array([18, 12, 12])[:, None, None, None]
    r = np.sqrt(x*x+y*y+z*z)
    meridians = (np.abs(x)<=.5) | (np.abs(y)<=.5) | (np.abs(x-y)<=.5)
    p[(r>=9.5)&(r<10.5)&(meridians | (z==0))] = SWATCH['verdigris']
    p[8:15, 11:14, 11:12] = p[8:15, 11:14, 13:14] = SWATCH['bronze']
    p[14:20, 11:14, 10:15] = SWATCH['bronze']
    p[20:23, 11:14, 11:14] = SWATCH['sunlit']
    for i in range(5):
        p[18+i:20+i, 11:14, 9-i] = p[18+i:20+i, 11:14, 15+i] = SWATCH['bronze']
    for x in (6, 16):
        p[25:27, 11:13, x:x+2] = SWATCH['sunlit']
        p[26, 10:14, x] = SWATCH['patina']


def _cones(p):
    """Three flaring, perforated steel forms with a warm pin-light pattern."""
    z, y, x = np.indices(p.shape)
    for cx, cy, h, slope in ((11, 11, 50, -.09), (24, 24, 57, .08), (35, 10, 46, .08)):
        radius = np.hypot(x-cx-z*slope, y-cy)
        outer = 2.5+z*.11
        shell = (z<h)&(radius<=outer)&(radius>outer-1.35)
        p[shell] = SWATCH['oxide']
        p[shell & ((x*7+y*3+z*5)%19 < 3)] = SWATCH['amber']
        p[shell & ((z==0)|(z==h-1))] = SWATCH['iron']
        p[(z<2)&(radius<3.5)] = SWATCH['granite']


def _bench(p):
    """Fourteen tiny non-portrait, seated and standing bronzes by the players' bench."""
    p[:2, 3:97, 2:36] = SWATCH['granite']
    p[2:6, 9:91, 13:23] = SWATCH['dark']
    p[6:7, 8:92, 12:24] = SWATCH['slab']
    for i in range(14):
        y, x = 9+6*i, 11 if i%2 else 25
        seated = i%2 and i not in (1, 9)
        waist = 8 if seated else 11
        for off in (-2, 1):
            p[2:waist, y+off:y+off+2, x-1:x+1] = SWATCH['bronze']
            p[2:4, y+off:y+off+2, x-3:x+1] = SWATCH['iron']
        if seated:
            p[waist-1:waist+1, y-2:y+3, x:x+5] = SWATCH['bronze']
        else:
            p[waist-1:waist+1, y-2:y+3, x-1:x+2] = SWATCH['bronze']
        lean = (0, -1, 1, 0, 1)[i%5]
        torso = (x+2 if seated else x)+lean
        p[waist:waist+6, y-2:y+3, torso-1:torso+2] = SWATCH['bronze']
        p[waist+6:waist+9, y-1:y+2, torso-2:torso+1] = SWATCH['patina']
        p[waist+7:waist+9, y-1:y+2, torso-2:torso+1] = SWATCH['sunlit']
        p[waist+3:waist+5, y-2:y+3, torso-3:torso] = SWATCH['gilt']
        p[waist+1, y-2:y+3, torso-1] = SWATCH['sunlit']
        elbow = waist+1+i%4
        p[elbow:waist+5, y-2, torso-4:torso-1] = SWATCH['patina']
        if i%3 != 1:
            # Diagonal stick shaft terminating at the blade on the plinth.
            for z in range(3, elbow+5):
                reach = torso-5+(z*2)//elbow
                p[z, y-2, reach:reach+2] = SWATCH['bronze']
            p[2, y-2:y+2, torso-5] = SWATCH['gilt']


def _elephants(p):
    """A bronze family, the smaller calves close to the mother's trunk."""
    z, y, x = np.indices(p.shape)
    def body(u, v, size):
        a, b, c = (x-u)/size, (y-v)/size, z/size
        p[(a/7.8)**2 + (b/3.85)**2 + ((c-9)/5.4)**2 <= 1] = SWATCH['bronze']
        p[((a+6)/4.4)**2+(b/3.9)**2+((c-10)/4.1)**2 <= 1] = SWATCH['bronze']
        for sign in (-1, 1):
            p[((a+5)/3.4)**2+((b-sign*3.2)/1.4)**2+((c-10)/4.9)**2 <= 1] = SWATCH['sunlit']
            for l in (-4, 4):
                p[((a-l)**2+(b-sign*2.1)**2<1.7**2)&(c<8)] = SWATCH['bronze']
        p[(np.abs(b)<1.25)&(np.abs(a+11-c*.19)<1.25)&(c>1.)&(c<10)] = SWATCH['bronze']
        if size==1:
            p[(np.abs(np.abs(b)-2.)<.5)&(a<-8)&(a>-12)&(c==7)] = SWATCH['light']
    body(13, 16, 1.)
    body(28, 9, .66)
    body(41, 19, .54)


def _cattle(p):
    # Resting cattle face different points of the lawn. The modelled legs
    # fold back along one flank and the ears sit above the broad muzzle.
    z, y, x = np.indices((9, 17, 17))
    back = ((x-8)/6.5)**2+((y-8)/3.3)**2+((z-2)/3.5)**2 <= 1.
    herd = ((13, 11, 1), (31, 28, 2), (27, 54, 3), (60, 22, 0),
            (59, 48, 2), (89, 52, 3), (94, 21, 2))
    for i, (v, u, turn) in enumerate(herd):
        cow = np.full(z.shape, -1, np.int16)
        coat = SWATCH[('bronze', 'patina', 'gilt')[i%3]]
        cow[back] = coat
        cow[0:2, 5:7, 2:13] = SWATCH['iron']
        cow[2:7, 7:10, 3:6] = coat
        cow[4:8, 7:11, 2:5] = SWATCH['sunlit']
        cow[4:6, 9:12, 1:3] = SWATCH['bronze']
        cow[7, 6:12, 3] = SWATCH['dark']
        cow[8, (6, 11), 3] = SWATCH['sunlit']
        cow[1:4, 10:12, 13:15] = SWATCH['iron']
        p[:, v-8:v+9, u-8:u+9] = np.rot90(cow, turn, axes=(1, 2))


def _pool(p):
    """The existing ground map locates the Commerce Court fountain bowl."""
    y, x = np.indices(p.shape[1:]) - 20
    radius = np.hypot(x, y)
    p[0, radius<=20] = SWATCH['granite']
    p[1, radius<=19] = SWATCH['water']
    p[1, (radius<=20)&(radius>18)] = SWATCH['slab']
    p[1, (radius<17)&(radius>16)] = SWATCH['pool']
    p[2, (radius<=19.5)&(radius>18.5)] = SWATCH['granite']


def _art(mesh, placement):
    _volume(mesh, placement, MONUMENT, (31, 24, 24), .25, _globe, bottom=1.38)
    for origin, dims, shape, pitch, painter in (
            (CONES, (12, 11), (59, 38, 50), .25, _cones),
            (LEGENDS, (6.5, 17), (21, 100, 38), .16, _bench),
            (TEMBO, (9., 16.), (17, 30, 50), .25, _elephants),
            (PASTURE, (18.5, 36.), (9, 108, 66), .25, _cattle)):
        ground = Details(origin)
        cap = _pavers(16, 24)
        if origin == PASTURE:
            lawn = np.where(cap==SWATCH['paver'], SWATCH['turf'], SWATCH['lawn'])
            cap = np.pad(lawn, 1, constant_values=SWATCH['granite'])
            # The two greens are separated by a strip of granite paving.
            lawn2 = Details((429.99, -533.75))
            lawn2.box(0, 0, 0, 27.75, 35., .25, 'granite', cap)
            lawn2.emit(mesh)
            for x in (-8.7, 8.7):
                for y in (-11., 0., 11.):
                    ground.box(x, y, .25, .7, 4.8, .6, 'iron', 'slab')
        ground.box(0, 0, 0, *dims, .25, 'granite', cap)
        for x in (-dims[0]/2+.45, dims[0]/2-.45):
            for y in (-dims[1]/2+.5, dims[1]/2-.5):
                ground.box(x, y, .25, .6, .6, .44, 'rail', 'glow')
        ground.emit(mesh)
        _volume(mesh, placement, origin, shape, pitch, painter, bottom=.25,
                yaw=YAW+90 if origin == TEMBO else YAW)
    _volume(mesh, placement, (661.44, -605.36), (3, 41, 41), .5, _pool)


def add_union(mesh, placement):
    front, shed = Details(PLAZA), Details(PLAZA)
    _portico(front)
    _moats(front)
    _atrium(shed)
    front.emit(mesh)
    shed.emit(mesh, role=8)
    _art(mesh, placement)

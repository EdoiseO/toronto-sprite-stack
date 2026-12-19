"""The Front Street curve and the Brookfield Place heritage arcade.

Street coordinates are metres turned by −16° around the tower. See
FRONT-EAST.md for provenance, site boundaries and intentional reductions.
"""
import math

import numpy as np

from orbit_materials import facade

from orbit_north import Detail, FASCIA, FRAME, SILVER, IRON, GLASS, ROOF, LAMP, RED
from orbit_roofs import local


DOMINION = 'Dominion Public Building'
BROOKFIELD = ('Brookfield Place', 'Survey block 448345', 'Survey block 461271')
PLAZA = 'Royal Bank Plaza south / Royal Bank Plaza north'
LIMESTONE = (0xcbbba6, 0x473e43)
LEDGE = (0xebe1ce, 0x584f52)
COURSE = (0xaa9680, 0x352f39)
BRASS = (0x8e663d, 0x584039)
BRONZE = (0x5b4842, 0x282333)
STEEL = (0xe2e8e7, 0x435675)
SKY = (0x78a4b5, 0x285476)


def reserve(name, heights, x, y):
    """The Bay Wellington tower, Canada Trust crown and 58 m offices stay."""
    if name not in (DOMINION, 'Survey block 461281', PLAZA, *BROOKFIELD):
        return heights
    u, v = local(x, y, 0, 0)
    if name == PLAZA:
        mask = (u > 628) & (u < 712) & (v > -323) & (v < -203)
    elif name in (DOMINION, 'Survey block 461281'):
        mask = (u > 735) & (u < 912) & (v > -200) & (v < -127) & (heights == 32)
    else:
        street = (u > 729) & (u < 863) & (v > -298) & (v < -278)
        wing = (u > 796) & (u < 863) & (v >= -278) & (v < -272.75)
        square = (u > 860) & (u < 897) & (v > -298) & (v < -261)
        bank = (u > 880) & (u < 913) & (v >= -264.5) & (v < -238)
        mask = (((street | wing | square) & ((heights == 26) | (heights == 24))) |
                (bank & (heights <= 24)))
    return np.where(mask, 0, heights)


def _texture(colour, h, w):
    pixels = np.empty((h, w, 2), np.uint32)
    pixels[:] = colour
    return pixels


def _lettering(name):
    # Original block capitals for the two shallow carved name bands.
    glyphs = {' ': 0, 'A': 0x2bed, 'B': 0x6bae, 'C': 0x7927, 'D': 0x6b6e,
              'E': 0x79a7, 'F': 0x79a4, 'G': 0x796f, 'H': 0x5bed, 'I': 0x7497,
              'K': 0x5bad, 'L': 0x4927, 'M': 0x5fed, 'N': 0x5ffd, 'O': 0x7b6f,
              'P': 0x7be4, 'U': 0x5b6f, 'Y': 0x5a92}
    panel = _texture(LIMESTONE, 7, 4*len(name)+1)
    for i, ch in enumerate(reversed(name)):
        # Each surface's along-axis points left when viewed from outside.
        raster = (glyphs[ch] >> np.arange(15).reshape(5, 3)) & 1
        panel[1:6, 4*i+1:4*i+4][raster != 0] = (0x57443a, 0xf3d49b)
    return panel


def _arcade(bays, seed, *, bank=False, rear=False):
    """Channelled stone, two-storey arches and paired upper windows."""
    w, h = (26, 44) if bank else (15, 48)
    y, x = np.indices((h, w*bays))
    bay, f = x//w, (x+.5) % w
    stone = _texture(LIMESTONE, h, w*bays)
    stone[(y % 4 == 0) & (y <= 20)] = COURSE
    stone[(f < 1) | (f > w-1)] = LEDGE
    stone[(y == 2) | (y == h-2)] = COURSE
    if bank:
        r = np.hypot(f-w/2, np.maximum(y-25, 0))
        pane = (r <= 9) & (y > 4)
        stone[(r < 11.5) & (y > 3)] = LEDGE
        stone[(r < 10.5) & (y > 3)] = COURSE
        bar = ((f < 14) & (f > 12)) | (y == 25) | (y == 7)
    elif rear:
        pane = (f >= 3) & (f < w-3) & (y % 8 > 2)
        bar = (f % 4 < 1)
    else:
        r = np.hypot(f-w/2, np.maximum(y-14, 0))
        stone[(r <= 6.55) & (y >= 3)] = LEDGE
        stone[(r <= 5.55) & (y >= 3)] = COURSE
        pane = ((r <= 4.85) & (y >= 4)) | ((y >= 23) & (f > 2) &
                                                  (f < w-2) & ((y-22) % 8 > 1))
        bar = (abs(f-w/2) < .6) | (y == 14) | (y == 7)
        stone[(y >= 20) & (y <= 21)] = LEDGE
    tone = (11*bay + seed*7 + (y//8)*19 + (f > w/2)*3) % 29
    stone[pane] = (0x405567, 0x172436)
    stone[pane & (tone > 12)] = (0x587183, 0x203148)
    stone[pane & bar] = BRONZE
    stone[pane & ~bar & (tone < (17 if bank else 8)), 1] = 0xd3a575
    stone[pane & ~bar & (tone == 21), 1] = 0x859fbd
    return stone


def _cap(d, ring, height, paint):
    """Scan-convert a concave horizontal roof to thin parallel quads."""
    # The mesh stores three snapped corners and reconstructs the fourth.
    # Snap BEFORE slicing in world space so adjacent ribbons share the
    # exact same edge, even on the folded diagonals above the gold glass.
    from orbit_export import PITCH
    basis = d.rotation[:2, :2]
    points = np.rint(np.asarray(ring) @ basis * PITCH) / PITCH
    edges = list(zip(points, np.roll(points, 1, axis=0)))
    left, right = points[:, 0].min(), points[:, 0].max()
    step = 3 / PITCH
    for x in np.arange(left, right, step):
        end = min(right, x+step)
        mid = (x+end)*.5
        crossings = sorted(y0+(y1-y0)*(mid-x0)/(x1-x0)
                           for (x0, y0), (x1, y1) in edges if min(x0, x1) <= mid < max(x0, x1))
        for y0, y1 in zip(crossings[::2], crossings[1::2]):
            if y1-y0 > 1/PITCH:
                a, b, c = np.array([[x, y0], [end, y0], [x, y1]]) @ basis.T
                d.quad((*a, height), (*b, height), (*c, height), paint)


def _axis(a, b):
    tangent = np.subtract(b, a)
    tangent = tangent / np.linalg.norm(tangent)
    return tangent, np.array([tangent[1], -tangent[0]])


def _pier(d, p, width, top):
    """Tapered visual weight with a plinth and a projecting capital."""
    for z0, z1, w, ink in [(0, 1.2, 1.44, COURSE), (1.2, 2.1, 1.24, LEDGE),
                          (2.1, top-1.2, .86, LIMESTONE), (top-1.2, top-.7, 1.1, COURSE),
                          (top-.7, top, 1.42, LEDGE)]:
        d.beam((*p, z0), (*p, z1), width*w, ink)


def _stairs(d, a, b, steps):
    _, front = _axis(a, b)
    for i in range(steps):
        offset = front*((steps-i)*.38)
        z = .105+.21*i
        d.beam((*np.add(a, offset), z), (*np.add(b, offset), z), .42, COURSE, .21)


def _portal(d, a, b, title, bank=False):
    """A recessed bronze entrance behind a freestanding stone portico."""
    p, q = np.array(a), np.array(b)
    along, front = _axis(a, b)
    height = 15.5 if bank else 20.6
    width = math.dist(a, b)
    offset = 1.32 if bank else 2.5
    cap0, cap1 = p+front*offset, q+front*offset
    pier_count = 4 if bank else 6
    for point in np.linspace(cap0+along, cap1-along, pier_count):
        _pier(d, point, 1.04 if bank else 1.36, height)
        if not bank:
            for sign in (-1, 1):
                block = point+along*.82*sign
                d.beam((*block, height-.86), (*block, height-.29), .63, LIMESTONE)
    # Upper entablature and an inset name strip.
    for z, h, w, ink in [(height+.23, .46, 2.8, LEDGE),
                         (height+1.14, 1.37, 2.11, LIMESTONE),
                         (height+1.97, .38, 2.78, LEDGE)]:
        d.beam((*cap0, z), (*cap1, z), w, ink, h)
    p0 = cap0+front*1.23+along*1.2
    p1 = cap1+front*1.23-along*1.2
    d.wall(p0, p1, height+.53, height+1.77, _lettering(title))
    _stairs(d, cap0+along, cap1-along, 5)
    for shift in (-1, 1):
        start = (p+q)*.5+along*shift*(1.65 if bank else 3.1)+front*.28
        door = _texture(BRONZE, 10, 11)
        door[1:9, 1:5] = door[1:9, 6:10] = (0x4d5e65, 0xc89155)
        door[7] = BRASS
        d.wall(start-along*1.19, start+along*1.19, .24, 4.54, door)
    if bank:
        # Two pitched slopes across a filled triangular stone tympanum.
        foot = height+2.15
        for j in range(10):
            inset = along * (j*width/20)
            z = foot+.17+.34*j
            d.beam((*np.add(cap0, inset), z), (*np.subtract(cap1, inset), z),
                   2.05, LIMESTONE, .36)
        apex = (cap0+cap1)*.5
        for point in (cap0, cap1):
            d.beam((*point, foot+.24), (*apex, foot+3.57), 2.8, LEDGE, .42)
        d.beam((*apex, foot+3.5), (*apex, foot+4.3), .92, LEDGE)


# Counter-clockwise in the export's east/south plane. The long wall follows
# the surveyed bend between Bay and Yonge. The central pavilion projects
# over the lower roofs, with two recessed courts behind the street wall.
DOMINION_RING = [
    (738, -166), (738.7, -168.4), (741.5, -170.8), (745, -171.3),
    (752.5, -171.3), (752.5, -169.6), (777, -170.3), (801, -172),
    (805, -172.6), (835.5, -177.3), (841, -178.2), (860, -183.2),
    (886, -192.1), (886, -193.5), (899.5, -198.6), (907, -194.5),
    (907, -180), (905.7, -180), (906.35, -146), (908, -146),
    (908.5, -131.6), (889, -133.5), (843, -139), (802.5, -143.4),
    (771, -147), (739, -146),
]


def dominion(d):
    """1 Front Street West. Stepped Beaux-Arts pavilions facing the curve."""
    ring = DOMINION_RING
    for i, a in enumerate(ring):
        b = ring[(i+1) % len(ring)]
        length = math.dist(a, b)
        along, front = _axis(a, b)
        rear = 20 <= i <= 24
        top = 25 if i in (8, 22) else 21
        bays = max(1, round(length/(4 if rear else 5.85)))
        if i == 8:
            bays = 5
        if i == 18:
            bays = 5
        paint = _arcade(bays, i, rear=rear) if length > 3.7 else LIMESTONE
        d.wall(a, b, 0, top, paint)
        # Parapets of the east and west wings stand above the service roof.
        roof = 23 if top == 21 and not rear else top+.55
        for h, depth, width, ink in [(1, 1.22, .54, COURSE), (9.55, .48, .8, LEDGE),
                                     (top-.35, .72, 1.05, LEDGE)]:
            d.beam((*a, h), (*b, h), width, ink, depth)
        if roof-top > 1:
            d.beam((*a, top+1), (*b, top+1), .72, LIMESTONE, 2)
            d.beam((*a, roof), (*b, roof), .82, LEDGE, .34)
        if not rear and i != 8:
            for j in range(bays):
                p = np.add(a, along*(j+.06)*length/bays+front*.17)
                d.beam((*p, 9.8), (*p, top-.55), .51, LEDGE)
                d.beam((*p, top-1.21), (*p, top-.78), .83, LIMESTONE)
    _cap(d, ring, 21, ROOF)
    _portal(d, ring[8], ring[9], 'DOMINION PUBLIC BUILDING')
    # The axial rear addition is higher than the low wings, with a narrow
    # extension towards the east. Keep the perimeter exactly on the wall.
    centre = [(802.5, -172.2), ring[8], ring[9], (839, -177.7), (841, -168.6),
              (868.4, -169), (869.2, -147), (843, -146.5), ring[22], ring[23]]
    _cap(d, centre, 25, FRAME)
    for i, p in enumerate(centre):
        q = centre[(i+1) % len(centre)]
        if i not in (1, 8):
            d.wall(p, q, 21, 25, COURSE)
        d.beam((*p, 25.1), (*q, 25.1), .56, LEDGE)
    # Bronze secondary entrances face both ends of Front Street.
    for i in (3, 13):
        a, b = ring[i:i+2]
        along, front = _axis(a, b)
        p = np.add(a, b)*.5+front*.4
        _stairs(d, p-along*2.75, p+along*2.75, 3)
        d.wall(p-along*1.93, p+along*1.93, .56, 5, _arcade(1, 1))
        for sign in (-1, 1):
            edge = p+along*2.36*sign
            d.beam((*edge, .46), (*edge, 7.1), .66, COURSE)
    # Loading side along The Esplanade, as seen from the rail cut.
    a, b = ring[22], ring[23]
    along, front = _axis(a, b)
    for step in (5, 13, 25, 33):
        p = np.add(a, along*step+front*.35)
        d.wall(p-along*2.3, p+along*2.3, .45, 4.4, IRON)
        d.beam((*(p-along*2.55), 4.5), (*(p+along*2.55), 4.5), 1.75, FRAME, .48)
        d.beam((*np.add(p, front*.94), 4.2), (*np.add(p, front*.94), 4.62), .42, LAMP)
    # Two rectangular wells, skylights and access houses on the flat lid.
    for x, y in [(785, -161), (870, -164.5)]:
        d.block(x, y, x+16.7, y+7.3, 21, 21.62, COURSE, IRON)
        for u in range(x+1, x+16, 3):
            d.block(u, y+.7, u+2.47, y+6.48, 21.62, 22.32, FASCIA, GLASS)
    for x, y, z in ((751, -164, 21), (810, -165, 25), (841, -158, 25), (890, -184, 21)):
        d.block(x, y, x+12, y+7, z, z+1.2, FASCIA, FRAME)
        d.plant(x+1, y+1.6, z+1.2, 3)
    d.block(828, -168, 833, -149, 25, 26.6, COURSE, ROOF)
    d.block(894, -171, 901, -145, 21, 22.8, FASCIA, FRAME)
    for u in (818, 822.5):
        d.block(u-.35, -173.8, u+.65, -172.75, 25, 25.74, COURSE, LEDGE)
        d.block(u, -173.45, u+.28, -173.05, 25.74, 30.5, SILVER, LEDGE)


def hall_of_fame(d):
    """The chamfered former Bank of Montreal at Yonge and Front."""
    ring = [(882, -263), (906, -263), (909.7, -259.5), (909.7, -247.4),
            (905.3, -242.8), (891.5, -242.8), (889.6, -241.2), (885, -241.2),
            (882, -247), (881.5, -255)]
    _cap(d, ring, 17.6, ROOF)
    for i, p in enumerate(ring):
        q = ring[(i+1) % len(ring)]
        n = 3 if i in (2, 4) else max(1, round(math.dist(p, q)/5))
        d.wall(p, q, 0, 17.6, _arcade(n, i, bank=True))
        for z, width, depth, colour in [(1, .92, 1.6, COURSE), (4.15, .48, .62, LEDGE),
                                        (14.9, .69, .55, COURSE), (16.94, .88, .85, LEDGE),
                                        (17.8, .67, .52, COURSE)]:
            d.beam((*p, z), (*q, z), width, colour, depth)
        # Squat finials and short sections of carved stone balustrade.
        for x in np.linspace(p, q, n*2+1)[:-1]:
            d.beam((*x, 17.4), (*x, 18.7), .44, LIMESTONE)
        d.beam((*p, 18.74), (*q, 18.74), .55, LEDGE, .41)
    for i in (2, 4):
        a, b = ring[i:i+2]
        _portal(d, a, b, 'HOCKEY HALL OF FAME', True)
        along, outward = _axis(a, b)
        # Paired exhibition banners sit behind the four masonry piers.
        for k in (.2, .8):
            pt = np.add(a, np.subtract(b, a)*k+outward*.45)
            banner = _texture((0x264876, 0x173960), 17, 7)
            banner[[0, 12, 15]] = (0xbe3535, 0xb73749)
            banner[2:11, 2:5] = (0xc4d5e0, 0x80a2c7)
            banner[5:11, 2:5] = (0x8b212c, 0x7f2b35)
            banner[14] = LEDGE
            d.wall(pt-along*.87, pt+along*.87, 4.8, 12.74, banner)
    # The Hall's stained-glass dome is inside the building. Only the low
    # octagonal roof light, ridge flashings and chimney break the skyline.
    centre = np.array([900, -252.5])
    phi = np.deg2rad(np.arange(22.5, 360, 45))
    octagon = np.column_stack((np.cos(phi), np.sin(phi)))*4.7 + centre
    _cap(d, octagon, 20.5, SKY)
    for p, q in zip(octagon, np.roll(octagon, -1, axis=0)):
        d.wall(p, q, 17.6, 20.5, (0x728882, 0x293e43))
        d.beam((*p, 20.6), (*q, 20.6), .43, FRAME)
        d.beam((*p, 20.68), (*centre, 20.68), .25, FRAME)
    # At the left of the Front Street portico, a small carved Hermes
    # shoulders the chimney. The pale cap sits just above the winged hat.
    d.block(884.6, -244, 887.1, -240.92, 10.9, 21.4, LIMESTONE, COURSE)
    d.block(884.34, -241.5, 887.45, -240, 10.26, 11.21, COURSE, LEDGE)
    d.block(884.52, -241.5, 887.28, -239.96, 0, 4.28, LIMESTONE, COURSE)
    d.block(884.24, -241.5, 887.56, -239.75, 4.06, 4.47, LEDGE, COURSE)
    d.block(885.11, -241.3, 886.63, -240.12, 6.5, 8.84, LIMESTONE, LEDGE)
    d.block(885.43, -241.03, 886.35, -240.04, 8.68, 9.85, LEDGE, LIMESTONE)
    for sign in (-1, 1):
        x = 885.9+sign*.48
        d.beam((x, -240.6, 6.8), (x-.23, -240.36, 4.43), .66, LIMESTONE)
        d.beam((x, -240.65, 8.54), (x+sign*.83, -240.41, 8), .59, LEDGE)
        d.beam((x+sign*.83, -240.41, 8), (x+sign*.66, -240.42, 10.4), .5, LIMESTONE)
        d.beam((x, -240.59, 9.58), (x+sign*.35, -240.71, 10.06), .34, LEDGE)
    d.block(884.3, -244.3, 887.4, -241, 21, 22, COURSE, LEDGE)
    d.block(885.5, -258.5, 891, -249.3, 17.6, 18.8, COURSE, ROOF)
    d.plant(886.4, -256, 18.8, 1)


def _vault(d, start, end, middle, half_width, spring, rise, ribs, rotation=False):
    """A parabolic glazed roof. Both directions meet above Heritage Square."""
    def point(u, v, z):
        return (middle+v, u, z) if rotation else (u, middle+v, z)
    # The fixed number of horizontal strips keeps the vault legible at
    # distant camera settings. Slim struts are separate shadow-casting faces.
    t = np.linspace(-1, 1, 9)
    cross = list(zip(t*half_width, spring+rise*(1-t*t)))
    for k, ((v0, z0), (v1, z1)) in enumerate(zip(cross, cross[1:])):
        roof = _texture(SKY if k in (1, 3, 4, 6) else GLASS, 4, ribs*7)
        roof[0] = FRAME
        roof[:, ::7] = STEEL
        roof[2, 2::7] = (0x8fb0b9, 0x5484a0)
        a, b = (end, start) if rotation else (start, end)
        d.quad(point(a, v0, z0), point(b, v0, z0), point(a, v1, z1), roof)
        for u in np.linspace(start, end, ribs+1):
            d.beam(point(u, v0, z0), point(u, v1, z1), .34, STEEL)


def _tree(d, x, y, side, radius):
    """Palm-like welded supports branching at seven and fourteen metres."""
    t = y-side*.63
    d.block(x-.7, y-.7, x+.7, y+.7, 0, 1.4, COURSE, LEDGE)
    d.beam((x, y, 1.4), (x, t, 7), .68, STEEL)
    for branch in (-1, 1):
        mid = x+radius*.52*branch
        d.beam((x, t, 7), (mid, t, 14), .52, STEEL)
        for end in (-1, 1):
            d.beam((mid, t, 14), (mid+end*radius*.255, y-side*.12, 19), .37, STEEL)


def galleria(d):
    """Allen Lambert Galleria and the nine intersecting Heritage Square vaults."""
    # Way 205385072 maps the glass from u=746. Include the western canopy
    # through to the public entrance opposite the TD Centre on Bay Street.
    d.block(732, -295, 862, -281, 0, .42, FRAME, LIMESTONE)
    for y, side in [(-295, -1), (-281, 1)]:
        a, b = (746, 862) if side < 0 else (862, 746)
        # Lower shops and a thinner band of daylight under the roof.
        wall = _texture((0x39566c, 0x334d5b), 19, 145)
        wall[:, ::6] = FRAME
        wall[:6, 1::3] = (0x587888, 0xc69e6e)
        wall[8:10] = COURSE
        wall[11:17, 2::6] = (0x7893a1, 0x597485)
        d.wall((a, y-side*1.2), (b, y-side*1.2), .42, 19, wall)
        d.beam((732, y, 19), (862, y, 19), .42, STEEL)
        for x in np.linspace(740.125, 853.875, 8):
            _tree(d, x, y, side, 8.125)
    _vault(d, 732, 862, -288, 7, 19, 8, 32)
    d.block(798, -280.8, 862, -276, 0, 15, 'atrium', FRAME, floors=3)
    # The original glazed arcade is visually open at the Bay Street end.
    # A wood-toned vestibule and two shallow approach steps sit under it.
    d.block(745, -294.5, 747, -281.5, .42, 6, 'lobby', BRASS)
    for i, x in enumerate((731.2, 731.6)):
        d.block(x, -294.5, x+.4, -281.5, 0, .14+i*.14, COURSE, LEDGE)
    # Heritage Square has nine roof cells. Each is the intersection of
    # two perpendicular glazed barrels over 30 × 30 metres.
    d.block(862, -295, 894, -263, 0, .42, FRAME, LIMESTONE)
    for x in (862, 894):
        a, b = (-263, -295) if x < 888 else (-295, -263)
        d.wall((x, a), (x, b), .42, 19, _arcade(3, 4, bank=True))
    for y, side in ((-295, -1), (-263, 1)):
        a, b = (862, 894) if side < 0 else (894, 862)
        d.wall((a, y-side*1.2), (b, y-side*1.2), .42, 19, _arcade(3, 1, bank=True))
        for u in (868, 878, 888):
            _tree(d, u, y, side, 5)
    for p in range(3):
        _vault(d, 862, 894, -289.67+p*32/3, 16/3, 19, 6.5, 6)
        _vault(d, -295, -263, 867.33+p*32/3, 16/3, 19, 6.7, 6, True)
    for v in (-295, -263):
        d.beam((862, v, 19), (894, v, 19), .7, LEDGE)
    for u in (862, 894):
        d.beam((u, -295, 19), (u, -263, 19), .7, LEDGE)


def plaza_rings():
    """Recover the actual folded outlines from the source City survey."""
    from district_ground import read
    from district_sites import metric
    rings = []
    for record in read('buildings')['features']:
        props = record['properties']
        if props['BUILDINGID'] != 461263:
            continue
        xy = record['geometry']['coordinates'][0]
        if len(xy) < 80:  # reject mullion pieces and the small rooftop parts
            continue
        ring = np.column_stack(local(*metric(xy[:-1]).T, 0, 0))
        x, y = ring.T
        if np.sum(x*np.roll(y, -1)-y*np.roll(x, -1)) < 0:
            ring = ring[::-1]
        rings.append((float(props['DERIVED_HEIGHT']), ring))
    if len(rings) != 3:
        raise ValueError('Royal Bank Plaza needs the two folded towers and central link.')
    # The survey repeats a tower elevation on the retail link. Preserve
    # the 26 m low roof used in orbit_roofs.resolve_heights for this part.
    return tuple(ring for _, ring in sorted(rings, key=lambda row: row[0]))


def _gold(a, b, top, north, index):
    """Use the classic gold albedos and sky sweep on precise facet normals."""
    from daylight_materials import DAY
    base, dark, sky, frame, *_ = [int(c, 16) for c in DAY['gold'].split()]
    floors = max(2, round((top-8)/3.9))
    width = max(3, round(math.dist(a, b)*1.5))
    y, x = np.indices((floors*5, width))
    z = 8+(y+.5)*(top-8)/(5*floors)
    frac = (x+.5)/width
    u, v = np.array(a)[:, None, None]+np.subtract(b, a)[:, None, None]*frac
    _, outward = _axis(a, b)
    # In the rotated Front Street grid the classic (-.83, -.56) solar
    # direction becomes (-.64, -.77). Smooth the band across the folds.
    incidence = np.dot(outward, [-.644, -.767])
    centre = local(545, -463, 0, 0) if north else local(592, -421, 0, 0)
    track = v-centre[1] if abs(outward[0]) > abs(outward[1]) else u-centre[0]
    gap = np.abs(track-((-7 if north else -12)+z*.10))
    glass = _texture((dark, 0x1d1d24), floors*5, width)
    # Copper shadow on the lower glass, open sky on the upper storeys.
    # The eastern folds pick up a paler reflected horizon across Bay.
    east = np.dot(outward, [.98, .2])
    horizon = (top-8)*(.3+.085*np.sin(track*.19))
    glass[..., 0] = base if incidence > -.8 else dark
    glass[z > horizon*.58, 0] = 0xad8d52 if incidence < -.1 else sky
    glass[z > horizon, 0] = 0xbba061 if incidence < -.1 else 0xc7ab70
    if east > .5:
        glass[z > horizon*1.35, 0] = 0xd1ad68
    elif incidence > .25:
        glass[z > horizon*1.35, 0] = 0xd6bd83
    glass[(y//5+index*7) % 19 < 3, 0] = base
    mullion = x % 7 == 0
    belt = y % 5 == 0
    glass[belt] = (0x7b684a, 0x1b1a22)
    glass[mullion] = (frame, 0x2c2827)
    trim = belt | mullion
    for limit, threshold, pane, rail in [(17.5, .12, 0xcdb983, 0xab9363),
                                         (9, .23, 0xeedba3, 0xc2a973)]:
        lit = (gap < limit) & (incidence > threshold)
        glass[lit & ~trim, 0] = pane
        glass[lit & trim, 0] = rail
    # Warm office groups wrap around a corner without changing floor.
    room = (u//9 + 9*(v//10)).astype(int)
    level = y//5
    key = (room*47+level*13+(level*room) % 59) % 97
    glass[(key < 32) & ~trim, 1] = 0xe3a666
    glass[(key < 8) & ~trim, 1] = 0xf1c383
    glass[(key >= 29) & (key < 34) & ~trim, 1] = 0x84a4bc
    return glass


def royal_bank_plaza(d):
    """Two triangular towers with sawtooth gold and bronze-glass faces."""
    north, link, south = plaza_rings()
    coping = (0xb4a383, 0x46382d)
    fin = (0x987544, 0x3a302b)
    for ring, top in ((link, 26), (north, 112), (south, 180)):
        _cap(d, ring, top, (0x88867e, 0x191f2b))
        for k, a in enumerate(ring):
            b = ring[(k+1) % len(ring)]
            length = math.dist(a, b)
            if top > 26 or length > 2.8:
                lobby = _texture((0x5b4f42, 0x33283a), 9, max(3, round(length*2)))
                lobby[1:6, :] = (0x826945, 0xe5a664 if k % 3 else 0x795a44)
                lobby[7] = (0xa4874f, 0x3a3334)
                lobby[:, ::4] = BRONZE
                d.wall(a, b, 0, 8, lobby)
                d.wall(a, b, 8, top, _gold(a, b, top, top == 112, k))
                d.wall(a, b, top, top+.67, coping)
            else:
                d.wall(a, b, 0, top, BRONZE)
            if top == 26:
                continue
            # Each bay has real folded normals. Thin, bronze ribs catch
            # the light on the projecting mullions at a grazing angle.
            if length > 2.9:
                d.beam((*a, .44), (*a, top+.87), .48, fin)
                d.beam((*a, 0), (*a, 8.2), .78, coping)
            if length > 1.6:
                d.beam((*a, top-.24), (*b, top-.24), .54, coping, 1.3)
    # Elevated public plaza and the low entrance on Bay Street.
    d.block(631, -266, 657, -227, 0, 1.36, COURSE, LIMESTONE)
    for i in range(5):
        d.block(632, -227+i*.72, 654, -226.28+i*.72, 0, 1.16-i*.22, BRONZE, LEDGE)
    d.block(637, -250, 646, -242, 1.36, 5.5, 'lobby', BRASS)
    d.block(689, -302, 700, -275, 0, 15, 'lobby', FRAME, floors=3)
    d.block(697, -297, 704, -278, 5.7, 6.5, BRASS, GLASS, LAMP)
    for y in (-295, -287, -279):
        d.beam((703, y, 0), (703, y, 5.8), .62, coping)
    # Narrow east/west skylights above the centre of the low link.
    for u, v in [(649, -257), (659, -267), (669, -277), (679, -287)]:
        d.block(u, v, u+9, v+6, 26, 27.6, FASCIA, GLASS)
        for x in (u, u+4.5, u+9):
            d.beam((x, v, 27.7), (x, v+6, 27.7), .33, FRAME)
    for x, y, z in [(637, -312, 112), (642, -298, 112), (682, -240, 180),
                    (674, -222, 180), (693, -225, 180)]:
        d.block(x, y, x+9, y+8, z, z+1.6, FASCIA, FRAME)
        d.plant(x+1, y+2, z+1.6)
    d.block(650, -312, 661, -303, 112, 115.7, FASCIA, ROOF)
    d.plant(652, -310, 115.7)
    screen = _texture(FASCIA, 5, 25)
    screen[:, 1::2] = IRON
    screen[0] = coping
    d.block(693, -247, 698, -229, 180, 183, screen, FRAME)
    # Shallow ducts connect the penthouses, with two small red markers.
    for x, y, z, w, h in [(645, -307, 112, 8, 1.6), (649, -304, 112, 1.6, 7),
                           (685, -235, 180, 10, 1.6), (696, -231, 180, 1.6, 7)]:
        d.block(x, y, x+w, y+h, z, z+1, FASCIA, SILVER)
    for y in (-246, -230):
        d.block(695, y, 695.4, y+.4, 183, 184, IRON, SILVER)
        d.block(694.91, y-.1, 695.5, y+.5, 184, 184.45, RED, RED)


BUILDERS = (dominion, hall_of_fame, galleria, royal_bank_plaza)


def add(mesh, placement):
    """Add paired day/night surfaces to the static scenery and shadow batch."""
    uses = {royal_bank_plaza: 'gold'}
    for builder in BUILDERS:
        detail = Detail(mesh, placement)
        builder(detail)
        with facade(mesh, uses.get(builder, 'public')):
            detail.flush()

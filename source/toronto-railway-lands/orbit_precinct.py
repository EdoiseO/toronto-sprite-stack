"""Detailed plates around Roundhouse Park and the south side of Front Street.

The 2 m City envelope for 460744 records the top of the *whole* parcel.
Its two offices have separate roof plates and a much lower connecting link.
All details are original geometry. Coordinates are local east/south metres.
"""
import math
import numpy as np

from orbit_materials import facade

FRONT = (-223., -75.)
STADIUM = (-166.75, 114.5)
PIVOT = (95.26, 166.20)


def reserve(name, heights, x, y):
    if name in ('OneEleven', 'Survey block 461081', 'Survey block 951734'):
        return np.zeros_like(heights)
    return heights


def prepare(name, day, night, x, y, yaw, unit):
    if name == 'roundhouse':
        # Replace the pixel-thick doors and four baked radial spokes with
        # continuous masonry, glazed doors and all the tracks on the fan.
        j,i = np.indices(day.shape[1:3])
        u = x + (i+.5-day.shape[2]/2)*unit - PIVOT[0]
        v = y + (j+.5-day.shape[1]/2)*unit - PIVOT[1]
        r = np.hypot(u,v)
        apron = (r>18.6) & (r<36.65)
        day,night = day.copy(), night.copy()
        day[1:,apron] = night[1:,apron] = 0
    return day, night


def rgb(colour):
    return (colour >> 16, colour >> 8 & 255, colour & 255)


class Panels:
    """Batch flat and patterned faces into the existing fixed-point mesh.

    A wall follows its ordered plan edge, oriented with the interior on
    the right in an overhead view. Local +v is perpendicular to the street.
    """
    def __init__(self, mesh, placement, x, y, yaw=-16):
        self.mesh = mesh
        self.axes, self.origin = placement(x, y, 0, yaw, 1.)
        self.quads = []
        self.tiles = {}
        self.sizes = []

    def finish(self):
        if not self.quads:
            return
        widths, heights, start = np.asarray(self.sizes).T
        points = np.asarray(self.quads) @ self.axes + self.origin
        self.mesh.append(points, widths, heights, start, 1)

    def face(self, a, b, c, paint):
        # Three corners a, a + U, a + V. The same texel can be shared by any
        # number of steel ribs without allocating one atlas patch per rib.
        if isinstance(paint[0], int):
            if paint not in self.tiles:
                colours = [np.asarray([rgb(k)], dtype=np.uint8) for k in paint]
                self.tiles[paint] = self.mesh.atlas(colours)
            tile = 1, 1, self.tiles[paint]
        else:
            h, w, _ = paint[0].shape
            tile = w, h, self.mesh.atlas([v.reshape(-1, 3) for v in paint])
        self.quads.append((a, b, c))
        self.sizes.append(tile)

    def wall(self, a, b, lo, hi, paint):
        self.face((*a, lo), (*b, lo), (*a, hi), paint)

    def lid(self, x, y, z, width, depth, paint):
        self.face((x, y, z), (x+width, y, z), (x, y+depth, z), paint)

    def box(self, x, y, z, w, d, h, paint, top=None):
        a, b = x-w/2, y-d/2
        loop = [(a,b), (a+w,b), (a+w,b+d), (a,b+d)]
        for p, q in zip(loop, loop[1:] + loop[:1]):
            self.wall(p, q, z, z+h, paint)
        self.lid(a, b, z+h, w, d, top or paint)

    def beam(self, a, b, z, w, h, paint, top=None):
        x, y = a
        dx, dy = np.subtract(b, a)
        length = math.hypot(dx, dy)
        ox, oy = (-dy*w/length, dx*w/length)
        u, v = (x-ox/2, y-oy/2), (x+dx-ox/2, y+dy-oy/2)
        t, s = (u[0]+ox, u[1]+oy), (v[0]+ox, v[1]+oy)
        self.wall(u, v, z, z+h, paint)
        self.wall(s, t, z, z+h, paint)
        self.face((*u,z+h), (*v,z+h), (*t,z+h), top or paint)
        self.wall(t, u, z, z+h, paint)
        self.wall(v, s, z, z+h, paint)


# Distinct tones stay registered between the two atlases.
SILVER = (0xc3cacf, 0x37455a)
FRAME = (0x425464, 0x182334)
GRAVEL = (0x959698, 0x222b40)
VENT = (0x6c7b86, 0x273144)
FROST = (0xe1e3df, 0x415061)
WARM = (0xf2d799, 0xffcc83)
COOL = (0xa3dce5, 0x93cfe9)


def roof_plant(s, x, y, z, w, d, h, fans=2):
    s.box(x, y, z, w, d, h, VENT, SILVER)
    for side in (-1, 1):
        for k in range(1, round(h*1.6)):
            s.box(x, y+side*d*.5, z+k*.58, w-.65, .25, .22, FRAME)
    for i in range(fans):
        u = x+((i+.5)/fans-.5)*w
        size = min(d, w/fans)*.71
        s.box(u, y, z+h, size, size, .43, FRAME, VENT)
        r = .43*size
        for j in range(-3,4):
            t = j*r/3.6
            length = 2*math.sqrt(r*r-t*t)
            s.lid(u-length/2, y+t, z+h+.56, length, max(.125,r/4), FRAME)
        s.lid(u-.44, y-.44, z+h+.7, .88, .88, SILVER)


def office_wall(width, levels, bays, seed, style='ribbon'):
    """Atlas tile with individual blind heights, gaskets and aluminium bands."""
    rng = np.random.default_rng(seed)
    steps = 10 if levels > 6 else 12
    span = max(4, min(8, int(width*3/bays)))
    y, x = np.indices((levels*steps, bays*span))
    row, u = y % steps, x % span
    floor, bay = y//steps, x//span
    rnd = rng.random((levels, bays))
    group = rng.random((levels, (bays+2)//3))[floor, bay//3]
    lamp = (group > .64) & (rnd[floor, bay] > .14)
    blinds = row > (rng.integers(3,steps+3,(levels,bays)))[floor, bay]
    # The blue compound curve is a continuous glazed grid. A broad light
    # spandrel on the long sides alternates with the strips of office glass.
    blue = style == 'mirror'
    west = style == 'centre'
    inset = style == 'lobby'
    mullions = u == 0
    ribs = ((row == 0) | ((row == steps//2) if blue else False))
    spandrel = (row < (5 if west else 4)) if not (blue or inset) else row < 0
    c = np.zeros((*y.shape, 3), dtype=np.float32)
    d = c + rgb(0x374f74 if blue else 0x333f4e if west else 0x6383a3)
    n = c + rgb(0x0c2137 if blue else 0x101c2c)
    d += (13*np.sin(x/(span*3.6)+y*.025)+8*rnd[floor,bay])[...,None]
    d[blinds] += [16, 14, 10]
    n += 9*rnd[floor,bay,None]
    warm = rng.random((levels,(bays+2)//3))[floor,bay//3] < (.28 if not inset else .68)
    lit = (lamp | inset) & ~blinds
    n[lit & warm] = rgb(0xc6a578)
    n[lit & ~warm] = rgb(0x94b9ce)
    n[blinds & (lamp | inset)] = rgb(0x504a3e)
    n *= (1.0-.29*(row/steps))[..., None]
    d[spandrel], n[spandrel] = rgb(0xc4c7c7 if not west else 0xb9bdc2), rgb(0x243040)
    if west:
        screen = (row >= 5) & (floor < 3) & (bay % 13 > 2)
        d[screen], n[screen] = rgb(0x526271), rgb(0x131e2b)
        d[screen & (row % 2 == 0)] += 22
    d[mullions], n[mullions] = rgb(0x6485b7 if blue else 0x8898a8), rgb(0x1d2d3e)
    d[ribs], n[ribs] = rgb(0x405a89 if blue else 0x243749), rgb(0x0c1424)
    return tuple(np.clip(a, 0, 255).astype(np.uint8) for a in (d, n))

def front_west(mesh, placement):
    s = Panels(mesh, placement, *FRONT)
    # 325. The long low wing runs parallel to Front, with solid service
    # bands at grade. Set its equipment back from the pale roof perimeter.
    for i, (p, q) in enumerate([
            ((-77,-38),(18,-38)), ((18,-38),(18,26)),
            ((18,26),(-77,26)), ((-77,26),(-77,-38))]):
        length = math.dist(p, q)
        bays = round(length/2.4)
        s.wall(p, q, 0, 29, office_wall(length, 6, bays, 325+i, 'centre'))
        if i in (0,3):
            # Two deep, black ribbon openings between white metal fascias.
            # The lower lobby is glazed continuously at the street corner.
            s.beam(p, q, 0, .88, 8.46, (0x354658,0x162839))
            for base, h in ((8.41,5.2),(16.9,5.3),(25.14,4.6)):
                s.beam(p,q,base,2.26,h,(0xd7d7d4,0x434961))
                s.beam(p,q,base,2.62,.25,SILVER)
            for j in range(1,round(length/3.2)):
                u,v=np.add(p,np.subtract(q,p)*j/round(length/3.2))
                s.box(u-.47*(i==3),v-.47*(i==0),.31,.23,.24,8.1,FRAME)
                if j%3==0:
                    s.box(u-1.15*(i==3),v-1.15*(i==0),8.27,.53,.44,.28,WARM)
            continue
        s.beam(p, q, 28.9, .68, 1, SILVER)
        for k in [0, 3.7, 13.8, 23.5]:
            s.beam(p, q, k, .71, .37, FRAME if k < 1 else SILVER)
    s.lid(-77, -38, 29, 95, 64, GRAVEL)
    for y in [-31.5, -26.3, 15.2, 20.4]:
        s.box(-29.5, y, 29, 94, 4.7, .72, VENT, SILVER)
    for x in range(-72, 15, 9):
        s.lid(x, -23, 29.15, .24, 35, VENT)
    # West wing machine hall, cooling stacks, one small silver monitor.
    s.box(-3.5, -8, 29, 26, 49, 4.5, SILVER, GRAVEL)
    for x in [-16.55,9.55]:
        s.box(x, -8, 33.5, .47, 49, .61, FROST)
    roof_plant(s, -2, 5, 33.5, 15, 7, 2.6)
    roof_plant(s, -3, -16, 33.5, 14, 12, 1.7)
    roof_plant(s, -49, -5, 29, 11, 9, 2.2, 1)
    for x in [-7,2]:
        s.box(x, 20.5, 29.8, 6.8, 4.8, 1.66, VENT, SILVER)
    s.box(-33, -38.7, 0, 29, 2, 9, FRAME, FROST)
    s.wall((-46.8,-39.81),(-19.2,-39.81),0,8.1,office_wall(28, 2, 14, 71, 'lobby'))
    s.box(-33, -41.3, 5, 24, 4.9, .69, SILVER, FROST)
    for x in [-43,-38,-28,-23]:
        s.box(x, -42, 0, .45, .5, 5, SILVER)
        s.box(x, -43.85, 4.97, 2, .29, .42, WARM)
    # A recessed glazed connection sits well below either roof.
    s.box(31,-2.5,0,26,49,7.3,FRAME,VENT)
    s.wall((18,-27.2),(44,-27.2),0,6.7,office_wall(26,1,13,64,'lobby'))
    s.wall((44,22.3),(18,22.3),0,6.7,office_wall(26,1,13,63,'mirror'))
    for x in range(19, 44, 3):
        s.lid(x, -26.5, 7.53, .36, 48, SILVER)
    # 315. A slender tower over the east end of the property. Tangent
    # segments follow the S-bend in the surveyed northern glass wall.
    front = [(44.,-34.2), (45.,-35.4), (47.,-36.), (49.5,-36.25),
             (52.,-35.8), (54.3,-34.8), (56.3,-33.), (59.,-29.25),
             (62.,-24.5), (65.,-20.9), (68.,-18.35), (71.,-16.6), (75.,-15.)]
    for i, (p, q) in enumerate(zip(front,front[1:])):
        w = math.dist(p, q)
        s.wall(p, q, 0, 73, office_wall(w, 17, max(1,round(w/1.65)), 311+i, 'mirror'))
        s.beam(p, q, 72.96, .41, .67, SILVER)
        s.beam(p, q, 6.88, .41, .35, FRAME)
    for i, (p, q) in enumerate([((75,-15),(75,39)), ((75,39),(44,39)),
                                 ((44,39),(44,-34.2))]):
        w = math.dist(p, q)
        s.wall(p, q, 0, 73, office_wall(w, 17, round(w/1.78), 134+i))
        for k in range(1, 17):
            s.beam(p, q, k*73/17-.68, .5, 1.46, (0xcecfce,0x323e54))
        s.beam(p, q, 72.9, .52, .71, FROST)
    # Narrow strips close the non-rectangular roof behind the parapet.
    xx, yy = zip(*front)
    for x in np.arange(44.,75.,.25):
        y = np.interp(x+.125, xx, yy)
        s.lid(x, y, 73., .25, 39.-y, (0xb1aaa0,0x282f42))
    s.box(59.6, 8, 73, 19, 29, 6.4, SILVER, GRAVEL)
    for x in (50,69.2):
        for j in range(4):
            s.box(x, 8, 74+j*1.3, .45, 27, .67, VENT)
    roof_plant(s, 60, 5, 79.4, 13, 15, 2.78)
    for x in (50,69):
        s.box(x, 29, 73, 5, 4, 1.5, FRAME, SILVER)
    s.box(53,-34.9,5,16,6,.73,FRAME,FROST)
    s.box(53,-38.05,5,15,.28,.32,WARM)
    for x in (46,60):
        s.box(x,-37,0,.52,.52,5,FROST)
    s.finish()


def add(mesh, placement):
    with facade(mesh, 'office'):
        front_west(mesh, placement)
        service_yard(mesh, placement)
    with facade(mesh, 'hotel'):
        outfield_hotel(mesh, placement)
    with facade(mesh, 'public'):
        roundhouse(mesh, placement)
        exhibits(mesh, placement)
        south_hall(mesh, placement)
        aquarium(mesh, placement)
        tower_terrace(mesh, placement)


def service_yard(mesh, placement):
    """Loading doors and individual stalls behind 325, short of the rail bed."""
    s = Panels(mesh, placement, *FRONT)
    paint = (0xcaccbd, 0x414856)
    for i in range(22):
        x = -73+3*i
        s.lid(x, 38.4, .125, .16, 5.6, paint)
        if i in (1, 5, 7, 8, 10, 13, 19, 20):
            body = (0xc0c9d1, 0x3d465b) if i%3 else (0x487294,0x1b2c41)
            s.box(x+1.46, 41.24, .23, 1.86, 4.4, .78, body)
            s.box(x+1.46, 41.39, 1., 1.64, 2.56, .62, FRAME, body)
            for sign in (-1, 1):
                s.box(x+1.46+.61*sign, 39.06, .58, .42, .19, .25, SILVER)
                for ax in (-1.42, 1.42):
                    s.box(x+1.46+.9*sign, 41.24+ax, 0, .22, .72, .59, FRAME)
    for x in (-51,-44,-37):
        s.box(x, 26.36, 0, 5.68, .86, 5.1, VENT)
        for z in range(1,5):
            s.box(x, 26.87, z, 5.52, .185, .22, FRAME)
        s.box(x, 27.03, 5.4, 3, .42, .27, WARM)
    s.box(-44, 27.8, 6.1, 22, 3.6, .38, SILVER)
    s.finish()


def guest_rooms(i, count):
    """Blue curtain wall, warm rooms in banks, shadowed glass and a silver cap."""
    y,x = np.indices((73, count*8))
    bay, floor = x//8, y//10
    rng = np.random.default_rng(420+i)
    shade = rng.random((8, count))[floor, bay]
    d = np.empty((*x.shape,3))
    n = np.empty_like(d)
    d[:] = rgb(0x426783)
    n[:] = rgb(0x0c1c33)
    d += (17*shade + 11*math.sin(.42*i) + (y%10)*2)[...,None]
    # Guests draw curtains independently. Keep the unlit rooms dark.
    lit = (shade > .62) & (y%10 > 1) & (y%10 < 9)
    n[lit] = (np.array([239,174,95])*(.57+.43*shade[lit,None]))
    n[lit & ((x%8 <= 1) | (x%8 >= 6))] *= .53
    spandrel = (y%10 < 3) | (y>=70)
    d[spandrel], n[spandrel] = rgb(0x69859b),rgb(0x21344b)
    gasket = ((x%4 == 0) | (y%10 == 3) | (y%10 == 9))
    d[gasket],n[gasket] = rgb(0x344b5a),rgb(0x101929)
    d[x%8==0],n[x%8==0] = rgb(0x9aaeb9),rgb(0x263844)
    return tuple(a.astype(np.uint8) for a in (d,n))


def outfield_hotel(mesh, placement):
    # A separate faceted skin on the existing concrete wall. Nothing here
    # follows the moving roof. Keep the centre arc inside the GO clearance.
    radius = 113.2
    for i in range(32):
        a = -40+(i+.5)*2.5
        yaw = 196-a
        s = Panels(mesh, placement, *STADIUM, -yaw)
        w = 2*radius*math.tan(math.radians(1.25))
        a0, a1 = (w/2,radius), (-w/2,radius)
        s.wall(a0, a1, 3.25, 35.1, guest_rooms(i, 2))
        s.wall((w/2, radius-.1), (-w/2, radius-.1), .18, 3.25, FRAME)
        s.box(0, radius-.36, .2, w+.015, .76, .8, GRAVEL)
        s.box(0, radius-2.75, 35.08, w+.01, 5.81, 1.17, SILVER, GRAVEL)
        s.box(0, radius-4.55, 36.27, w+.01, 2.12, 4.26, GRAVEL, SILVER)
        s.box(w/2-.13, radius-4.58, 36.35, .23, 2.42, 4.15, FRAME)
        if i%2:
            s.box(0, radius-3.37, 39., 2.5, .35, .19, SILVER)
        if i < 6:
            s.wall((w/2,radius+.21), (-w/2,radius+.21), .6, 6.75, office_wall(w,1,3,i,'lobby'))
            s.box(0, radius+2.06, 6.56, w+.22, 5.2, .83, SILVER, FRAME)
            s.box(0, radius+4.67, 6.59, w+.14, .21, .27, WARM)
            s.box(w*.45, radius+4., .35, .49, .49, 6.3, FROST)
        if i in (0,31):
            s.box((1 if i==0 else -1)*(w/2-.135),radius-2,0,.33,4.3,35.2,SILVER)
        s.finish()

    for yaw in (146,246):
        # The high concrete shelves at both fan entrances have their own
        # bays and abstract, warm bronze crowd above the portal.
        s = Panels(mesh, placement, *STADIUM, -yaw)
        s.box(0,109,1,26.5,6.8,29.4,GRAVEL,SILVER)
        s.box(0,110,30,24.5,5.75,.93,SILVER)
        s.wall((12,112.62),(-12,112.62),1,14.8,office_wall(24,3,12,yaw,'lobby'))
        s.box(0,113.,13.91,25,4.7,1.03,FROST)
        s.box(0,115.4,14.,24,.21,.35,WARM)
        for x in (-12,-6,0,6,12):
            s.box(x,113.,.1,.71,.67,14,SILVER)
        for x in range(-10,11,2):
            s.box(x,112.7,17,1.62,.47,10.8,VENT)
        bronze, gold = (0x887159,0x8e6041),(0xb79a74,0xc58c55)
        for j in range(7):
            x, z = -9+3*j, 30.92
            h = 2+(j*3+yaw)%5*.37
            s.box(x,111,z,1.87,1.4,h,bronze)
            s.box(x+.19,111.49,z+h,1.32,1.03,1.37,gold)
            for side in (-1,1):
                if (j+side)%3:
                    s.box(x+side*1.12,111.59,z+h-.47,.51,.83,1.9,bronze)
                    s.box(x+side*1.12,111.64,z+h+1.25,.68,.69,.75,gold)
                else:
                    s.box(x+side*.61,112.3,z+h-.66,.64,2.4,.75,gold)
        s.finish()



def roundhouse(mesh, placement):
    """Radial stalls of the John Street Roundhouse. Angles follow the pit."""
    pitch = 214/32
    brick = (0x995c42,0x482d2b)
    limestone = (0xcab8a1,0x6b5a44)
    panel = (0x354547,0x18282c)
    rail, sleeper = (0x8a918e,0x4f5358), (0x6e5949,0x382821)
    for j in range(32):
        theta = -16+(j+.5)*pitch
        s = Panels(mesh, placement,*PIVOT,theta-90)
        w = 2*36.4*math.tan(math.radians(pitch/2))
        s.box(0,37.13,1.17,w+.06,1.63,10.42,brick,VENT)
        # Double doors, transom and inset repeat vertically, following
        # the surviving masonry rhythm rather than the city's street grid.
        s.wall((-1.72,36.13),(1.72,36.13),1.26,9.04,panel)
        for side in (-1,1):
            for k in range(3):
                x=side*.86
                lo=3.27+1.86*k
                glass = (0x536d79,0xefae6c if (j+2*k)%5 < 3 else 0x3e4749)
                s.wall((x-.678,36.01),(x+.678,36.01),lo,lo+1.45,glass)
                s.wall((x-.087,35.85),(x+.087,35.85),lo,lo+1.45,panel)
        s.box(0,36.21,9.18,3.71,.71,.42,limestone)
        s.box(w/2-.25,36.35,1.27,.53,1,10.41,brick,limestone)
        s.box(0,36.21,10.87,w+.087,.97,.49,VENT,GRAVEL)
        s.box(0,36.06,9.77,.61,.43,.27,WARM)
        # Clerestory and roof seams. Preserve the high vent stacks.
        s.box(0,44.85,11.58,5.24,.48,4.1,FRAME,VENT)
        for k in range(-2,3):
            glass = (0x60798b,0x897057 if (k-j)%4 else 0x1f3444)
            s.wall((k-.43,44.48),(k+.43,44.48),12.3,15,glass)
        s.box(2.8,51.5,15.83,.27,12.7,.26,VENT)
        s.box(3.6,65.36,10.97,.27,14.7,.26,VENT)
        if j < 22:
            s.box(0,73.63,.6,8.7,1.87,10.56,brick,VENT)
            s.box(0,74.65,1.2,7.26,.43,.37,limestone)
            s.box(0,74.65,8.51,7.26,.43,.37,limestone)
            for u in (-2.4,0,2.4):
                s.box(u,74.63,2.08,2.02,.36,5.6,panel)
                for row in range(3):
                    glass = (0x3e6073,0xaf855c if j%5 < 2 else 0x253248)
                    s.wall((u+.82,74.93),(u-.82,74.93),2.4+row*1.69,3.84+row*1.69,glass)
        for k in range(9):
            s.lid(-1.34,19.+2*k,1.35,2.68,.48,sleeper)
        for side in (-.76,.76):
            s.box(side,27.38,1.36,.19,17.42,.145,rail)
        s.finish()


def exhibits(mesh, placement):
    """Parked museum stock on three surveyed sidings north of the pit.

    Positions are illustrative. The existing 6213 stays on the long siding.
    These vehicles have no train pose columns or service assignments.
    """
    from district_ground import local, read
    paths = {row['osm_way']: row['lonlat'] for row in read('rail_detail')}
    displays = [
        (183438659, .36, 14., (0x833138,0x4b1d26), 'switcher'),
        (183438652, .71, 10., (0xab432a,0x682e20), 'caboose'),
        (179490238, .61, 19., (0x2d634f,0x143d3a), 'coach')]
    for way, t, length, body, style in displays:
        a,b = (np.asarray(local(paths[way][i])) for i in (0,-1))
        x,y = a+(b-a)*t
        yaw = math.degrees(math.atan2(*(b-a)[::-1]))
        s = Panels(mesh,placement,x,y,yaw)
        s.box(0,0,.54,length,2.93,.68,FRAME)
        for k in (-1,1):
            u = k*(.5*length-2.2)
            for v in (-1.37,1.37):
                s.box(u,v,.11,3.05,.47,.81,FRAME)
                for dx in (-.93,.93):
                    s.box(u+dx,v,.125,.86,.59,.71,VENT)
            s.box(.5*k*length,0,.57,.32,1.31,.49,VENT)
        if style == 'switcher':
            s.box(-1.5,0,1.17,9.3,2.22,2.36,body,FRAME)
            s.box(4,0,1.22,3.4,2.91,3.02,body,FRAME)
            for j in range(-5,0):
                s.box(j,0,2.31,.46,2.5,.86,FRAME)
            for j in (-3,1):
                s.box(j,0,3.53,.52,.56,.98,FRAME)
            s.box(-.05,0,1.73,12.,2.61,.33,(0xe9b744,0x9b662c))
            s.box(4,0,3,2.6,3.03,.85,VENT)
            s.box(-6.12,0,2.8,.32,.46,.46,WARM)
        else:
            s.box(0,0,1.17,length-1.58,2.88,2.88,body)
            s.box(0,0,4.03,length-.52,3.25,.44,VENT,GRAVEL)
            s.box(0,0,3.79,length-1.56,3.02,.22,SILVER)
            for u in range(-int(length/2)+2,int(length/2)-1,2):
                s.box(u,0,2.56,1.04,2.99,.98,FRAME)
            if style=='caboose':
                s.box(-1,0,4.45,2.26,2.46,1.,body,FRAME)
                s.box(-1,0,4.68,1.72,2.53,.51,VENT)
        s.finish()


def south_hall(mesh, placement):
    """Bremner entry drum, projecting canopy and the oval in the forecourt."""
    glass = (0x537c95,0x214660)
    frost = (0xb7d3dc,0x588299)
    light = (0xaad4d2,0xb5d5d5)
    centre = (142.5,-40.1)
    # Retain the surveyed stepped glass mass. Outer ribs meet on the
    # southern approach. Low wings and track-side gallery are left intact.
    for i in range(22):
        yaw = 16+(i-10.5)*7.5
        s = Panels(mesh, placement, *centre, -yaw)
        h = math.tan(math.radians(3.75))
        s.box(0,17.96,1.44,.31,.41,16.48,SILVER)
        for z in (3.2,8.49,13.4,17.95):
            s.box(0,17.83,z,36*h,.92,.27,FROST)
        # Projecting storefront glass and support at each mullion.
        s.face((-17.9*h,17.9,14.5),(17.9*h,17.9,14.5),
               (-17.9*h,26.8,8.74),glass if i%3 else frost)
        s.face((-26.8*h,26.8,8.78),(26.8*h,26.8,8.78),
               (-26.8*h,24.2,10.47),frost)
        s.face((-.18,17.84,14.9),(.18,17.84,14.9),(-.18,26.94,9.1),SILVER)
        s.box(0,26.91,8.39,53.84*h,.54,.48,SILVER)
        if i%2==1:
            s.box(0,25.22,.26,.44,.42,9.47,SILVER)
            s.box(0,26.91,8.31,1.02,.7,.26,light)
        s.finish()

    # The oval stays inside the loop road in front of the South Building.
    s = Panels(mesh, placement, 156.9,10.2)
    def edge(angle, radius):
        return 6.4*radius*math.cos(angle), 10.46*radius*math.sin(angle)
    for j in range(36):
        a = j*math.pi/18
        p, q = edge(a,1.),edge(a+math.pi/18,1.)
        s.wall(p,q,0,1.22,VENT)
        s.beam(p,q,1.17,.35,.34,SILVER)
    # Narrow strips close the glass, and leave the pool of light visible
    # below the lattice. Rib heights follow the glazed transverse section.
    for i in range(-20,21):
        x = .3*i
        t = math.sqrt(1-(x/6.3)**2)
        half = 10.37*t
        z = 1.32+1.94*t
        s.lid(x-.153,-half,z,.306,2*half,glass if i%5 else frost)
        s.wall((x-.15,-half),(x+.15,-half),1.23,z,glass)
        s.wall((x+.15,half),(x-.15,half),1.23,z,glass)
        for y in (-7,-3.5,0,3.5,7):
            if abs(y)<half:
                s.lid(x-.156,y,z+.18,.316,.32,light)
    s.finish()


def aquarium(mesh, placement):
    """Rolled metal seams, lobby doors and fins on the folded lower shell."""
    s = Panels(mesh, placement,76.0738,8.0827, -15.6)
    blue = (0x24779c,0x0c4b89)
    ice = (0xc9d6de,0x638aab)
    # The original material grid is 1.15 pixels/m in all three axes.
    # Give the exposed seam on each fold a dimensional drip edge.
    def top(u,v):
        return (12.8+.035*u+.19*max(v+.23*u-4,0)+.22*max(v-.4*u-18,0))/1.15
    for u in range(-44,37,2):
        v = 39.55-.015*u
        z = top(u,v)
        s.box(u,v-.38,z-.55,2.04,2.5,1.04,ice,FROST)
        if u < -16:
            s.box(u,v-.19,.5,.22,.61,z-.63,FRAME,ice)
            for r in (4,9,14):
                s.box(u,v-.28,r,2.03,.6,.16,VENT)
            s.box(u,v-.05,z-1.9,.58,.71,.53,WARM)
        else:
            s.box(u,v-.92,z-5,.38,1.65,4.69,SILVER)
            s.box(u,v-.88,.1,.21,.51,z-5.1,FRAME)
    # Mullions on the taper of the western entrance.
    p,q = (-57.7,19.45),(-47.1,39.95)
    for i in range(11):
        f = i/11.
        u,v = p[0]+(q[0]-p[0])*f,p[1]+(q[1]-p[1])*f
        z = top(u,v)
        s.box(u-.35,v,.42,.39,.39,z-.35,FRAME,ice)
        s.box(u-.28,v,z-1.16,.52,.5,.54,WARM)
        s.beam((u-.12,v),(u+.94,v+1.94),z,1.75,.42,ice)
    s.box(-33.36,39.82,.25,18.,1.41,4.22,blue)
    for i in range(7):
        u=-40.8+i*2.48
        s.box(u,40.59,.26,2.14,.28,3.7,FRAME)
        s.box(u,40.8,.66,1.92,.25,2.98,(0x44869e,0x21699b))
        s.box(u,40.96,1.4,.19,.16,.64,SILVER)
    s.box(-33.36,41.4,4.36,19.1,4.07,.61,SILVER,ice)
    s.box(-33.36,43.43,4.34,18.72,.23,.24,COOL)
    # Mechanical plant on the rear service wing. Leave the shark pavers
    # clear and keep the filters away from the roof's central valley.
    for u in (11,19):
        roof_plant(s,u,-28.57,15.73,6.56,6,1.32,1)
    s.finish()


PAVER = (0xadaaa3, 0x354052)
BLUE = (0x52849b, 0x214365)
LENS = (0xc8e2df, 0x86c2cd)


def ramp(s, a, b, width, piers=False, rail=True):
    """A pair of sloping curbs on a continuous deck. Clear of the train cut."""
    x, y, z = a
    dx, dy, dz = np.subtract(b, a)
    length = math.hypot(dx,dy)
    def point(t, side, h):
        return (x+dx*t-dy*side/length, y+dy*t+dx*side/length, z+dz*t+h)
    half = width/2
    s.face(point(0,-half,0), point(1,-half,0), point(0,half,0), PAVER)
    s.face(point(0,half,-.82), point(1,half,-.82), point(0,-half,-.82), FRAME)
    for i in (-1,1):
        edge = half*i
        s.face(point(0,edge,-.82),point(1,edge,-.82),point(0,edge,.13),SILVER)
        if rail is False or (isinstance(rail, tuple) and i not in rail):
            continue
        for h, tone in ((.16,FRAME),(1.05,SILVER)):
            s.face(point(0,edge,h),point(1,edge,h),point(0,edge,h+.2),tone)
            s.face(point(0,edge,h+.2),point(1,edge,h+.2),
                   point(0,edge-i*.28,h+.2),tone)
        for j in range(max(1,round(length/3.75))):
            u,v,w = point(j/max(1,round(length/3.75)),edge,0)
            s.box(u,v,w,.25,.25,1.25,FRAME, FROST)
            if j%3==0:
                s.box(u,v,w+.66,.37,.37,.39,WARM)
        if piers:
            for j in range(math.ceil(length/12)):
                u,v,w = point((j+.41)/math.ceil(length/12),edge*.64,0)
                if w>1.62:
                    s.box(u,v,0,1.21,1.3,w-.58,GRAVEL)
                    s.box(u,v,w-1.23,1.71,2.1,.66,SILVER)
    n = max(1,round(length/2))
    for i in range(n):
        t = (i+.5)/n
        s.face(point(t,-half,.14),point(t,half,.14),
               point(t+.21/length,-half,.14),GRAVEL)


def tower_terrace(mesh, placement):
    """John St footbridge approaches, PATH and the visitor gallery.

    Follow the two existing pedestrian routes, retaining the original
    bridge deck and the five surveyed SkyWalk spans. Grade, cladding,
    stair counts and ground-level rooms are illustrative.
    """
    s = Panels(mesh, placement, 0,0)
    north = [(-74,-92,10.4),(-74.9,-110,9.2),(-76.2,-122,7.04),
             (-72.6,-148.6,3.29),(-67.5,-157.9,2.12),(-57,-173,.24)]
    south = [(-73.88,-37.9,10.4),(-73.88,-29,10.4),(-73.2,-7,6.16),
             (-71.4,16.3,1.23),(-71.4,23,.24)]
    for line,w in ((north,9.74),(south,10.52)):
        for a,b in zip(line,line[1:]):
            rails = False if a[1]==-37.9 else (-1,) if a[1]==-110 else True
            ramp(s,a,b,w,True,rails)
        for x,y,z in line[1:-1]:
            s.box(x,y,z-1.1,w*.95,3.45,.95,GRAVEL,PAVER)
    # A second branch follows path 84. The white split support stands to
    # the west, in the park entrance, not in the convention centre portal.
    west = [(-78,-117,8.01),(-83,-132,5.95),(-83,-166,1.),(-83,-177,.23)]
    for a,b in zip(west,west[1:]):
        ramp(s,a,b,5.78,True,(-1,) if a[1]==-117 else True)
    # Both white frames flare to carry a display with separate channel
    # letters. Use the face in clock/marquees.js for the pixels.
    sign = -83
    for u in (sign-5.82,sign+5.82):
        s.box(u,-168,0,1.02,1.28,3.65,SILVER)
        for direction in (-1,1):
            for step in range(5):
                f = step/5
                g = (step+1)/5
                x0,x1 = u+3*direction*f*f,u+3*direction*g*g
                z0,z1 = 3.22+3.5*f,3.22+3.5*g
                for v in (-168.57,-167.44):
                    s.face((x0-.46,v,z0),(x1-.46,v,z1),
                           (x0+.46,v,z0),FROST)
                for off in (-.45,.45):
                    s.face((x0+off,-168.57,z0),(x1+off,-168.57,z1),
                           (x0+off,-167.44,z0),SILVER)
    s.box(sign,-168,6.45,19.03,1.45,4.34,FRAME,SILVER)
    for height in (6.25,10.77):
        s.box(sign,-168,height,19.46,2,.3,FROST)
    for u in (sign-8,sign-4,sign,sign+4,sign+8):
        s.box(u,-167.18,6.58,.26,.42,4.18,GRAVEL)
    for x in (sign-8,sign,sign+8):
        s.box(x,-169,6.04,.44,.35,.27,WARM)
    # Lower service gallery within survey 461081, including its exposed
    # rear wall above the rail line. The walkway joins the bridge's landing.
    s.box(-3,-32.55,.02,120.5,12.4,9.16,FRAME,GRAVEL)
    s.box(-5.35,-32.22,9.12,128.1,13.24,1.24,SILVER,PAVER)
    s.box(-64.42,-33.44,9.49,8.85,9.62,.86,SILVER,PAVER)
    for z in (2.7,6.11,8.88):
        s.box(-3,-38.92,z,120.31,.6,.35,VENT)
    for i in range(21):
        u = -62.3+i*5.95
        s.box(u,-38.82,0,.36,.55,9.3,GRAVEL)
        s.box(u,-26.23,.66,5.91,.41,7.96,BLUE)
        s.box(u,-25.94,.7,.39,.3,8.39,SILVER)
        s.box(u+1.29,-25.95,7.68,1.92,.28,.55,LENS if i%4 else WARM)
        if i%2 == 0:
            s.box(u,-37.23,10.24,.41,.44,4.31,FRAME)
            s.box(u,-31.99,14.5,.48,11.04,.33,FROST)
        for v in (-36.88,-26.71):
            s.box(u,v,10.26,.27,.29,4.42,SILVER)
        s.box(u+1,-31.82,14.66,5.88,10.93,.31,
              (0x7297a5,0x37516b) if i%3 else (0x648f9f,0x3c5969))
        s.box(u-1.94,-31.84,14.73,.23,11.12,.53,SILVER)
    for v in (-37.45,-26.4):
        s.box(-1.7,v,14.41,125.42,.38,.59,FRAME,SILVER)
        s.box(-1.7,v,14.81,125.42,.44,.19,LENS)
    # Two tapering wings beside the tower's three legs. Offset the window
    # bays from the roof edge and end them before the entry pavilion.
    for side in (1,-1):
        for i in range(6):
            w = 25.6-3.15*i
            u = side*(26.2+w*.5)
            v = -23.91+3.44*i
            h = 10.56-.47*i
            s.box(u,v,0,w,3.53,h,BLUE,VENT)
            s.box(u,v,h,w+.42,3.44,.45,FRAME,(0x8db1c1,0x375b73))
            s.box(u,v+1.62,h+.27,w+.87,.24,.36,FROST)
            s.box(u+side*w*.5,v,.46,.54,.42,h-.23,SILVER)
            s.box(u+side*w*.5,v+1.12,h-1.46,.31,1.01,.43,WARM)
            for k in range(3,int(w),3):
                s.box(u+(k-w*.5),v+1.89,.51,.26,.29,h-.4,FRAME)
    # PATH turns south and back east to the SkyWalk at the convention
    # centre. Match the floor elevation and cover the change in direction.
    link = [(58.4,-32.2,10.4),(67.1,-30.6,10.29),(86.9,-19,10.13),
            (108,-26,9.87),(119,-24,9.75),(126.04,-21.22,9.75)]
    for a,b in zip(link,link[1:]):
        ramp(s,a,b,6.12,False)
        x,y,z = a
        dx,dy = b[0]-x,b[1]-y
        length = math.hypot(dx,dy)
        s.beam(a[:2],b[:2],z+3.96,6.82,.48,SILVER,BLUE)
        count = max(1, round(length/3.6))
        for j in range(count):
            t=j/count
            u,v=x+t*dx,y+t*dy
            for d in (-1,1):
                s.box(u-2.89*d*dy/length,v+2.89*d*dx/length,z-.32,
                      .29,.29,4.65,SILVER)
            if j%3==0 and u<116:
                s.box(u,v,0,1.44,1.44,z-.55,VENT)
    for u,v,z in link[1:-1]:
        s.box(u,v,z-.95,6.51,6.44,.9,VENT,PAVER)
        s.box(u,v,z+3.84,6.67,6.66,.66,SILVER,BLUE)
        s.box(u,v,z+4.47,2.36,2.4,.35,COOL)
    s.finish()

"""Signature architecture for the moving Toronto camera.

The 2 m City survey fixes each site. Retain mapped podiums wherever possible
and replace only the upper plates, then emit stepped volumes directly
into the same day/night atlas as the rest of the city. See LANDMARKS.md.
"""
import math

import numpy as np


# Footprint IDs come from the Toronto Building Outline layer. The Gooderham
# wedge shares its export block with five neighbours so identify its roof,
# not the generated group number, in the east/south metre grid.
NEW_HALL = 'City tower 458176'
OLD_HALL = 'City tower 461026'
SOUTH_BAY = 'CIBC Square · 81 Bay'
NORTH_BAY = 'CIBC Square · 141 Bay'
CANADA = 'Concord Canada House'
SKY = 'SkyTower at Pinnacle One Yonge'
# The two room types use authored light groups and trim. They bypass the
# legacy per-pane colour pass and its extra luminous outlines in orbit.glsl.
RESIDENTIAL, OFFICE = 25, 26
PODIUM = {CANADA: 32, SKY: 22, SOUTH_BAY: 24, 'Survey block 461283': 24,
          NORTH_BAY: 30}


def on_podium(x, y):
    """Keep the park generator's tree trunks out of the civic lobby."""
    from orbit_roofs import local
    u, v = local(x, y, 254, -1214)
    return (abs(u) < 49 and abs(v-2) < 44) or (abs(u) < 34 and 44 <= v < 121)


def reserve(mesh, name, heights, x, y):
    """Keep towers out of the generic wall and rooftop equipment passes."""
    from orbit_harbour_square import PARCELS
    if name in PODIUM:
        replace = heights > 100
        base = PODIUM[name]
    elif name in (NEW_HALL, OLD_HALL) or name in PARCELS:
        replace = heights > 0
        base = 0
    elif name.startswith('City block ') and 1011 < x.max() and x.min() < 1054:
        replace = ((heights == 30) & (x >= 1013) & (x <= 1053) &
                   (y >= -657) & (y <= -631))
        base = 0
    else:
        return heights
    if not replace.any():
        return heights
    if not hasattr(mesh, 'signature_roofs'):
        mesh.signature_roofs = np.zeros((2000, 2000), bool)
    mesh.signature_roofs[((y[replace]+2000)//2).astype(int),
                         ((x[replace]+2000)//2).astype(int)] = True
    return np.where(replace, base, heights)


class Model:
    """One byte per cell while drawing. Expand to paired RGBA just once."""
    def __init__(self, width, depth, height, unit=1):
        self.unit = unit
        self.ink = [(0, 0)]
        self.rooms = ()
        self.cells = np.zeros((height, depth, width), np.uint8)
        j, i = np.indices((depth, width))
        self.x = (i + .5 - width/2)*unit
        self.y = (j + .5 - depth/2)*unit

    def colour(self, day, night):
        self.ink.append((day, night))
        return len(self.ink)-1

    def emit(self, mesh, placement, x, y, z=0, yaw=-16, underside=False, *, role=1, fixtures=None):
        rgba = np.zeros((2, len(self.ink), 4), np.uint8)
        for i, pair in enumerate(self.ink[1:], 1):
            for j, colour in enumerate(pair):
                rgba[j, i] = (colour >> 16, (colour >> 8) & 255, colour & 255, 255)
        night = rgba[1][self.cells]
        if self.rooms:
            # Use the same short spill as Harbour Square. It can only reach
            # cells on the same outward-facing wall as a lit room.
            from fourth_night import _fixture_spill
            lit = np.isin(self.cells, self.rooms)
            night[lit, 3] = 254
            spill = night.copy()
            _fixture_spill(spill, self.unit)
            night[..., :3] += np.rint(.65*(spill[..., :3]-night[..., :3])).astype(np.uint8)
        if fixtures is not None:
            # Fixed exterior lights keep their own ink, independent of the
            # rooms and their spill. Both atlases use the same surface.
            mask, rgb = fixtures
            night[mask, :3] = rgb
        mesh.voxel(rgba[0][self.cells], night,
                   placement(x, y, z, yaw, self.unit), role, underside=underside)


def city_hall(mesh, placement):
    """Revell's two inward-facing crescents and the elevated council chamber."""
    model = Model(104, 124, 96)
    x, y, a, c = model.x, model.y, model.cells, model.colour
    stone, rib = c(0xb7b8b6, 0x263549), c(0xd8d9d2, 0x394b61)
    shadow, trim = c(0x7e919b, 0x23334d), c(0xb0babc, 0x374965)
    glass, sky = c(0x38617a, 0x122939), c(0x7199ab, 0x263b56)
    warm, cool = c(0x628292, 0xf3c991), c(0x90afbc, 0xa6d2f3)
    plant, sage = c(0x638451, 0x192e31), c(0x93a367, 0x273c35)
    cap, shell = c(0x909da3, 0x28374e), c(0xc0c6c7, 0x374d65)
    copper, lamp = c(0x738680, 0x293e48), c(0xf5ddac, 0xffca7b)
    r = np.hypot(x, y)
    phi = np.rad2deg(np.arctan2(y, x))
    # Council Chamber and its public green podium. A broad forecourt
    # separates the southern steps from the arches on the reflecting pool.
    deck = (abs(x) < 47) & (abs(y-2) < 42)
    lobby = (abs(x) < 44) & (abs(y-2) < 39)
    a[:9, lobby] = glass
    a[:9, lobby & ((x % 6 < 1) | (y % 6 < 1))] = stone
    a[5:7, lobby & (y > 38) & (x % 6 > 1)] = warm
    a[9:11, deck] = trim
    a[10, deck & (abs(x) < 8) & (y > 22)] = cap
    beds = deck & (y > 26) & (y < 42) & (abs(x) > 8) & (abs(x) < 45)
    a[10, beds & (y % 5 < 4)] = plant
    a[10, beds & (y % 5 < 4) & (abs(x) % 11 < 5)] = sage
    a[11, deck & (y > 42) & (x % 10 < 1)] = lamp
    # Treads descend from the planted terraces on either side of the entry.
    for k in range(10):
        a[:k+1, (abs(x) > 5) & (abs(x) < 9) & (y >= 44) & (y < 60-k*1.6)] = stone

    # Keep the City survey's unequal roof elevations and tapered tips.
    # The glass changes only along the inner wall. Fins run the full height
    # of the outer concrete face and terminate at the edge of the parapet.
    for azimuth, arc, height, outer in [(199, 57, 78, 42), (-20, 67, 96, 44)]:
        span = abs((phi-azimuth+180) % 360-180)/arc
        wall = (span < 1) & (r < outer-4*span**5) & (r > 27+4*span**6)
        inside = wall & (r < 34) & (span < .963)
        fins = wall & (r > 36) & (phi % 4 < 1.65)
        a[10:height, wall] = stone
        a[10:height-2, fins] = rib
        a[height-2:height-1, wall] = shadow
        a[height-1, wall] = trim
        a[height-1, wall & (r > 30) & (r < outer-2) & (span < .92)] = cap
        a[height-1, wall & (r > 33) & (r < 36) & (span < .81)] = copper
        bay = np.floor(phi/5).astype(int)
        for k, z in enumerate(range(12, height-3, 3)):
            lights = (bay*31 + k*17 + (bay//3)*11) % 29
            a[z:z+2, inside] = glass
            a[z:z+2, inside & (lights < 16)] = sky
            a[z:z+2, inside & (lights < 6)] = cool if k % 3 else warm
            a[z+2, inside] = shadow
    # The chamber is supported on a central pier. The lower lid flares
    # outward, leaving a shadowed reveal below the curved silver cap.
    a[11:17, r < 7] = shadow
    for z, radius in enumerate((9, 14, 18, 21, 23, 24, 24, 23, 22, 20, 17, 13, 7), 14):
        a[z, r < radius] = cap if z < 19 else shell
        if z == 19:
            a[z, r < radius] = copper
            a[z, (r < radius) & (phi % 9 < 6)] = warm
        if z >= 21:
            a[z, (r < radius) & (phi % 15 < 1.65)] = trim
    a[27, r < 4] = copper
    model.emit(mesh, placement, 254, -1214, underside=True)

    # The plaza is paved up to the existing Toronto sign and reflecting pool.
    # A thin relief above the terrain avoids changing soil colours in parks.
    paving = Model(66, 78, 1)
    stone = paving.colour(0xa7a8a5, 0x1c2634)
    joints = paving.colour(0x929a9d, 0x192330)
    edge = paving.colour(0xbcb9b0, 0x2e3a44)
    paving.cells[:] = stone
    paving.cells[0, (paving.x % 6 < 1) | (paving.y % 6 < 1)] = joints
    paving.cells[0, abs(paving.x) > 30] = edge
    # Sink the slab into the terrain so only a quarter metre is exposed.
    matrix, centre = placement(254, -1214, -.75, -16, 1)
    offset = np.array([0, 82, 0]) @ matrix+centre
    paving.emit(mesh, placement, *offset)


def clock_faces(mesh, placement, centre):
    """Four outward-facing dials. U points right and V down on each face."""
    resolution = 48
    row, col = np.indices((resolution, resolution))
    x, y = (col+.5)/6-4, (row+.5)/6-4
    radius, angle = np.hypot(x, y), np.arctan2(y, x)
    border = radius > 3.04
    hours = (radius > 2.32) & (abs(np.sin(angle*6)) < .33)
    minutes = (radius > 2.85) & (abs(np.sin(angle*30)) < .53)
    dial = np.zeros((2, resolution, resolution, 3), np.uint8)
    for face, paper, casing, rim in zip(dial, [(248, 236, 201), (255, 191, 101)],
                                      [(168, 119, 90), (82, 52, 46)],
                                      [(217, 180, 123), (187, 113, 61)]):
        face[:] = paper
        face[hours | minutes | (radius < .22)] = (38, 34, 34)
        face[border] = casing
        face[(radius > 3.04) & (radius < 3.24)] = (39, 34, 38)
        face[(radius >= 3.24) & (radius < 3.59)] = rim
    first = mesh.atlas([f.reshape(-1, 3) for f in dial])
    matrix, offset = placement(*centre, 0, -16, 1)
    quads = []
    for u, v in [(0, 1), (-1, 0), (0, -1), (1, 0)]:
        origin = np.array([-10+6.25*u, 37+6.25*v, 63])
        right = np.array([4*v, -4*u, 0])
        quads.append([origin-right+[0, 0, 4], origin+right+[0, 0, 4], origin-right-[0, 0, 4]])
    mesh.append(np.asarray(quads) @ matrix+offset, resolution, resolution, first, 16)


def old_city_hall(mesh, placement):
    """Old City Hall's gabled courtyard and the clock aligned with Bay Street."""
    model = Model(94, 94, 88)
    x, y, a, c = model.x, model.y, model.cells, model.colour
    stone, brown = c(0xc9956e, 0x694331), c(0x985c43, 0x452e2a)
    trim, brick = c(0xe2c29c, 0xa9693f), c(0xab7259, 0x54362e)
    slate, edge = c(0x46525b, 0x141c2a), c(0x617074, 0x253442)
    window, lit = c(0x344b57, 0x131e2c), c(0x728389, 0xf0b16a)
    shade, copper = c(0x322f32, 0x0f151c), c(0x5a847b, 0x33565a)
    d = np.maximum(abs(x), abs(y))
    along = np.where(abs(x) > abs(y), y, x)
    walls = (d > 24) & (d < 43)
    a[:29, walls] = stone
    for z in (0, 4, 10, 17, 24, 28):
        a[z, walls] = brown
        a[z+1, walls] = trim
    # Round-topped window bays surround the central courtyard.
    for z in (6, 12, 19):
        bays = walls & (along % 6 < 4)
        a[z:z+4, bays] = window
        a[z:z+4, bays & ((along//6+z) % 4 == 1)] = lit
        a[z+4, bays & (along % 6 > 1) & (along % 6 < 3)] = window
    for k in range(11):
        a[29+k, abs(d-33.5) < 10-k*.85] = edge if k in (0, 10) else slate
        gable = (abs(x-4) < 12-k) & (y > 33) & (y < 45)
        a[29+k, gable] = stone
        a[29+k, gable & (abs(x-4) % 4 < 2) & (k < 6)] = shade
    for u in (-36, 36):
        for v in (-36, 36):
            dx, dy = x-u, y-v
            tower = np.maximum(abs(dx), abs(dy))
            a[:34, tower < 9] = brick
            a[6:28, (tower < 9) & (abs(dx+dy) % 5 < 2)] = window
            a[16:18, tower < 9] = stone
            a[28:31, tower < 9] = trim
            for k in range(14):
                a[34+k, tower < 9-k*.58] = edge if k in (1, 13) else slate
    # The wall is offset from the main entry. Four faces on its square
    # shaft share a single dial texture. The hands use Toronto civil time.
    dx, dy = abs(x+10), abs(y-37)
    r = np.maximum(dx, dy)
    a[:46, r < 8] = brick
    a[46:74, r < 6] = stone
    for z in (5, 12, 20, 27, 36, 45, 50, 58, 67, 72):
        a[z, r < (9 if z < 46 else 7)] = trim
    for z in (31, 39, 51, 68):
        void = (r < (8 if z < 46 else 6)) & (np.minimum(dx, dy) % 4 < 2)
        a[z:z+(4 if z == 68 else 6), void] = shade
    for k in range(14):
        a[74+k, r < 8-.55*k] = copper if k == 13 else slate
    for sx in (-1, 1):
        for sy in (-1, 1):
            pin = (abs(x+10-sx*6) < 1.5) & (abs(y-37-sy*6) < 1.5)
            a[70:76, pin] = brick
            a[76:78, pin] = slate
    slit = (np.minimum(dx, dy) > 1) & (np.minimum(dx, dy) < 3) & (r < 8)
    for z in (5, 13, 21):
        a[z+2:z+6, slit] = window
    for side in (-1, 1):
        portal = (abs(x-4-4*side) < 3) & (y > 35) & (y < 45)
        a[:10, portal] = shade
        a[10:12, portal & (abs(x-4-4*side) < 2)] = window
    centre = (432, -1119)
    model.emit(mesh, placement, *centre)
    clock_faces(mesh, placement, centre)


def flatiron(mesh, placement):
    """Gooderham Building. Half-metre cells keep the narrow corner readable."""
    model = Model(84, 32, 60, .5)
    x, y, a, c = model.x, model.y, model.cells, model.colour
    brick, shade = c(0xb65133, 0x703322), c(0x803c2b, 0x381f22)
    trim, sand = c(0xd78257, 0x9d4b2b), c(0xe3b991, 0xcd7942)
    pane, glow = c(0x29445a, 0x132536), c(0x647788, 0xffba67)
    slate, rail = c(0x43515b, 0x19212f), c(0x232830, 0x0c141f)
    copper, highlight = c(0x4e9382, 0x2b4b4c), c(0x85b39c, 0x557067)
    r = np.hypot(x-16, y)
    width = 4.2-.108*x
    body = (x > -19) & (x < 16) & (abs(y) < width)
    wall = body | (r < 3.15)
    a[:36, wall] = brick
    a[:4, wall] = shade
    bay = np.where(x < 14, (x+19) % 3.5, (np.arctan2(y, x-16)*3.5) % 3.)
    for z in (4, 12, 20, 28):
        a[z-1, wall] = sand
        a[z, wall] = trim
        windows = wall & (bay < 2) & (x > -18)
        a[z+1:z+6, windows] = pane
        a[z+1:z+5, windows & ((x//3.5+z//8) % 3 == 1)] = glow
        a[z+6, windows & (bay > .5) & (bay < 1.5)] = pane
    a[35, wall] = shade
    a[34, wall & (bay < .5)] = brick
    a[36, (x < 16) & (x > -19.5) & (abs(y) < width+.5)] = sand
    for k in range(10):
        roof = (x > -19+k*.17) & (x < 16) & (abs(y) < width-.18*k)
        a[37+k, roof] = slate
        if k < 6:
            dormer = body & ((x+19) % 4.5 < 2) & (abs(y) > width-2)
            a[37+k, dormer] = sand if k == 5 else pane
    # The metal cone is crowned by a short finial.
    a[36:44, r < 3.15] = trim
    a[37:43, (r < 3.15) & (bay < 2)] = pane
    for k in range(14):
        a[44+k, r < 3.7-.24*k] = highlight if k % 5 == 0 else copper
    a[58:, r < .5] = rail
    for k in range(4):
        z = 4+8*k
        landing = (abs(x+8) < 2.5) & (y > 4) & (y < 6.25)
        a[z, landing] = rail
        for step in range(8):
            a[z+step, landing & (abs(x+10-.5*step) < .4)] = rail
        a[z:z+3, landing & (y > 5.5) & (abs(x+8) > 1.75)] = rail
    model.emit(mesh, placement, 1034, -645.5, yaw=-27, underside=True)


def suites(model, face, along, seed, *, office=False):
    """One choice per suite, on the same fixed floors as the survey blocks.

    Each gap is the jamb between groups of two to four 2 m cells. The
    deterministic floor draw makes some floors busy and others fully dark.
    """
    from midnight_lighting import _hash

    if not model.rooms:
        warm = model.colour(0x698597, 0xe3bd8d)
        ivory = model.colour(0x8199a7, 0xf3dca9)
        cool = model.colour(0x7592a6, 0xa7cbdc)
        pale = model.colour(0x839ba9, 0xdde1da)
        model.rooms = (cool, pale, warm, ivory) if office else (warm, ivory, cool, pale)
    width = 10 if office else 8
    bay = np.floor_divide(along+64, width).astype(int) + 41*face
    jamb = ((along+64) % width) < 2
    floors = np.arange((len(model.cells)+1)//2)
    active = _hash(np.full_like(floors, seed), floors, 399421)
    chance = np.select([active < .14, active < .32, active < .69],
                       [0., .46, .29], .09)
    if not office:
        chance *= .87

    def light(row, mask, k):
        floor = k//2
        if not chance[floor]:
            return
        lit = mask & ~jamb & (_hash(bay, floor, seed) < chance[floor])
        tone = _hash(bay[lit], floor, seed+84011)
        row[lit] = np.take(model.rooms, np.searchsorted([.41, .68, .88], tone))

    return light


def cibc_square(mesh, placement, north):
    """Two offset roofs, folded glass and a single stepped diamond frame."""
    half_x, half_y, base, top = (43, 19, 30, 244) if north else (22, 38, 24, 242)
    model = Model(half_x, half_y, (top-base)//2, unit=2)
    x, y, c = model.x, model.y, model.colour
    lower = 224 if north else 220
    blue, sea = c(0x426076, 0x101e31), c(0x628198, 0x17273d)
    rail, joint = c(0x41596b, 0x10192b), c(0x91a9b5, 0x39516b)
    trim, alloy = c(0xb4c6cb, 0x455974), c(0x8d9ba6, 0x32415c)
    fan = c(0x566a79, 0x1d2d46)
    u, v = abs(x)/half_x, abs(y)/half_y
    end = u > v
    repeat_x, repeat_y = (2, 1) if north else (1, 2)
    fold_x, fold_y = abs((u*repeat_x) % 1-.5), abs((v*repeat_y) % 1-.5)
    across = np.where(end, x, y)
    face = 2*end + (across > 0)
    light = suites(model, face, np.where(end, y, x), 8101+int(north), office=True)
    side = np.where(end, half_x-abs(x), half_y-abs(y))
    short = x > 2 if north else y > -1
    notch = abs(x-2 if north else y+1) < 3
    ridge = np.where(end, fold_y, fold_x)
    # Trace the same fold around clipped corners. Cover the outer cell
    # and its one-step setback, never the deep wall between the two roofs.
    stroke = .047
    depth = 3+2*notch
    faces = ((fold_x, max(stroke, repeat_x/half_x), half_y-abs(y) <= depth),
             (fold_y, max(stroke, repeat_y/half_y), half_x-abs(x) <= depth))
    braces = np.zeros_like(model.cells, dtype=bool)
    for k, row in enumerate(model.cells):
        z = base+2*k
        cycle = (z+1-30)/48 % 1
        distance = ridge-abs(cycle-.5)
        inset = 2*(distance < 0) + notch*2
        valid = (side >= inset) & (u+v < 1.88) & (~short | (z < lower))
        bright = (distance > 0) ^ (cycle > .5) ^ (across < 0)
        row[valid] = blue
        row[valid & bright] = sea
        row[valid & notch] = rail
        frame = abs(distance) < stroke
        row[valid & frame & ~notch] = joint
        if k % 2:
            light(row, valid & ~frame & ~notch, k)
        if z in (lower-2, top-2):
            lid = valid & (short if z == lower-2 else ~short)
            row[lid] = trim
            row[lid & (side > 3)] = alloy
            vent = lid & (side > 5) & (x % 12 < 7) & (y % 10 < 6)
            row[vent] = fan
        # Carry the line through the recessed seam. Skip roof hardware
        # and occupied rooms, including the ones right beside the fold.
        metal = (row == joint) | (row == rail) | (row == blue) | (row == sea)
        for fold, width, skin in faces:
            braces[k] |= metal & skin & (abs(fold-abs(cycle-.5)) <= width)
    origin = (732, -331) if north else (762, -171)
    model.emit(mesh, placement, *origin, z=base, role=OFFICE,
               fixtures=(braces, (150, 201, 231)))


def half_leaf(x, h):
    """A stepped, symmetric half-leaf for the two-toned balcony guards."""
    # Start at the tip and trace one side in the facade's own coordinates.
    outline = [(0, 0), (4, 9), (9, 6), (7, 16), (12, 11), (14, 14),
               (18, 13), (16, 19), (19, 20), (10, 26), (11, 29),
               (1, 28), (1, 34), (0, 34)]
    inside = np.zeros_like(x, bool)
    for (x0, y0), (x1, y1) in zip(outline, outline[1:]):
        if min(y0, y1) <= h < max(y0, y1):
            inside ^= x < x0+(h-y0)*(x1-x0)/(y1-y0)
    return inside


def canada_house(mesh, placement, west):
    """Paired residential stacks with a shared leaf and two coloured caps."""
    centre = (-451, 171) if west else (-409, 133)
    width, depth, height = (24, 44, 232) if west else (42, 22, 204)
    model = Model(width//2+2, depth//2+2, (height-32)//2, unit=2)
    x, y, c = model.x, model.y, model.colour
    glass, shade = c(0x587387, 0x152238), c(0x455e71, 0x101c2f)
    grey, white = c(0x798b99, 0x1a2a40), c(0xc9cecf, 0x293c54)
    trim = c(0xa6b5bd, 0x394d69)
    cap = c(0x998bac, 0x495477) if west else c(0x6895c2, 0x466892)
    vent, grille = c(0x556875, 0x223146), c(0x8896a0, 0x34455b)
    end = abs(x)-width/2 > abs(y)-depth/2
    edge = np.maximum(abs(x)-width/2, abs(y)-depth/2)
    tangent = np.where(end, y, x)
    face = 2*end + (np.where(end, x, y) > 0)
    light = suites(model, face, tangent, 461096+int(west))
    balcony = (abs(y) if west else abs(x)) < 14
    # Express each guard on a single facade spanning both buildings.
    half = abs(x*.94+y*.34 + (-15 if west else 20))*.49
    for k, row in enumerate(model.cells):
        z = 32+2*k
        penthouse = z >= height-16
        profile = edge < (-2 if penthouse else 0)
        if not penthouse:
            profile |= balcony & (edge < 2)
        row[profile] = glass
        row[profile & (end ^ (tangent % 12 < 4))] = shade
        if penthouse:
            row[profile & (tangent % 8 < 2)] = trim
            if z in (height-6, height-4):
                row[profile] = cap
        elif k % 2 == 0:
            leaf = half_leaf(half, ((195-z) % 84)/2.4)
            row[profile] = grey
            row[profile & leaf] = white
        else:
            light(row, profile, k)
        if z in (height-18, height-2):
            row[profile] = trim
            row[profile & (edge < -3)] = grille
            row[profile & (edge < -5) & (x % 8 < 6) & (y % 10 < 7)] = vent
    model.emit(mesh, placement, *centre, z=32, role=RESIDENTIAL)


def cap_quads(vertices):
    """Tile the centrally symmetric dodecagon with 15 exact parallelograms.

    Each adjacent swap of the first six boundary vectors sweeps one tile.
    Reversing all six traces the opposite half of the roof. Use the same
    fixed-point corners as the curtain wall so there are no diagonal gaps.
    """
    edges = list(np.diff(vertices[:7], axis=0))
    for count in range(5, 0, -1):
        p = vertices[0].copy()
        for i in range(count):
            a, b = edges[i:i+2]
            yield (p, p+a, p+b)
            edges[i:i+2] = b, a
            p = p+b


def sky_tower(mesh, placement):
    """A stepped twelve-sided tower with four setbacks and a recessed top."""
    base, top = 22, 352
    model = Model(20, 25, (top-base)//2, unit=2)
    x, y, c = model.x, model.y, model.colour
    glazed = np.array([c(0x476073, 0x121e32), c(0x637f92, 0x1b2941),
                       c(0x516e82, 0x15243b), c(0x758d9d, 0x21314a)])
    fascia = c(0x8798a6, 0x19273c)
    silver, fin = c(0xbdc9ce, 0x374861), c(0xb2c8d2, 0x4a6785)
    grille, shell = c(0x576573, 0x192738), c(0x86959e, 0x2a3951)
    normals = np.radians(np.arange(0, 360, 30))[:, None, None]
    # Intersect the twelve half-planes at each setback. The sides, roof
    # and inside face of the parapet now share the very same stair steps.
    for limit, major, minor in [(66, 20, 25), (190, 19, 24), (284, 18, 22), (352, 17, 21)]:
        proj = (x/major)*np.cos(normals) + (y/minor)*np.sin(normals)
        face = np.argmax(proj, axis=0)
        u = np.radians(30*face)
        along = -x*np.sin(u)+y*np.cos(u)
        edge = (math.cos(math.pi/12)-np.max(proj, axis=0))*major
        mask = edge >= 0
        light = suites(model, face, along, 461331)
        colours = glazed[np.take([0, 2, 1, 3, 0, 1], face % 6)]
        for z in range(base, limit, 2):
            k = (z-22)//2
            row = model.cells[k]
            if z >= 346:
                row[mask & (edge < 2.)] = fin if z == 350 else silver
                plant = (abs(x) < 11) & (abs(y) < 13)
                if z == 346:
                    row[plant] = shell
                row[plant & (abs(x) < 3)] = silver if z < 350 else grille
                fans = np.hypot(abs(x)-7, abs(y % 8-4))
                if z == 348:
                    row[plant & (fans < 3)] = silver
                    row[plant & (fans < 2)] = grille
            elif z == 344:
                row[mask] = shell
            elif z >= 338:
                row[mask] = fascia
                row[mask & (abs(along) < 1.5)] = silver
            elif k % 2:
                row[mask] = colours[mask]
                light(row, mask, k)
            else:
                row[mask] = fascia
                row[mask & (face % 3 == 2)] = glazed[3]
        base = limit
    model.emit(mesh, placement, 982, -85, z=22, yaw=-20, role=RESIDENTIAL)


def build_landmarks(mesh, placement):
    before = mesh.offset
    city_hall(mesh, placement)
    old_city_hall(mesh, placement)
    flatiron(mesh, placement)
    for first in (True, False):
        cibc_square(mesh, placement, first)
        canada_house(mesh, placement, first)
    sky_tower(mesh, placement)
    print(f'Architectural models: {mesh.offset-before:,} atlas texels', flush=True)

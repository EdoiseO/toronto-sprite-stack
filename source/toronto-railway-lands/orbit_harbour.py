"""Small moving models for Toronto's inner harbour.

Service and seasons: toronto.ca/explore-enjoy/toronto-island-ferries/ferry-routes-schedules/
Airport crossing: billybishopairport.com/to-from/ferry/
The landings follow the local City shoreline survey. Curves and the repeating
timetable are illustrative. They are not live vessel positions or navigation data.
"""
import math

import numpy as np

from district_waterfront import WEST, NORTH, piers_mask, water_mask

# A separate, slower pass through the same 241 rows as the street traffic.
PERIOD = 720
REVERSE, SEASONAL, SAIL = 256, 1024, 2048
WAKE = 32768  # high bit of quad role, uses the same pose column as its hull

# World east / south metres, from the city to each island. Endpoints give
# the centre of a stationary hull, set back from the gangway by half its length.
# Centre and Ward's berths are just beyond the camera crop but still in the
# original water survey. The boats can leave the frame without teleporting.
ROUTES = {
    'Hanlan': [(941, 357), (968, 407), (895, 500), (405, 963),
               (73, 1461), (-92, 1616)],
    'Centre': [(976, 297), (1010, 362), (989, 566), (801, 1420),
               (762, 1940), (752, 2174), (751, 2237)],
    'Ward': [(1019, 273), (1063, 358), (1558, 654), (2158, 977),
             (2311, 1114), (2361, 1191)],
    'Airport': [(-826.25, 1008), (-773.75, 1078)],
}


def path(points, progress):
    """Round the bends, then sample by distance along the channel."""
    p = np.asarray(points, float)
    for _ in range(5):
        a = p[:-1]*.75+p[1:]*.25
        b = p[:-1]*.25+p[1:]*.75
        p = np.vstack((p[0], np.stack((a, b), axis=1).reshape(-1, 2), p[-1]))
    dist = np.r_[0., np.cumsum(np.hypot(*np.diff(p, axis=0).T))]

    def at(s):
        return np.stack([np.interp(s, dist, a) for a in p.T], axis=-1)
    travel = progress*dist[-1]
    dx, dy = (at(travel+5)-at(travel-5)).T
    return at(travel), np.arctan2(-dx, dy)


def crossing(points, phase, airport=False):
    # The airport shuttle takes 90 seconds to cross. Island crossings are
    # compressed to show the whole round trip in twelve minutes.
    t = (phase*(6 if airport else 2)) % 2
    pause = .125 if airport else .045
    leg = np.clip(((t % 1)-pause)/(1-2*pause), 0., 1.)
    q = np.minimum(leg, 1.-leg)
    ramp = .15
    d = np.where(q<ramp, q*q/(2*ramp), q-ramp/2)/(1-ramp)
    forward = np.where(leg < .5, d, 1-d)
    returning = t >= 1
    xy, heading = path(points, np.where(returning, 1-forward, forward))
    flags = np.rint(np.minimum(1., q/ramp)*255).astype(int)
    return xy, heading, flags | (returning*REVERSE)


def tack(phase, centre, radii, yaw):
    angle = 2*np.pi*phase
    c, s = np.cos(angle), np.sin(angle)
    a = math.radians(yaw)
    r = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    xy = centre + (np.stack((c, s), axis=1)*radii) @ r
    dx, dy = ((np.stack((-s, c), axis=1)*radii) @ r).T
    speed = np.rint(255*np.hypot(dx, dy)/max(radii)).astype(int)
    return xy, np.arctan2(-dx, dy), speed | SAIL | SEASONAL


def courses(t):
    for name, phase in zip(ROUTES, (.16, .80, .04, .06)):
        xy, heading, flags = crossing(ROUTES[name], t+phase, name == 'Airport')
        if name in ('Hanlan', 'Centre'):
            flags |= SEASONAL
        yield name, xy, heading, flags
    for i, (phase, centre, radii, yaw) in enumerate((
            (.24, (-136, 798), (245, 102), -8),
            (.78, (347, 756), (174, 79), -9),
            (.44, (555, 1161), (180, 105), 26))):
        yield 'Sail'+str(i), *tack(t+phase, centre, radii, yaw)


# Paired daylight and night tones. Cabin windows and marker lamps stay lit.
PALETTE = np.array([
    [(0, 0, 0), (0, 0, 0)],
    [(27, 52, 75), (11, 19, 36)],       # navy hull
    [(239, 239, 222), (78, 94, 118)],   # white paint
    [(215, 63, 44), (143, 48, 33)],     # red trim
    [(74, 127, 150), (248, 176, 90)],   # warm windows
    [(84, 98, 111), (32, 42, 61)],      # steel deck
    [(151, 170, 175), (43, 56, 71)],    # silver
    [(248, 215, 161), (252, 225, 164)], # lamp
    [(28, 162, 178), (19, 78, 104)],    # turquoise
    [(211, 178, 130), (69, 62, 65)],    # timber
    [(246, 173, 56), (146, 83, 43)],    # gold
], np.uint8)


def voxel(mesh, image, transform, role):
    # Geometry is built at half-metre pitch. +Y is forward for moving models.
    def rgba(plane):
        return np.concatenate(
            [PALETTE[image, plane], (image[..., None] != 0).astype(np.uint8)*255], axis=3)
    mesh.voxel(rgba(0), rgba(1), transform, role, underside=True)


def ferry(airport=False):
    """Double-ended passenger boat and open-deck electric airport shuttle.

    The 39 m and 29 m model lengths approximate the two reference hulls.
    tsb.gc.ca/eng/rapports-reports/marine/2022/m22c0231/m22c0231.html
    canalmarine.com/vessels/marilyn-bell-i/
    """
    if airport:
        v = np.zeros((21, 58, 23), np.uint8)
        v[:3] = 1
        v[2:4] = 5
        v[4, :, 4:21:7] = 2
        for x in (0, 18):
            v[2:6, :, x:x+5] = 8
            v[6:12, 9:49, x:x+5] = 2
            v[8:11, 11:47, x:x+5] = 4
            v[8:11, 14:47:4, x:x+5] = 2
            v[11:13, 8:50, x:x+5] = 6
            v[6, 1:57:55, x+2] = 7
        v[12:14, 23:35] = 2
        v[14:18, 24:34, 2:21] = 4
        v[14:18, 24:34, 2:21:6] = 2
        v[18, 23:35, 1:22] = 8
        v[19:, 28:30, 11] = 7
        return v

    v = np.zeros((26, 78, 24), np.uint8)
    v[:3] = 1
    v[3] = 3
    v[4] = 2
    v[5:10, 7:-7, 1:-1] = 4
    v[5:10, 7:-7:5, 1:-1] = 2
    v[5:10, (7, -8), 1:-1:7] = 2
    v[10, 3:-3] = 2
    v[11, 3:-3] = 9
    v[12:15, 4:-4, (0, -1)] = 2
    v[12:17, 8:-8:6, 1:-1:21] = 2
    v[12:17, 25:-25, 7:-7] = 2
    v[15:17, 26:-26, 7:-7] = 4
    v[17, 7:-7] = 2
    v[18, 7:-7] = 6
    v[19:24, 37:41, 10:14] = 3
    v[24, 37:41, 10:14] = 1
    for end in (v, v[:, ::-1]):
        for i in range(8):
            w = (9-i)//2
            end[:, i, :w] = 0
            end[:, i, -w:] = 0
        end[18:20, 10:18, 5:-5] = 2
        end[20:23, 10:18, 5:-5] = 4
        end[20:23, 10:18, 6:-5:4] = 2
        end[23, 9:19, 4:-4] = 2
        end[24:26, 14, 11] = 7
        end[5:7, 2:6, (5, -6)] = 2
        end[7, 2, (5, -6)] = 7
        end[12:15, 17:20, (0, -1)] = 3
        end[13, 18, (0, -1)] = 2
    return v


def sailboat(stripe):
    v = np.zeros((37, 28, 9), np.uint8)
    v[:2] = 1
    v[2] = stripe
    v[3] = 2
    for i in range(10):
        w = (i+1)//3
        if w:
            v[:, -10+i, :w] = 0
            v[:, -10+i, -w:] = 0
    v[4:6, 7:18, 2:7] = 2
    v[4, 8:17, 2:7] = 4
    v[5:36, 15, 4] = 6
    v[36, 15, 4] = 7
    for z in range(7, 36):
        width = round(12*(36-z)/29)
        for j in range(width):
            v[z, 14-j, 4-j//4] = stripe if z in (10, 11) else 2
        if z < 29:
            v[z, 17:17+round(9*(29-z)/22), 5] = 2
    return v


def docks(mesh, placement):
    """Gangways, side rails, canopies and illuminated bollards at the slips."""
    for name, points in ROUTES.items():
        xy, headings = path(points, np.array([0., 1.]))
        for end in (0, 1):
            airport = name == 'Airport'
            depth = 54 if airport else 35 if end else 24
            angle = headings[end] + end*math.pi
            # The landing extends landward from the tip of its boarding ramp.
            at = xy[end] - np.array([-math.sin(angle), math.cos(angle)])*(
                (16.75 if airport else 20.5)+depth/2)
            h = depth*2
            v = np.zeros((16, h, 24), np.uint8)
            v[2:4] = 5 if airport else 9
            v[:2, 1:h:12, 1:24:7] = 5
            v[4:6, :, (0, -1)] = 6
            v[6:8, -3, (0, -1)] = 7
            v[4, -4:, 2:-2] = 6
            v[4:13, 2:h//2:9, (1, -2)] = 5
            v[11:13, 2:h//2:9, (1, -2)] = 7
            v[13, :h//2] = 8 if airport else 3
            v[14, :h//2, 1:-1] = 6
            v[15, :h//2, 8:-8] = 2
            voxel(mesh, v, placement(*at, 0., math.degrees(angle), .5), 1)


def validate(routes, hulls):
    """Check each swept hull against piers, land and every other vessel."""
    wet = (np.asarray(water_mask()) > 0) & (np.asarray(piers_mask()) == 0)
    neighbours = []
    # Interpolate the two direction vectors before normalizing, as in WebGL.
    def samples(values):
        f = np.arange(12)/12
        return (values[:-1, None]*(1-f)+values[1:, None]*f).ravel()
    for (name, positions, heading, _), model in zip(routes, hulls):
        beam, length = model.shape[2]*.5, model.shape[1]*.5
        x, y = map(samples, positions.T)
        c, s = samples(np.cos(heading)), samples(np.sin(heading))
        mag = np.hypot(c, s)
        c, s = c/mag, s/mag
        u, v = np.meshgrid(np.linspace(-beam/2, beam/2, math.ceil(beam)+1),
                           np.linspace(-length/2, length/2, int(length)+1))
        edge = (abs(u) >= beam/2) | (abs(v) >= length/2)
        dx, dy = u[edge], v[edge]
        col = x[:, None] + np.outer(c, dx)-np.outer(s, dy)
        row = y[:, None] + np.outer(s, dx)+np.outer(c, dy)
        assert wet[np.rint(row-NORTH).astype(int), np.rint(col-WEST).astype(int)].all(), name
        for other, ox, oy, radius in neighbours:
            assert np.min(np.hypot(x-ox, y-oy)) > math.hypot(beam, length)/2+radius, (name, other)
        neighbours.append((name, x, y, math.hypot(beam, length)/2))


def harbour_motion(mesh, traffic, placement, pitch, actor_base):
    docks(mesh, placement)
    first = traffic.shape[1]
    routes = list(courses(np.linspace(0., 1., len(traffic)) % 1))
    hulls = [ferry(), ferry(), ferry(), ferry(True), *(sailboat(c) for c in (3, 10, 8))]
    assert len(routes) == len(hulls)
    validate(routes, hulls)
    tracks = []
    for i, ((name, xy, heading, flags), model) in enumerate(zip(routes, hulls)):
        role = actor_base + first + i
        # The draft keeps the keel submerged as the hull moves in the waves.
        model = np.concatenate([model[:1], model])
        voxel(mesh, model, placement(0., 0., -.75, 0., .5), role)
        # One animated, dithered wake patch follows the same pose as its hull.
        # Double-ended ferries keep their heading and switch propellers at port.
        beam, length = model.shape[2]*.5, model.shape[1]*.5
        side, stern = 1.8*beam, -.44*length
        trail = length*(.75 if name == 'Airport' else 1.85)
        patch = np.array([[[-side, stern, 0.], [side, stern, 0.], [-side, stern-trail, 0.]]])
        mesh.append(patch, 1, 1, 0, role | WAKE)
        packed = np.column_stack((xy*pitch, heading*(32767/math.pi), flags))
        tracks.append(np.rint(packed).astype(np.int16))
    poses = np.stack(tracks, axis=1)
    assert np.array_equal(poses[0], poses[-1])
    return np.concatenate((traffic, poses), axis=1)

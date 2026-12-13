"""Repair the orbit survey without changing the portfolio bake.

Local metres are east (+x), south (+y) and up (+z). Rings and railway
extensions are © OpenStreetMap contributors, ODbL. See ORBIT-MAP.md.
The paired materials and two-metre grid match district_blocks._render.
"""
import math
from zlib import crc32

import numpy as np
from PIL import Image, ImageDraw

from district_ground import read
from district_trains import UP_IN, track

# The survey's world-axis bbox midpoint is north of the circular drum.
# In the park's own 16° axes the north/south extents are −98 m and +124 m.
# Move the complete structure (including the roof pivot) 13 m along that axis.
PARK = (-166.75, 114.50)


def way(key):
    return read('orbit_detail')['ways'][str(key)]


def clear_tracks(name, day, night, x, y, yaw, unit):
    """Trim the overdrawn loading edge at MTCC North, keeping both trains clear."""
    if name != 'mtcc_north':
        return day, night
    assert yaw == 0
    depth, width = day.shape[1:3]
    east = x + (np.arange(width) + .5 - width/2)*unit
    south = y + (np.arange(depth) + .5 - depth/2)*unit
    route = track(UP_IN).pts
    edge = np.interp(east, route[:, 0], route[:, 1]) - 3.5
    cut = south[:, None] > edge[None, :]
    day, night = day.copy(), night.copy()
    day[:, cut] = 0
    night[:, cut] = 0
    return day, night


# A City ID may have one height for a whole multi-tower block. These are the
# separate mapped building:parts, each with its own top in metres. Keep the
# original street setback, even when the second survey differs by a cell.
PODIUMS = {
    'Simcoe Place / RBC Centre': (18, [(44076453, 52), (944690667, 184),
                                      (302835933, 134), (302835931, 138),
                                      (302835930, 144), (302835932, 148)]),
    'Bremner Tower / PwC Tower / Delta Toronto':
        (16, [(231284913, 160), (231284912, 136), (34320502, 118)]),
    'Ten York': (20, [(1010840935, 214), (1010840936, 214), (301418952, 224)]),
    'Ice East / Ice West': (12, [(229484418, 50), (229484419, 106),
                                  (229484421, 196), (229484420, 228)]),
    'Bell Lightbox / Festival Tower': (26, [(7969169, 158)]),
    'Matrix East / Matrix West': (14, [(106664838, 86), (106664835, 98)]),
    'Survey block 461188': (14, [(806645777, 54), (373849801, 106)]),
    'Survey block 460964': (20, [(302352936, 144)]),
    'Survey block 460780': (52, [(961465333, 12)]),
    'City tower 460780': (52, [(961465333, 12)]),
    'Survey block 461283': (24, [(953052241, 220), (680567506, 242)]),
    'Survey block 461284': (24, [(34769928, 164), (34769931, 158),
                                 (34769930, 92), (34769933, 128)]),
    'Survey block 461450': (28, [(238264282, 158), (950227684, 158),
                                 (950227683, 172), (950227682, 186),
                                 (950227681, 198), (950227680, 202)]),
    'City tower 460590': (28, [(237613281, 128), (289292043, 66)]),
    'City tower 460638': (28, [(289292038, 112), (289292041, 64)]),
    'City tower 461320': (18, [(34573775, 100)]),
    'City tower 461445': (20, [(301592604, 118)]),
    'Survey block 461445': (20, [(301592604, 118)]),
    'Survey block 953082': (18, [(42334124, 128)]),
    'City tower 461407': (18, [(172526809, 104), (1297369524, 102),
                                (1297369525, 102), (1297369521, 98),
                                (1297369522, 98), (1297369523, 108)]),
    'City tower 461031': (28, [(951835034, 78), (951835028, 52)]),
    'City tower 953143': (28, list(zip(range(951725943, 951725961),
        [236, 250, 250, 236, 226, 226, 226, 230, 230, 220, 136, 88, 136, 136, 88, 52, 230, 36]))),
}


def plates(parts, east, south):
    """Rasterise independent roof outlines with high plates over low ones."""
    grid = Image.new('I', east.shape[::-1])
    draw = ImageDraw.Draw(grid)
    for key, top in sorted(parts, key=lambda row: row[1]):
        points = [(round((x-east[0, 0])/2), round((y-south[0, 0])/2)) for x, y in way(key)]
        draw.polygon(points, fill=top)
    return np.asarray(grid, np.int16)


def survey_heights(name, h, x, y):
    if name not in PODIUMS:
        return h
    base, parts = PODIUMS[name]
    model = plates(parts, x, y)
    return np.where(h == 0, 0, np.where(model, model, np.minimum(base, h)))


# New footprints absent from the older City bake. Use individual mapped
# storey steps on the Wellington Street side of The Well. Building levels
# without a measured top are grouped into approximately 3.2 m storeys.
WELL_LEVELS = (8, 14, 15, 14, 13, 12, 10, 11, 10, 9, 4, 7, 7, 3,
               7, 7, 15, 14, 13, 11, 10, 13, 12, 9, 10, 7, 6, 4, 4)
INFILL = {
    'Concord Canada House': ('ice', [
        (1385650394, 20), (1385650388, 48), (1385650389, 32),
        (1385650392, 216), (1385650390, 232), (1385650393, 188), (1385650391, 204)]),
    'The Well · 8 Spadina': ('glacier', [
        (961465340, 8), (961465332, 8), (961465331, 8), (961465333, 12),
        (961465334, 20), (961465335, 26), (961465336, 30), (961465337, 36),
        (961465338, 30), (961465328, 170), (961465325, 174), (961465329, 120),
        (961465326, 122), (961465330, 82)]),
    'The Well · Front': ('silver', [(1206436006, 16), (961465339, 30), (1100839288, 14),
                                     (1206436007, 16), (1206436009, 72), (1206436010, 6), (1206436011, 16),
                                     (1082772287, 136), (1082772289, 158)]),
    'The Well · Wellington': ('masonry', [
        (1082769441, 12), (1082769442, 12), (1100839289, 12),
        *zip(range(1292215913, 1292215926), (14, 6, 32, 36, 38, 42, 46, 42, 38, 36, 32, 26, 22)),
        *((i, 2*round(n*1.6)) for i, n in enumerate(WELL_LEVELS, 1082769412))]),
    'LakeShore and LakeFront': ('condo', [(537274899, 18), (943712758, 24),
                                           (943712757, 132), (804641647, 118)]),
    'King West': ('brick', [(952825626, 154), (952825623, 158), (952825624, 154)]),
    'CIBC Square · 141 Bay': ('glacier', [(1551442415, 30)]),
    'CIBC Square · 81 Bay': ('glacier', [(953052239, 26), (953052242, 26),
                                          (721210225, 38), (1297172421, 20),
                                          (953052241, 220), (680567506, 242)]),
    'SkyTower at Pinnacle One Yonge': ('silver', [(579726736, 22)]),
    'The Prestige': ('ice', [(990612883, 18), (990612879, 34), (990612881, 34), (990612882, 216)]),
    'Sugar Wharf': ('condo', [(557180305, 16), (1083510531, 32), (1083510533, 32),
                               (1083510532, 230), (1083510530, 218)]),
    '100 Queens Quay East': ('glacier', [(943602453, 12), (943602452, 16), (1060899043, 118)]),
    'Waterfront Innovation Centre': ('silver', [(943701267, 42), (943701268, 42)]),
    'Limberlost Place': ('sandstone', [(305420075, 42)]),
    'Bay Adelaide North': ('glacier', [(1081027868, 40), (1081027869, 140)]),
    'St Lawrence Market North': ('sandstone', [(1290813303, 26), (1290813304, 26),
        (1290813305, 18), (1290813306, 18), (1290813307, 18), (1290813308, 18), (1290813312, 24)]),
    'East tower 1593666734': ('condo', [(1593666734, 168)]),
}


def site_plan(name):
    """Local grid centred on the same odd metres as the surrounding survey."""
    _, parts = INFILL[name]
    xy = np.concatenate([way(key) for key, _ in parts])
    left, top = xy.min(axis=0)//2*2
    right, bottom = xy.max(axis=0)//2*2+2
    y, x = np.mgrid[top+1:bottom:2, left+1:right:2]
    h = plates(parts, x, y)
    if name.endswith('141 Bay'):
        # The OSM outline includes the low eastern wing at the Esplanade.
        # The tower occupies the broader western end with two offset plates.
        west = (x > 692) & (x < 736)
        middle = (x >= 736) & (x < 772)
        h[(h > 0) & west] = 244
        h[(h > 0) & middle] = 224
    elif name.startswith('SkyTower'):
        # OSM maps the construction lot. Inside it, approximate the built
        # rounded oblong with progressively smaller balcony bands.
        dx, dy = x-982, y+85
        u, v = .94*dx-.34*dy, .34*dx+.94*dy
        for top_m, a, b in [(66, 19, 24), (190, 18, 23), (284, 17, 21), (352, 16, 20)]:
            ring = (np.abs(u)/a)**2.6 + (np.abs(v)/b)**2.6 < 1
            h[(h > 0) & ring] = top_m
    return h, x, y


# City road centrelines collapse some divided carriageways and omit drives
# inside private lots. The public-facing parts are present in the OSM survey.
RESTORED_STREETS = {
    'Harbour Square', 'Navy Wharf Court', 'Van de Water Crescent', 'Iceboat Terrace',
    'Orillia Street', 'Scotiabank Arena Loading Dock Entrance', 'Scotiabank Arena Loading Dock Exit',
    'Convention centre loading dock', 'Spadina Avenue', 'Lower Spadina Avenue',
    'Lower Simcoe Street', 'Fort York Boulevard', 'Queens Quay West', 'Blue Jays Way',
    'Bremner Boulevard',
}


def street_segments():
    for typ, name, width, one_way, path in read('ground_detail')['streets']:
        if name not in RESTORED_STREETS:
            continue
        x, y = path[0]
        if not (-1000 < x < 930 and -640 < y < 595):
            continue
        if name == 'Lower Simcoe Street' and y < 325:
            continue
        # Keep the westbound lane on the road north of the tram tracks.
        # Round the narrow two-way section up to include both kerb lanes.
        if name == 'Queens Quay West':
            if typ not in ('residential', 'secondary'):
                continue
            if typ == 'secondary' and not one_way:
                width = max(10, width)
        # The City line collapses the island at Navy Wharf. Restore the
        # two OSM carriageways without repaving the arena's turning circle.
        if name == 'Bremner Boulevard' and not (typ == 'tertiary' and one_way and x <= -297):
            continue
        if name == 'Fort York Boulevard' and x < -700:
            continue
        yield name, min(13, width), path
    for name, typ, path in read('waterfront')['roads']:
        if typ == 'Access Road' and name == 'Garrison Rd':
            yield name, 6, path


def repair_ground(daylight, midnight, wet, bounds):
    """Continue the street and rail markings on both sides of the atlas join."""
    from district_ground import stripes
    west, north, east, south = bounds
    layer = Image.new('L', (east-west, south-north))
    ink = ImageDraw.Draw(layer)

    def pixel(p):
        return round(p[0]-west), round(p[1]-north)

    roads = [(width, path, [pixel(p) for p in path]) for _, width, path in street_segments()]
    for width, _, p in roads:
        ink.line(p, 1, width+4, joint='curve')
    for width, _, p in roads:
        ink.line(p, 2, width, joint='curve')
    for width, path, _ in roads:
        if width >= 9:
            stripes(ink, path, 5, 8, 0, 3, project=pixel)
    # Never paint an at-grade road over the rail corridor. Add actual decks
    # for the crossings in bridges(), including the Spadina streetcar tracks.
    for p in read('ground_detail')['rails']:
        ink.line([pixel(q) for q in p], 0, 8)
    # Outside the high-detail crop only the City rail corridor was visible.
    # Carry its individual tracked alignment through the feathered transition.
    extensions = list(read('orbit_detail')['railways'].values())
    for path in extensions:
        ink.line([pixel(q) for q in path], 4, 5, joint='curve')
    for path in extensions:
        for side in (-.82, .82):
            stripes(ink, path, 50, 0, side, 5, project=pixel)
    for path in read('ground_detail')['tram']:
        for side in (-.75, .75):
            stripes(ink, path, 50, 0, side, 6, project=pixel)
    index = np.asarray(layer)
    row, col = np.nonzero((index > 0) & ~wet)
    at = index[row, col]
    daylight[row, col] = np.array([(0, 0, 0), (106, 110, 112), (59, 68, 79), (149, 142, 110),
                                   (72, 70, 68), (118, 118, 107), (132, 133, 135)], np.uint8)[at]
    dark = np.array([(0, 0, 0), (30, 39, 48), (14, 21, 32), (69, 61, 44),
                     (21, 23, 29), (45, 48, 54), (51, 54, 61)], np.uint8)[at]
    # Preserve warm existing light pools wherever the new edge goes through.
    midnight[row, col] = np.maximum(dark, midnight[row, col])


def _reserve(bounds):
    """Keep new buildings off roads, active tracks and the surveyed shoreline."""
    from district_waterfront import water_mask, WEST, NORTH
    west, north, east, south = bounds
    mask = water_mask().crop((west-WEST, north-NORTH, east-WEST, south-NORTH))
    ink = ImageDraw.Draw(mask)

    def line(path, w):
        ink.line([(x-west, y-north) for x, y in path], 255, width=w, joint='curve')
    for typ, _, width, _, path in read('ground_detail')['streets']:
        if typ != 'service':
            line(path, min(11, width))
    for path in read('ground_detail')['rails']:
        line(path, 8)
    return np.asarray(mask) != 0


def _infill(mesh, placement, bounds):
    from orbit_landmarks import reserve
    from district_blocks import LEFT, TOP, LIT, _render
    from district_scene import tag
    from daylight_materials import day_block
    from night_lighting import illuminate_model
    from midnight_lighting import grade_volume
    from fourth_night import grade_model

    exclude = _reserve(bounds)
    plans = {name: site_plan(name) for name in INFILL}
    # Several parcels share a podium while belonging to different material
    # groups. Resolve heights first so a low base cannot erase its neighbour.
    top = np.zeros_like(mesh.roof_grid)
    for h, x, y in plans.values():
        at = ((y+2000)//2, (x+2000)//2)
        top[at] = np.maximum(top[at], h)
    for name, (style, _) in INFILL.items():
        h, x, y = plans[name]
        # Existing and new blocks share one global roof grid. Keep the
        # earlier owner at lot boundaries and in the surveyed core.
        gy, gx = (y+2000)//2, (x+2000)//2
        taken = (mesh.roof_grid[gy, gx] > 0) | (h < top[gy, gx])
        h[taken | exclude[y-bounds[1], x-bounds[0]]] = 0
        if not h.any():
            continue
        mesh.roof_grid[gy, gx] = np.maximum(mesh.roof_grid[gy, gx], h)
        h = reserve(mesh, name, h, x, y)
        east, south = float(x.mean()), float(y.mean())
        col, row = (x[0, 0]-1-LEFT)//2, (y[0, 0]-1-TOP)//2
        raw = _render(crc32(name.encode()) % 100000, h//2, col, row, [(name, east, south, style)])
        d = tag(raw, LIT)
        n = illuminate_model(d.copy(), name, 'block')
        grade_volume(n, name, 'block', 2, east, south)
        n = grade_model(n, name, 'block', 2, east, south)
        day_block(d, name, east, south, 2)
        mesh.voxel(d, n, placement(east, south, 0, 0, 2), 1)


def _deck(mesh, placement, start, end, width, *, style='road', elevation=9,
          ramp_in=0, ramp_out=0):
    """An oriented span with stepped approaches. Longitudinal axis is +y."""
    dx, dy = np.subtract(end, start)
    length = math.hypot(dx, dy)
    rows = round(length) + ramp_in + ramp_out
    pedestrian = style in ('yellow', 'white', 'ramp')
    v = np.zeros((elevation+12, rows, width, 4), np.uint8)
    concrete = (130, 137, 141, 255)
    lamp = (244, 217, 166, 255)
    steel = (221, 167, 50, 255) if style == 'yellow' else (167, 181, 188, 255)
    for i in range(rows):
        z = elevation
        if i < ramp_in:
            z = math.ceil(elevation*(i+1)/ramp_in)
        elif i >= rows-ramp_out:
            z = math.ceil(elevation*(rows-i)/ramp_out)
        v[max(0, z-2):z, i] = concrete
        v[z-1, i, 1:-1] = (160, 147, 128, 255) if pedestrian else (76, 86, 96, 255)
        if not pedestrian:
            v[z-1, i, 1:3] = v[z-1, i, -3:-1] = (156, 160, 159, 255)
            if i % 12 < 6:
                v[z-1, i, width//2] = (182, 166, 120, 255)
                if width >= 20:
                    v[z-1, i, 6:-3:6] = (161, 162, 154, 255)
            if style in ('spadina', 'bathurst'):
                if style == 'spadina':
                    v[z-1, i, width//2-5:width//2+5] = (137, 123, 110, 255)
                for k in (-3, -1, 1, 3):
                    v[z-1, i, width//2+k] = (184, 181, 167, 255)
        for edge in (0, width-1):
            v[z:z+1, i, edge] = steel
            if pedestrian and style != 'ramp' and z == elevation:
                k = abs(i % 12 - 6)
                v[z+6, i, edge] = steel
                v[z+k:z+k+2, i, edge] = steel
                if i % 12 == 0:
                    v[z:z+7, i, edge] = steel
                    v[z+3, i, edge] = lamp
            elif i % 21 == 7:
                v[z:z+5, i, edge] = (93, 108, 116, 255)
                v[z+5, i, edge] = lamp
    n = v.copy()
    n[..., :3] = v[..., :3]*[.25, .29, .34]
    n[v[..., 0] == lamp[0], :3] = (255, 198, 115)
    if style == 'yellow':
        n[v[..., 0] == steel[0], :3] = (173, 109, 47)
    centre = (np.add(start, end)*.5 + (ramp_out-ramp_in)*.5*np.array([dx, dy])/length)
    yaw = math.degrees(math.atan2(-dx, dy))
    mesh.voxel(v, n, placement(*centre, 0, yaw, 1), 1, underside=True)


def bridges(mesh, placement):
    """Restore the deck order at four road, pedestrian and streetcar crossings."""
    a, b = zip(way(22689354), reversed(way(22689358)))
    _deck(mesh, placement, np.mean(a, axis=0), np.mean(b, axis=0), 44,
          style='spadina', ramp_in=25, ramp_out=14)
    _deck(mesh, placement, way(1447179170)[-1], way(5686845)[0], 19,
          ramp_in=25, ramp_out=24)
    _deck(mesh, placement, way(669650559)[-1], way(23502722)[0], 21,
          style='bathurst', ramp_in=27, ramp_out=19)
    a, b, c, d = way(285096743)[1:]
    _deck(mesh, placement, a, b, 6, style='ramp', ramp_in=25)
    _deck(mesh, placement, b, c, 7, style='yellow')
    _deck(mesh, placement, c, d, 6, style='ramp', ramp_out=25)
    a, b = way(664532812)[:2]
    _deck(mesh, placement, a, b, 6, style='white', ramp_in=29, ramp_out=25)


def _railhead(mesh):
    """Solid rail glints stay fixed in world space under the advancing wheels."""
    from district_trains import GO, VIA
    east = (32022790, 1294811994, 1294811983, 1134931396)
    faces = []
    for line in (GO, VIA, UP_IN, east):
        pts = track(line).pts
        for a, b in zip(pts, pts[1:]):
            dx, dy = b-a
            length = math.hypot(dx, dy)
            if length < .25:
                continue
            normal = np.array([-dy, dx])/length
            for side in (-.73, .73):
                p, q = a+(side-.17)*normal, b+(side-.17)*normal
                faces.append([(p[0], p[1], .125), (q[0], q[1], .125),
                              (*(p+.34*normal), .125)])
    first = mesh.atlas((np.array([[143, 143, 134]], np.uint8),
                        np.array([[67, 75, 87]], np.uint8)))
    mesh.append(np.asarray(faces), 1, 1, first, 0)


def platform_lines():
    """Retain the central through-platform axes, clear of the south works.

    Union's railway=platform features are open centrelines in this extract.
    The original ground painter accepts closed polygons, losing these spans.
    Crop the end tapers where tracks merge into the west and east throats.
    """
    for path in read('ground_detail')['platforms']:
        if len(path)<2 or path[0]==path[-1]:
            continue
        xs, ys = np.asarray(sorted(path)).T
        if xs[0]>390 or xs[-1]<665:
            continue
        mid = np.interp(553,xs,ys)
        if not -275<mid< -185:
            continue
        # The northerly Airport ramp and the south construction zone are
        # independent of these islands. Retain the full straight sections.
        left = 386 if mid> -220 else 374
        right = min(712,xs[-1])
        for a,b in zip(path,path[1:]):
            if abs(a[0]-b[0])<.01:
                raise ValueError('Platform centreline needs review')
        yield (left,np.interp(left,xs,ys)),(right,np.interp(right,xs,ys))


def _platforms(mesh, placement):
    """Paint island edges, joint lines, stair openings and platform lights."""
    for i,(a,b) in enumerate(platform_lines()):
        dx,dy = np.subtract(b,a)
        length = round(2*math.hypot(dx,dy))
        # Half-metre cells let the lip, lamps and entrances fit between the
        # carriage envelopes. The cutaway only hides the shed above them.
        v = np.zeros((10,length,5,4),np.uint8)
        v[0] = (151,157,163,255)
        v[0,::12] = (126,134,143,255)
        v[0,:,(0,4)] = (224,181,81,255)
        v[0,::4,(0,4)] = (202,150,58,255)
        for j in range(12+i%3*4,length-12,54):
            v[1:8,j,2] = (66,84,100,255)
            v[7,j-1:j+2,2] = (108,123,131,255)
            v[8,j-1:j+2,2] = (252,232,177,255)
            v[2:4,j-2:j+3,2] = (38,79,99,255)
        for j in range(39+i%3*4,length-15,162):
            v[0,j-7:j+7,1:4] = (58,69,77,255)
            v[0,j-6:j+6:2,2] = (114,124,129,255)
            v[1:3,j-7:j+7,1::2] = (109,132,147,255)
            v[1:3,j-7,1:4] = (170,181,186,255)
        n = v.copy()
        n[...,:3] = np.rint(v[...,:3]*[.29,.33,.395]).astype(np.uint8)
        n[v[...,0]==252,:3] = (255,219,149)
        n[v[...,0]==38,:3] = (70,146,167)
        mesh.voxel(v,n,placement(*np.add(a,b)*.5,0,math.degrees(math.atan2(-dx,dy)),.5),1)


def _union(mesh, placement):
    """Platform 1A, the missing SkyWalk gallery and CIBC's elevated park."""
    for key, z in [(366983679, 15), (1134936800, 19), (300880286, 87)]:
        vertices = np.asarray(way(key))
        left, top = vertices.min(axis=0)
        width, depth = vertices.max(axis=0) - vertices.min(axis=0) + 1
        area = Image.new('1', (width, depth))
        ImageDraw.Draw(area).polygon([tuple(p) for p in vertices-(left, top)], fill=1)
        mask = np.asarray(area)
        j, i = np.indices(mask.shape)
        u = (i*.96 - j*.28).round().astype(int)
        t = (i*.28 + j*.96).round().astype(int)
        if key == 1134936800:
            # The garden is a suspended deck. Leave the station throat open.
            v = np.zeros((5, depth, width, 4), np.uint8)
            v[:2, mask] = (129, 135, 135, 255)
            v[2, mask] = (78, 113, 84, 255)
            walk = (abs(u % 37-18) < 2) | (abs(t % 31-15) < 2)
            v[2, mask & walk] = (184, 174, 149, 255)
            v[3:, mask & ((u+3) % 15 < 3) & ((t+5) % 19 < 4)] = (54, 90, 71, 255)
            v[3, mask & (u % 37 == 21) & (t % 15 == 4)] = (247, 206, 154, 255)
            bottom = z-3
        else:
            # Both the SkyWalk and Parade's skybridge have translucent-looking
            # blue walls. Draw bays instead of making an opaque solid below.
            v = np.zeros((6, depth, width, 4), np.uint8)
            v[:, mask] = (83, 117, 135, 255)
            v[0, mask] = (107, 123, 130, 255)
            v[1:5, mask & (u % 7 == 0)] = (145, 161, 165, 255)
            v[3, mask & (u % 13 == 1)] = (247, 206, 154, 255)
            v[5, mask] = (146, 166, 172, 255)
            v[5, mask & (u % 7 == 0)] = (95, 122, 133, 255)
            bottom = z-6
        n = v.copy()
        n[..., :3] = v[..., :3]*[.22, .29, .36]
        n[v[..., 0] == 247, :3] = (255, 205, 145)
        mesh.voxel(v, n, placement(left+width/2, top+depth/2, bottom, 0, 1), 1, underside=True)

    a, _, b = way(333175197)
    dx, dy = np.subtract(b, a)
    length = round(math.hypot(dx, dy))
    v = np.zeros((11, length, 9, 4), np.uint8)
    # Bearings point east. Across the span, column zero is the south
    # (rail-facing) platform lip. Leave the train envelope unobstructed.
    v[0, :, 3:6] = (156, 153, 147, 255)
    v[0, :, 3] = (217, 173, 68, 255)
    v[1:9, ::8, 5] = (110, 133, 144, 255)
    v[8, :, :] = (113, 141, 158, 255)
    v[9, ::8] = (155, 171, 174, 255)
    v[7, :, 2] = (248, 233, 200, 255)
    n = v.copy()
    n[..., :3] = v[..., :3]*[.23, .28, .37]
    n[7, :, 2, :3] = (246, 218, 162)
    centre = np.add(a, b)*.5
    mesh.voxel(v, n, placement(*centre, 0, math.degrees(math.atan2(-dx, dy)), 1),
               1, underside=True)


def repair_map(mesh, day, night, placement, bounds):
    before = mesh.offset
    from orbit_landmarks import build_landmarks
    _infill(mesh, placement, bounds)
    build_landmarks(mesh, placement)
    bridges(mesh, placement)
    _railhead(mesh)
    _platforms(mesh, placement)
    _union(mesh, placement)
    print(f'Survey additions: {mesh.offset-before:,} atlas texels', flush=True)

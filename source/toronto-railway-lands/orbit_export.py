"""Export the surveyed Railway Lands to instanced, textured WebGL quads.

The orbit uses the original east/south/up metre grid and the same voxel lights,
footprints, street layout and moving actors as the locked camera. A quad spans
any number of connected, coplanar voxel faces. The atlas keeps one texel per
original face, so the window patterns stay attached to the buildings at all
camera bearings. No geometry is reconstructed from screen images.
"""
import argparse
from collections import defaultdict
import gzip
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageChops

import ballpark
import city_signals
from city_motion import Scene, bake, prepare_bake
from district_waterfront import NORTH, WEST, boats, piers_mask, water_mask
from orbit_harbour import PERIOD, harbour_motion
from reviewed_ground import planting_mask
from solar_roof import bowl

OUT = Path(__file__).resolve().parents[2] / 'clock' / 'data'
BOUNDS = (-1984, -1984, 2112, 2112)
PITCH = 8  # fixed-point units per metre
WIDTH = 4096  # flattened texture atlas row stride
HZ = 4
FRAMES = 60 * HZ + 1  # include the seam pose so playback can interpolate to it
ACTOR = 32
RAIL_LIGHT = 16384  # export-time sort key, cleared before the GPU upload

# The WebGL renderer expands four corners per record with gl_VertexID.
# Local basis vectors U and V are oriented so cross(U, V) faces outward.
QUAD = np.dtype([('origin', '<i2', 3), ('u', '<i2', 3), ('v', '<i2', 3),
                 ('width', '<u2'), ('height', '<u2'), ('role', '<u2'), ('start', '<u4')])
assert QUAD.itemsize == 28


def spans(mask):
    """Join identical horizontal runs on successive rows of the same plane."""
    start = mask.copy()
    start[:, :, 1:] &= ~mask[:, :, :-1]
    end = mask.copy()
    end[:, :, :-1] &= ~mask[:, :, 1:]
    plane, row, x = np.nonzero(start)
    if not len(x):
        return None
    width = np.nonzero(end)[2] - x + 1
    idx = np.lexsort((row, width, x, plane))
    plane, row, x, width = (arr[idx] for arr in (plane, row, x, width))
    split = ((np.diff(plane) != 0) | (np.diff(x) != 0) |
             (np.diff(width) != 0) | (np.diff(row) != 1))
    first = np.r_[0, np.flatnonzero(split)+1]
    height = np.diff(np.r_[first, len(x)])
    return plane[first], x[first], row[first], width[first], height


def surfaces(day, night, *, underside=False):
    """Yield origins, bases, texture dimensions and paired pixels in voxel space."""
    assert day.shape == night.shape
    solid = night[..., 3] > 0
    for normal, sign in ((2, 1), (0, 1), (1, 1), (0, -1), (1, -1), (2, -1)):
        if normal == 2 and sign < 0 and not underside:
            continue
        u, v = (normal+sign) % 3, (normal-sign) % 3
        # xyz to numpy zyx, then normal / row / column for the current face.
        axes = 2-normal, 2-v, 2-u
        filled = solid.transpose(axes)
        exposed = filled.copy()
        if sign > 0:
            exposed[:-1] &= ~filled[1:]
        else:
            exposed[1:] &= ~filled[:-1]
        run = spans(exposed)
        if run is None:
            continue
        k, x, y, w, h = run
        area = w*h
        start = np.cumsum(area)-area
        q = np.repeat(np.arange(len(x)), area)
        p = np.arange(len(q)) - start[q]
        indices = (k[q], y[q]+p//w[q], x[q]+p%w[q])
        pixels = [a.transpose((*axes, 3))[indices][:, :3] for a in (day, night)]
        xyz = np.zeros((len(x), 3, 3), np.float64)
        xyz[:, 0, normal] = k + (sign > 0)
        xyz[:, 0, u], xyz[:, 0, v] = x, y
        xyz[:, 1:] = xyz[:, :1]
        xyz[:, 1, u] += w
        xyz[:, 2, v] += h
        yield xyz, w, h, start, pixels


def placement(x, y, z, yaw, unit):
    angle = math.radians(yaw)
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.]])*unit, np.array([x, y, z])


class Mesh:
    def __init__(self, *, district_study=False):
        self.district_study = district_study
        self.chunks = []
        self.cache = {}
        self.pixels = [[], []]
        self.offset = 0

    def atlas(self, colours):
        at = self.offset
        for plane, patch in zip(self.pixels, colours):
            plane.append(patch)
        self.offset += len(colours[0])
        return at

    def append(self, xyz, w, h, start, role):
        # Round corners before subtracting so adjacent quads share their edges.
        points = np.rint(xyz * PITCH).astype(np.int32)
        assert np.all(np.abs(points) < 32768)
        quads = np.empty(len(xyz), QUAD)
        quads['origin'] = points[:, 0]
        quads['u'] = points[:, 1]-points[:, 0]
        quads['v'] = points[:, 2]-points[:, 0]
        quads['width'], quads['height'] = w, h
        quads['start'], quads['role'] = start, role
        self.chunks.append(quads)

    def voxel(self, day, night, transform, role, *, cache=None, underside=False):
        if cache is not None and cache in self.cache:
            pieces = self.cache[cache]
        else:
            pieces = []
            for xyz, w, h, start, pixels in surfaces(day, night, underside=underside):
                xyz[:, :, 0] -= day.shape[2]/2
                xyz[:, :, 1] -= day.shape[1]/2
                pieces.append((xyz, w, h, start+self.atlas(pixels)))
            if cache is not None:
                self.cache[cache] = pieces
        matrix, centre = transform
        for xyz, w, h, first in pieces:
            self.append(xyz @ matrix + centre, w, h, first, role)

    def save(self, output, poses, metadata, night_palette=None):
        geometry = np.concatenate(self.chunks)
        # Prefixes let a reflection omit the very small scenery, and a
        # rotating camera omit the distant trees on slower devices.
        role = geometry['role']
        from orbit_landmarks import RESIDENTIAL, OFFICE
        city = np.isin(role, [1, 3, 4, 8, 9, 10, 11, 12, 13, 14, 16, RESIDENTIAL, OFFICE])
        if self.district_study:
            from orbit_materials import surface_runs
            metadata['facades'] = surface_runs(self, city)
        afloat = (role == 5) | ((role >= ACTOR+metadata['marineFirst']) & (role < RAIL_LIGHT))
        lamps = (role & RAIL_LIGHT) != 0
        layer = np.select([city, afloat, role == 2, lamps], [0, 1, 3, 4], 2)
        metadata.update(shadowCount=int(city.sum()), reflectionCount=int((layer <= 1).sum()),
                        noTreesCount=int((layer < 3).sum()), railLightStart=int((layer < 4).sum()))
        role[lamps] -= RAIL_LIGHT
        geometry = geometry[np.argsort(layer, kind='stable')]
        assert np.all(np.cross(geometry['u'].astype(np.float32), geometry['v']).any(axis=1))
        assert np.all(geometry['start'] + geometry['width'].astype(np.int32)*geometry['height'] <= self.offset)
        print(f"{len(geometry):,} quads • {self.offset:,} atlas texels", flush=True)
        for name, patches in zip(('day', 'night'), self.pixels):
            sheet = np.zeros((math.ceil(self.offset/WIDTH)*WIDTH, 3), np.uint8)
            sheet[:self.offset] = np.concatenate(patches)
            assert len(sheet) <= WIDTH**2, "The face atlas exceeds the texture size budget."
            save_colour(sheet.reshape(-1, WIDTH, 3), output/f'orbit-{name}.png',
                        night_palette if name == 'night' else None)
        with (output/'orbit.gz').open('wb') as stream:
            with gzip.GzipFile(filename='', fileobj=stream, mode='wb', mtime=0, compresslevel=7) as gz:
                gz.write(geometry.tobytes())
                gz.write(poses.astype('<i2').tobytes())
        metadata.update(bounds=BOUNDS, quads=len(geometry), actors=poses.shape[1],
                        samples=FRAMES, hz=HZ, texels=self.offset)
        (output/'orbit.json').write_text(json.dumps(metadata, separators=(',', ':'), allow_nan=False)+'\n')


def save_colour(rgb, path, palette_path=None):
    image = Image.fromarray(rgb)
    if palette_path is not None:
        # Keep every other district's colours stable during a local revision.
        # Load before writing so a packaged atlas can itself be the reference.
        with Image.open(palette_path) as source:
            if source.mode != 'P' or len(source.getpalette()) != 768:
                raise ValueError('Expected an indexed night atlas with 256 colours')
            image = image.quantize(palette=source, dither=Image.Dither.NONE)
    elif path.name != 'orbit-day.png':
        # A reserved bright ramp keeps beacons and small illuminated panes
        # intact even though they cover very little of the whole texture.
        pixels = rgb.reshape(-1, 3)
        base = pixels[::max(1, len(pixels)//250000)]
        highlights = pixels[(pixels[:, 0] > 135) | (pixels[:, 2] > 170)]
        if len(highlights):
            sample = highlights[np.arange(30000)*len(highlights)//30000]
            base = np.vstack([base, sample])
        palette = Image.fromarray(base[:len(base)//256*256].reshape(-1, 256, 3)).quantize(256)
        image = image.quantize(palette=palette, dither=Image.Dither.NONE)
    image.save(path, compress_level=7)


def concourse_lights(day, night):
    """Light selected panes in the concrete drum and the north-side hotel.

    Match the actual glass materials laid out in ballpark.exterior. Bay IDs
    keep adjacent panes together and preserve every pier and floor slab.
    """
    centre = (day.shape[1]-1)/2
    row, col = np.ogrid[:day.shape[1], :day.shape[2]]
    rim = np.hypot(row-centre, col-centre) > 68.
    z, y, x = np.nonzero(rim & (day[..., 3] != 0))
    angle = np.arctan2(y-centre, x-centre) + math.radians(ballpark.ORIENTATION)
    panel = angle*48/(2*np.pi)
    bay = np.floor(panel).astype(int)
    floor = np.searchsorted([6, 12, 18, 23], z)
    group = (7*bay+13*floor+3*(bay//4)) % 19
    paint = day[z, y, x, :3].astype(np.int32)
    glass = paint @ np.array([65536, 256, 1])
    colour = night[z, y, x, :3].astype(float)
    # Most bays stay dark. Recessed glazing catches the ceiling light at
    # its upper edge, with a shadow at the mullion and a dim lower half.
    pane = glass == 0x3d5366
    lit = pane & (group < 5) & ((z < 24) | (group == 1))
    strength = np.where(np.isin(z, [5, 10, 16, 21, 25]), .91, .54)
    strength *= np.where(abs(panel % 1-.5) < .063, .43, 1.)
    tone = np.where((group < 3)[:, None], [177, 143, 100], [102, 151, 192])
    colour[pane] = (14, 24, 42)
    colour[lit] = tone[lit]*strength[lit, None]
    hotel = glass == 0xcfb398
    colour[hotel] = np.where((z[hotel] % 4 == 2)[:, None],
                             [190, 135, 86], [107, 83, 63])
    colour[glass == 0x42556d] = (17, 31, 46)
    colour[glass == 0x91aebb] = (43, 88, 136)
    colour[np.isin(glass, [0xd6ae7e, 0xd9b387])] = (159, 108, 68)
    # Cool uplighting on a few exterior piers fades before reaching the roof.
    pier = (glass == 0x78848c) & (np.rint(panel).astype(int) % 6 < 2)
    colour[pier] += np.exp(-((z[pier, None]-12)/8)**2)*[6, 20, 42]
    night[z, y, x, :3] = np.minimum(colour, 255).astype(np.uint8)


def buildings(mesh, day, night):
    from orbit_map import PARK, clear_tracks
    from orbit_landmarks import on_podium
    if mesh.district_study:
        from orbit_districts import prepare_neighbour
        from orbit_outliers import corrections
        mesh.survey_caps = corrections(night, BOUNDS)
    refs = {o[8]:o for o in day.objects}
    anchors = {}
    for name, x, y, yaw, unit, key, kind, z, ident, radius, _ in night.objects:
        # A Gardiner section can straddle the map border. Retain its deck
        # under vehicles entering the frame even when its centre is outside.
        margin = radius if name.startswith('Gardiner deck ') else 0
        if not (BOUNDS[0]-margin <= x < BOUNDS[2]+margin and BOUNDS[1]-margin <= y < BOUNDS[3]+margin):
            continue
        other = refs[ident]
        assert other[0] == name and other[1:5] == [x, y, yaw, unit]
        if name == 'stadium':
            x, y = PARK
        d, n = day.vol[other[5]], night.vol[key]
        role = 1 if kind in ('block', 'landmark') else 0
        if kind == 'landmark':
            anchors[name] = [round(x, 4), round(y, 4), round(z, 4)]
        cache = None
        if kind == 'block':
            from orbit_roofs import prepare_block
            d, n = prepare_block(mesh,name,d,n,x,y,unit)
        if name == 'tower':
            from orbit_tower import tower_colours
            d, n = tower_colours(d)
            role = 3
        elif name == 'stadium':
            # Regrade the uncovered seats instead of projecting the old roof.
            from district_scene import tag
            from night_lighting import illuminate_model
            from midnight_lighting import grade_volume
            from fourth_night import grade_model
            d = tag(bowl(), ballpark.EMITTERS)
            n = illuminate_model(d.copy(), name, kind)
            grade_volume(n, name, kind, unit, x, y)
            n = grade_model(n, name, kind, unit, x, y, yaw)
            concourse_lights(d, n)
            role = 4
        elif 'canopy' in name or 'tree' in name:
            if on_podium(x, y):
                continue
            role = 2
            # A canopy occupies just a few pixels at the district scale.
            d, n = d[1::2, 1::2, 1::2], n[1::2, 1::2, 1::2]
            unit *= 2
            cache = (key, other[5])
        if mesh.district_study and (kind == 'landmark' or name.startswith('SkyWalk span ')):
            d, n = prepare_neighbour(name, d, n, x, y, yaw, unit)
        if kind == 'landmark':
            d, n = clear_tracks(name, d, n, x, y, yaw, unit)
        transform = placement(x, y, z, yaw, unit)
        if name == 'station':
            from orbit_union import prepare_station
            d, n = prepare_station(d, n)
            # registered_station reserves rows 46 onward for the train shed.
            # Keep the full grid for both halves so their origins coincide.
            shed_day, shed_night = d.copy(), n.copy()
            shed_day[:, :46] = shed_night[:, :46] = 0
            mesh.voxel(shed_day, shed_night, transform, 8)
            d, n = d.copy(), n.copy()
            d[:, 46:] = n[:, 46:] = 0
        mesh.voxel(d, n, transform, role, cache=cache)
    print('Scenery:', sum(map(len, mesh.chunks)), 'quads', mesh.offset, 'texels', flush=True)
    return anchors


def shoreline(wet):
    """Metres to the nearest land/water interface, clipped at 127.5 m.

    The horizontal minimum is computed by two prefix scans. Each of the 127
    rows either side then contributes its vertical squared distance as well.
    Move the sample by half a cell so bank-edge texels encode −0.5 and +0.5.
    """
    def distance(inside):
        x = np.arange(inside.shape[1], dtype=np.int16)
        left = x - np.maximum.accumulate(np.where(inside, -128, x), axis=1)
        right = np.minimum.accumulate(np.where(inside, x.size+128, x)[:, ::-1], axis=1)[:, ::-1] - x
        squared = np.minimum(np.minimum(left, right), 128)**2
        result = squared.copy()
        for delta in range(1, 128):
            np.minimum(result[:-delta], squared[delta:]+delta**2, out=result[:-delta])
            np.minimum(result[delta:], squared[:-delta]+delta**2, out=result[delta:])
        return np.rint(np.sqrt(result)).astype(np.int16)
    d = distance(wet) - distance(~wet)
    return (d + np.where(wet, 127, 128)).astype(np.uint8)


def ground_maps(day, night, output):
    from district_waterfront import light_waterfront
    from orbit_map import repair_ground
    west, north, east, south = BOUNDS
    crop = (west-WEST, north-NORTH, east-WEST, south-NORTH)
    left, top, right, bottom = crop
    mask = water_mask().crop(crop)
    piers = piers_mask().crop(crop)
    water = ImageChops.subtract(mask, piers)
    wet = np.asarray(water) != 0
    # A finger pier spans the water. It must not grow a gravel beach
    # around its perimeter at low levels or disappear at high levels.
    bank = shoreline(np.asarray(mask) != 0)
    water.paste(64, mask=piers)
    parks = planting_mask().crop(crop)
    Image.merge('RGB', (water, Image.fromarray(bank), parks)).save(output/'orbit-water.png')

    # Static hulls are replaced with local-space boat models. A low-energy
    # strip under the shore fixtures is available to the animated water pass.
    daylight = day.atlas[top:bottom, left:right].copy()
    daylight[wet] = (43, 74, 90)
    midnight = night.atlas[top:bottom, left:right].copy()
    glints = np.asarray(light_waterfront(np.zeros_like(night.atlas), WEST, NORTH, 1.))
    midnight[wet] = np.maximum(glints[top:bottom, left:right][wet], [8, 20, 34])
    repair_ground(daylight, midnight, wet, BOUNDS)
    save_colour(daylight, output/'orbit-ground.png')
    save_colour(midnight, output/'orbit-dark.png')
    print('Baked shoreline, surveyed street textures and parks.', flush=True)


def streetlights(mesh, lamps):
    """Tiny lamp faces above the surveyed light pools, at real deck heights."""
    from district_trains import track
    from orbit_rail import LINES
    x, y, _, _, base, height, led, _ = lamps.T
    inside = (x>BOUNDS[0]) & (x<BOUNDS[2]) & (y>BOUNDS[1]) & (y<BOUNDS[3])
    # The street layer includes crossings at grade where the railway survey
    # has exposed tracks. Retain the ambient wash and omit unsupported bulbs.
    for ids, _, _ in LINES:
        east, south = track(ids).pts.T
        over_rails = (x >= east[0]) & (x <= east[-1]) & (abs(y-np.interp(x, east, south)) < 3)
        inside &= ~(over_rails & (base == 0))
    centres = np.column_stack((x, y, base+height))[inside]
    p = centres[:, None, :] + np.array([[-.8,-.8,0.], [.8,-.8,0.], [-.8,.8,0.]])
    day = np.tile([125, 132, 135], (len(p), 1)).astype(np.uint8)
    night = np.where(led[inside,None], [201,224,235], [253,193,117]).astype(np.uint8)
    first = mesh.atlas((day, night))
    mesh.append(p, 1, 1, first + np.arange(len(p)), 6)


def harbour(mesh):
    locations = []
    for x, y, dx, dy, length, tint in boats():
        x += WEST
        y += NORTH
        if not (BOUNDS[0] < x < BOUNDS[2] and BOUNDS[1] < y < BOUNDS[3]):
            continue
        # Hull points along local +x. Scale the source's three hull tints
        # to the same moorings, with a stepped prow and a small wheelhouse.
        width = round(length * 2)
        v = np.zeros((6, 6, width, 4), np.uint8)
        col = [(213, 218, 211), (151, 181, 194), (208, 183, 147)][tint]
        v[0:2, :, :-3] = (*col, 255)
        v[0:2, 1:-1, -3:-1] = (*col, 255)
        v[0:2, 2:-2, -1] = (*col, 255)
        v[1, 1:-1, 2:-4] = (61, 91, 106, 255)
        h = width//2
        v[2:4, 1:-1, h-2:h+3] = (*col, 255)
        v[2, 1:-1, h-1:h+3] = (56, 82, 109, 255)
        if tint != 1:
            v[4:, 2:3, h] = (199, 202, 204, 255)
        v = np.concatenate([v[:1], v])
        n = v.copy()
        n[..., :3] = v[..., :3]*[.21, .29, .39]
        if len(locations) % 5 == 0:
            n[3, 1:-1, h-1:h+3] = (244, 180, 106, 255)
        mesh.voxel(v, n, placement(x, y, -.5, math.degrees(math.atan2(dy, dx)), .5), 5)
        locations.append([round(t, 4) for t in (x, y, dx, dy, length, tint)])
    return locations


def road_model(day, night):
    """Keep the authored traffic shapes at a half-metre silhouette pitch."""
    d = day[2::4, 2::4, 2::4].copy()
    n = night[2::4, 2::4, 2::4].copy()
    # Sample both lamps even when the tiny original lens falls between cells.
    bounds = np.nonzero(n[..., 3])
    front, back = bounds[1].max(), bounds[1].min()
    for ix in (1, n.shape[2]-2):
        n[1, front, ix] = (255, 231, 175, 254)
        n[1, back, ix] = (240, 58, 48, 254)
        d[1, front, ix] = (235, 221, 180, 255)
        d[1, back, ix] = (215, 52, 41, 255)
    return d, n


def game_approaches():
    """Grade the whole route rather than switching cars on at a radius."""
    from night_traffic import _circuits
    from orbit_map import PARK
    approaches=set()
    start=28000
    for _,points,_,_,_,fleet,*_ in _circuits():
        if np.min(np.linalg.norm(points-PARK,axis=1))<400:
            approaches.update(range(start,start+len(fleet)))
        start+=len(fleet)
    return approaches


def actor_poses(scene, t, slots, approaches):
    """Stable groups for matching cars at a signal or entering the survey."""
    from night_traffic import night_motorway
    express = list(night_motorway(t, slots=True))
    for name, x, y, yaw, unit, _, family, z, ident in scene.actors(t):
        if family == 'train':
            continue  # The orbit samples trains independently of street traffic.
        if not (BOUNDS[0]-16 <= x < BOUNDS[2]+16 and BOUNDS[1]-16 <= y < BOUNDS[3]+16):
            continue
        lane_key = None
        if 24000 <= ident < 26000:
            *_, side, lane, slot, _ = express[ident-24000]
            lane_key = (side, lane, slot)
            density = (slot*97 + lane*53 + side*29) % 231
        elif family == 'road':
            density = slots[ident]
        else:
            density = 0
        # Local approaches get the full crowd wave. Only a fraction of
        # through traffic on the Gardiner is heading to or from the park.
        game = 2048 if 24000 <= ident < 26000 else 1024 if ident in approaches else 0
        flags = density | (256 if ident in scene.braking else 0) | game
        yield (name, density, z, lane_key, game), (name, unit, z), x, y, yaw, flags


def motion(mesh, day, night):
    """Sample the same 60-second sprite clock as the fixed view.

    Assign a stable texture column to each vehicle. At t=60 the incoming
    vehicles take over the exact positions of their t=0 counterparts.
    """
    from solar_bake import density_slots
    city_signals.install(night)
    slots = density_slots()
    approaches = game_approaches()
    history = defaultdict(list)
    tracks, models = [], []
    for index in range(FRAMES):
        active = defaultdict(list)
        for group, model, x, y, yaw, flags in actor_poses(night, index/HZ, slots, approaches):
            row = history[group]
            match = min(range(len(row)), default=None,
                        key=lambda i:(x-row[i][0])**2+(y-row[i][1])**2)
            if match is not None and math.hypot(x-row[match][0], y-row[match][1]) < 7:
                _, _, col = row.pop(match)
            else:
                col = len(tracks)
                models.append(model)
                tracks.append([])
            active[group].append((x, y, col))
            angle = (yaw+180) % 360 - 180
            tracks[col].append((index, round(x*PITCH), round(y*PITCH), round(32767*angle/180), flags))
        history = active
    poses = np.zeros((FRAMES, len(tracks), 4), np.int16)
    for col, (model, track) in enumerate(zip(models, tracks)):
        # Hidden samples carry the nearest valid location. An interpolator
        # can never pull a new vehicle across the city from the origin.
        arr = np.array(track, np.int16)
        first, end = track[0][0], track[-1][0]+1
        poses[first:end, col] = arr[:, 1:]
        poses[:first, col] = arr[0, 1:]
        poses[end:, col] = arr[-1, 1:]
        poses[:first, col, 3] |= 512
        poses[end:, col, 3] |= 512
        name, unit, z = model
        d, n = day.vol[day.keys[name]], night.vol[night.keys[name]]
        if unit < .2:
            d, n = road_model(d, n)
            unit *= 4
        mesh.voxel(d, n, placement(0, 0, z, 0, unit), ACTOR+col, cache=('vehicle', name))
    print('Animated vehicles:', len(tracks), flush=True)
    return poses


def train_lights(mesh, night, rail):
    """Bake rail_lighting's window spill and twin beams in each car's frame.

    One quad per carriage reuses its pose column. The daylight atlas stores
    three channels of intensity for the windows, forward cab and reverse cab.
    """
    from orbit_rail import LINES
    from district_trains import M_PER_VOXEL
    patches = {}
    for line, (_, _, cars) in zip(rail, LINES):
        for column, (name, _) in enumerate(cars, line['first']):
            if name not in patches:
                model = night.vol[night.keys[name]]
                windows = np.count_nonzero(model[:, :, 0, 3] == 254, axis=0)
                profile = np.convolve(windows, [1, 2, 3, 4, 5, 4, 3, 2, 1], 'same')/25
                half = len(profile)*M_PER_VOXEL/2
                cab = name in ('go-cab', 'up-lit', 'via-locomotive')
                marker = name in ('go-locomotive', 'up-marker', 'via-cab')
                span, end = (11, half+65) if cab or marker else (5, half)
                w, h = span*4, round(2*(end+half))
                y, x = np.ogrid[:h, :w]
                across = (x+.5)*.5-span
                along = (y+.5)*(end+half)/h
                strip = np.interp(along/M_PER_VOXEL-.5, np.arange(len(profile)), profile,
                                  left=0., right=0.)
                patch = np.zeros((h, w, 3))
                patch[..., 0] = strip*np.clip((4.6-abs(across))/3.1, 0, 1)**2 * .29
                if cab or marker:
                    distance = along - 2*half + M_PER_VOXEL
                    width = 1.05+.085*np.clip(distance, 0, 65)
                    lobes = sum(np.exp(-.5*((across-side)/width)**2) for side in (-.83, .83))/2
                    fade = np.clip(1-abs(distance-9)/56, 0, 1)**2.2
                    patch[..., 1 if cab else 2] = lobes*fade*np.clip(distance/5, 0, 1)
                pixels = np.rint(np.minimum(1, patch.reshape(-1, 3))*255).astype(np.uint8)
                start = mesh.atlas((pixels, np.zeros_like(pixels)))
                # Just above the two raised 0.125 m railheads. Depth testing
                # still hides the patch under coaches, platforms and bridges.
                points = np.array([[[-span, -half, .25], [span, -half, .25],
                                    [-span, end, .25]]])
                patches[name] = points, w, h, start
            mesh.append(*patches[name], RAIL_LIGHT | (ACTOR+column))


def roof(mesh, centre):
    """Static north, rotating south, rear and front translating leaves.

    All four surfaces are independent closed-state meshes. Their profiles
    match the clock's analytically drawn roof in ballpark voxel coordinates.
    Their rigid motion comes from the same roofPose() used by the clock.
    """
    transform, pivot = placement(*centre, -ballpark.ORIENTATION, 1.5)

    def surface(role, xyz, luminance, *, lamp=False):
        ink = np.broadcast_to(luminance, len(xyz)).astype(float)
        daylight = np.clip(ink[:, None]*[.954, 1., 1.034], 0, 255)
        night = np.clip(ink[:, None]*[.185, .239, .324] + [2, 4, 8], 0, 255)
        night[np.broadcast_to(lamp, len(xyz))] = (196, 220, 243)
        index = mesh.atlas((daylight.astype(np.uint8), night.astype(np.uint8)))
        mesh.append(xyz, 1, 1, index + np.arange(len(xyz)), role)

    for role, half, near, far in ((10, 71., -71, -30), (11, 71., 30, 71),
                                  (12, 64.5, -32, 1), (13, 69., -1, 32)):
        # Each height is the sum of independent u and d polynomials.
        # Quantize each basis separately so adjacent patches share corners
        # exactly under arbitrary rotation, at the one-eighth metre pitch.
        u = np.linspace(-half, half, round(2*half)+1)
        d = np.linspace(near, far, far-near+1)
        if role < 12:
            zu = (44 if role == 10 else 47) - 15*(u/71)**2
            zd = -15*(d/71)**2
        else:
            zu = (51 if role == 12 else 56) - (16 if role == 12 else 17)*(u/half)**2
            zd = np.zeros_like(d)
        def quantize(points):
            return np.rint(points * PITCH)/PITCH
        a = quantize(np.outer(u, transform[0]) + np.outer(zu, transform[2]))
        b = quantize(np.outer(d, transform[1]) + np.outer(zd, transform[2]))
        grid = a[None, :] + b[:, None] + quantize(pivot)
        x, y = np.meshgrid(u[:-1]+.5, d[:-1]+.5)
        radius = np.hypot(x, y)
        mask = radius <= 71 if role < 12 else np.ones_like(x, bool)
        # The crown and load-bearing ribs are continuous across adjacent
        # strips. The highlights stay physically attached while retracting.
        if role < 12:
            angle = np.arctan2(x, abs(y))
            seam = ((angle * 13.5) % 1) < .15
            value = (154 if role == 10 else 172) + 21*np.cos(angle) - 22*seam
            value += 11*(radius < 70) - 10*(abs(radius-57) < .6)
        else:
            rib = (x+2) % 14
            value = (194 if role == 12 else 212) - 23*(x/half)**2
            value += 12*(rib < 1.2) - 31*((rib > 1.2) & (rib < 2.3))
            value -= 12*(abs(y-(near+far)/2) < .75)
        j, i = np.nonzero(mask)
        top = np.stack((grid[j,i], grid[j,i+1], grid[j+1,i]), axis=1)
        surface(role, top, value[j, i])
        # Vertical steel fascia on the perimeter of each individual leaf.
        # A shared shell would tear when a panel turns over the fixed cap.
        pad = np.pad(mask, 1)
        for dx, dy in ((0,-1), (1,0), (0,1), (-1,0)):
            outside = ~pad[j+dy+1, i+dx+1]
            jj, ii = j[outside], i[outside]
            if not len(ii):
                continue
            p = grid[jj+int(dx>0 or dy>0), ii+int(dx>0 or dy<0)]
            q = grid[jj+int(dx<0 or dy>0), ii+int(dx>0 or dy>0)]
            if role < 12:
                length = 2.125 if role == 10 else 5.9
                surface(role, np.stack((p, q, p-[0., 0., length]), axis=1), 126)
                continue
            if dx:
                surface(role, np.stack((p, q, p-[0., 0., p[0,2]-42.]), axis=1), 133)
                continue

            # The front seal unfolds over the southern arch only during the
            # last metres of travel. The tucked seal clears the barrel below.
            folding = role == 13 and dy > 0
            tag = 14 if folding else role
            thickness = 13. if folding else 4.5
            if role == 12 and dy < 0:
                # The lower lip meets the fixed northern cap.
                thickness = 10. - 3.5*(x[jj, ii]/half)**2
            segment = (ii+4) % 8
            step = np.zeros_like(p)
            step[:, 2] = 1.5*thickness/8
            for k in range(8):
                a, b, c = p-step*k, q-step*k, p-step*(k+1)
                brace = np.abs(k-2.-np.abs(segment-4)) < .8
                lamps = (k == 2) & ((ii+2)%18 < 4)
                surface(tag, np.stack((a, b, c), axis=1), 71+41*brace+72*(k in (0, 7)), lamp=lamps)

    # Cantilevered supports and parallel tracks run beyond the bowl to
    # support the parked barrels. The east and west rails never rotate.
    supports = np.zeros((30, 190, 148, 4), np.uint8)
    for x0 in (4, 137):
        supports[27:29, 32:127, x0:x0+7] = (139, 155, 163, 255)
        supports[29, 32:127, x0+1:x0+7:4] = (94, 112, 124, 255)
        supports[:27, 34:65:10, x0+2:x0+5] = (111, 128, 139, 255)
        supports[22:27, 32:65, x0+2:x0+5] = (120, 137, 142, 255)
    n = supports.copy()
    n[..., :3] = supports[..., :3] * [.17, .21, .28]
    mesh.voxel(supports, n, (transform, pivot), 10)


def prepare(root):
    """Use independent bakes so the standalone portfolio is never rewritten."""
    bake(root/'day', night=False, reviewed=True, solar_ground=True)
    with TemporaryDirectory(dir=root) as tmp:
        bake(tmp, night=True, reviewed=True, legacy_street_pools=False)
        prepare_bake(tmp, root/'night')


def build(root, output, night_palette=None, district_study=False):
    from orbit_map import repair_map
    from orbit_union import add_union
    from orbit_harbour_square import add_square
    from orbit_rail import rail_motion
    from orbit_roofs import add_roofs
    from orbit_streets import save_streets
    output.mkdir(parents=True, exist_ok=True)
    save_streets(output)
    day, night = Scene(root/'day'), Scene(root/'night')
    ground_maps(day, night, output)
    mesh = Mesh(district_study=district_study)
    anchors = buildings(mesh, day, night)
    repair_map(mesh, day, night, placement, BOUNDS)
    add_union(mesh, placement)
    if mesh.district_study:
        from orbit_districts import add_districts
        add_districts(mesh, placement)
    roof(mesh, anchors['stadium'])
    add_roofs(mesh, day, night, anchors)
    streetlights(mesh, night.street_lamps)
    vessels = harbour(mesh)
    traffic = motion(mesh, day, night)
    traffic, rail = rail_motion(mesh, traffic, day, night, placement, PITCH, ACTOR)
    poses = harbour_motion(mesh, traffic, placement, PITCH, ACTOR)
    train_lights(mesh, night, rail)
    # Append the residential stacks after the pier furniture, keeping the
    # existing draw order at the water's edge when the city is sorted.
    if not mesh.district_study:
        add_square(mesh, placement, night)
    lights = [[round(k, 4) for k in row] for row in night.reflectors.tolist()]
    mesh.save(output, poses, dict(anchors=anchors, boats=vessels, lights=lights, rail=rail,
                                  marineFirst=traffic.shape[1], marinePeriod=PERIOD), night_palette)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUT)
    parser.add_argument('--ready', type=Path, help='Use matching day/ and night/ scene bakes')
    palette = parser.add_mutually_exclusive_group()
    original = OUT/'orbit-night.png'
    palette.add_argument('--night-palette', type=Path, default=original if original.is_file() else None,
                         help='Reuse an indexed palette (defaults to the packaged orbit-night.png)')
    palette.add_argument('--fresh-night-palette', dest='night_palette', action='store_const', const=None,
                         help='Recalculate colours across the whole city instead of matching the existing scene')
    parser.add_argument('--district-study', action='store_true',
                        help='Preview the separate detailed districts in place of the sprite skyline')
    args = parser.parse_args()
    if args.ready:
        build(args.ready, args.output, args.night_palette, args.district_study)
    else:
        with TemporaryDirectory(prefix='toronto-orbit-') as directory:
            root = Path(directory)
            prepare(root)
            build(root, args.output, args.night_palette, args.district_study)

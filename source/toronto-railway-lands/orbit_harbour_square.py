"""Harbour Square as four stepped slabs on the district's original 2 m grid.

u increases along the quay and v increases towards the lake. The survey
gives two occupied parcels, not four independent meshes. Keep their material
seeds, draw all four together and expose just the outside of each slice.
See HARBOUR-SQUARE.md for the footprint and height estimates.
"""
import math
from types import SimpleNamespace

import numpy as np

import city_shadows
from district_blocks import LEFT, TOP, LIT, _render
from district_scene import tag
from daylight_materials import day_block
from night_lighting import illuminate_model
from midnight_lighting import grade_volume, _hash
from fourth_night import grade_model, _fixture_spill

YORK = 'Survey block 461290'
SQUARE = 'Survey block 461291'
PARCELS = (YORK, SQUARE)
PITCH = 2
WEST, NORTH = 578, 150
ROWS, COLS = 132, 148
CENTRE = (WEST + COLS * PITCH // 2, NORTH + ROWS * PITCH // 2)
C, S = math.cos(math.radians(26)), math.sin(math.radians(26))

# Terrace edges and the two wings around the garden.
GARAGE = [(419,564), (491,561), (530,603), (535,614), (532,638),
          (442,638), (442,617), (434,608), (419,592)]
TERRACE = [(512,545), (536,523), (605,523), (621,540), (645,540),
           (646,552), (611,594), (517,584), (505,569)]
HARBOURSIDE = [(489,522), (511,522), (511,544), (554,592), (556,615),
               (555,641), (533,641), (533,607), (489,560)]
EAST_WING = [(629,523), (647,523), (651,553), (602,603),
             (601,628), (582,628), (581,597), (629,548)]
# u, v, deck elevation, width, depth, tree count per row
GARDENS = [(468,582,10.5,62,22,7), (485,616,10.5,70,22,8),
           (569,536,21,59,15,6), (568,564,21,48,16,5)]
# Mechanical housings. The two ends of each long wing share one roof.
EQUIPMENT = [(423,543,108,12,19,3.5), (423,615,110,12,19,3.5),
             (500,541,109.5,11,18,4), (544,618,109.5,11,18,4),
             (639,540,109.5,11,18,4), (592,609,109.5,11,18,4)]


def towers():
    """Upper floor outlines, parapet heights and recessed lobby corners."""
    for v, height in ((522,108), (594,110)):
        ring = [(407,v), (419,v), (420,v+2), (430,v+3), (431,v+2),
                (443,v+4), (438,v+20), (432,v+40), (431,v+44),
                (421,v+42), (416,v+45), (410,v+44), (409,v+35),
                (409,v+28), (407,v+16)]
        inset = {} if v == 522 else {
            0:(409,594), 7:(431.5,624), 8:(431,634), 9:(421,634),
            10:(416,634.5), 11:(410,634), 12:(409.5,629), 14:(409,610)}
        yield ring, height, inset
    yield HARBOURSIDE, 109.5, {4:(552,615), 5:(552,641)}
    yield EAST_WING, 109.5, {4:(601,626), 5:(582,625.5)}


def plants():
    """Place each tree on its supporting deck, with deterministic variation."""
    def rows(beds):
        for u, v, z, w, d, count in beds:
            for sign in (-1, 1):
                y = v + sign*d*.25
                for k, x in enumerate(np.linspace(u-w*.38, u+w*.38, count)):
                    shade = (k*7+sign+int(v)) % 5
                    yield x, y+(shade-2)*.065*d/4, z, .62+shade*.15

    yield from rows(GARDENS[:2])
    for j in range(6):
        yield 450+14*j, 632, 10.5, 1.15+.18*(j % 3)
    yield from rows(GARDENS[2:])
    for j in range(1, 16, 2):
        yield 532+j*5, 550+1.8*math.sin(j*.65)-3.2, 21, .9
    for u in (557, 582):
        yield u, 579, 21, 1.32


def layers(z):
    return math.floor(z / PITCH + .5)


def paint(name, heights, west, north):
    """Use the original district wall material, lamp and moonlight passes."""
    x, y = west + heights.shape[1], north + heights.shape[0]
    raw = _render(int(name.split()[-1]), heights, (west-LEFT)//PITCH, (north-TOP)//PITCH, ())
    day = tag(raw, LIT)
    night = illuminate_model(day.copy(), name, 'block')
    grade_volume(night, name, 'block', PITCH, x, y)
    night = grade_model(night, name, 'block', PITCH, x, y)
    day_block(day, name, x, y, PITCH)
    return day, night


def rgb(colour):
    return (colour >> 16, colour >> 8 & 255, colour & 255, 255)


def volume():
    """Rasterise the plans in world space, so every step aligns with its neighbour."""
    iy, ix = np.indices((ROWS, COLS))
    x = WEST + PITCH*ix + 1
    y = NORTH + PITCH*iy + 1
    u, v = C*x - S*y, S*x + C*y

    def inside(ring):
        hit = np.zeros(u.shape, bool)
        for (x0, y0), (x1, y1) in zip(ring, ring[1:]+ring[:1]):
            if y0 != y1:
                hit ^= ((y0>v) != (y1>v)) & (u < x0+(v-y0)*(x1-x0)/(y1-y0))
        return hit

    def rect(x, y, width, depth):
        return (abs(u-x) <= width/2) & (abs(v-y) <= depth/2)

    h = np.zeros(u.shape, np.int16)
    cut = np.zeros(u.shape, bool)

    def raise_to(mask, z):
        h[mask] = np.maximum(h[mask], layers(z))

    raise_to(inside(GARAGE), 10.5)
    raise_to(inside(TERRACE), 21)
    raise_to(rect(449, 534.5, 21, 17), 7)
    raise_to(rect(450, 524.5, 14, 3.7), 5.25)
    plinth = h > 0
    for index, (ring, cap, inset) in enumerate(towers()):
        mask = inside(ring)
        raise_to(mask, cap)
        if inset:
            lobby = inside([inset.get(j, p) for j, p in enumerate(ring)])
            cut |= mask & ~lobby & ~plinth
        if index == 0:
            # Only the northern York tower belongs to the first survey volume.
            york = mask

    gear = np.zeros_like(h, bool)
    for x, y, z, w, d, height in EQUIPMENT:
        mask = rect(x, y, w, d) & (h == layers(z))
        raise_to(mask, z+height)
        gear |= mask

    shape = (int(h.max()), ROWS, COLS, 4)
    day = np.zeros(shape, np.uint8)
    night = np.zeros_like(day)
    for name, mask in ((YORK, york), (SQUARE, (h > 0) & ~york)):
        j, i = np.nonzero(mask)
        sy, sx = slice(j.min(), j.max()+1), slice(i.min(), i.max()+1)
        cells = (h*mask)[sy, sx]
        colours = paint(name, cells, int(WEST+sx.start*PITCH), int(NORTH+sy.start*PITCH))
        for atlas, patch in zip((day, night), colours):
            target = atlas[:len(patch), sy, sx]
            solid = patch[..., 3] > 0
            target[solid] = patch[solid]
    day[:2, cut] = night[:2, cut] = 0

    def ink(mask, k, light, dark):
        day[k, mask] = rgb(light)
        night[k, mask] = rgb(dark)

    # Roof paths, grouped condensers and foliage all live on the same slices.
    for x, y, z, w, d, dz in EQUIPMENT:
        k = layers(z+dz)-1
        unit = rect(x, y, w, d) & gear
        for level in range(layers(z), k):
            ink(unit, level, 0x707b82, 0x152134)
        ink(unit, k, 0x9da8aa, 0x283952)
        for dy in (-4, 4):
            ink(unit & rect(x, y+dy, 6, 6), k, 0x515f68, 0x131f31)
            ink(unit & rect(x, y+dy, 3, 3), k, 0x819093, 0x233044)
    for x, y, direction in ((522,576,1), (615,576,-1)):
        strip = (abs(u-x) < 18) & (abs(v-y-direction*(u-x)) < 2) & (h == 55) & ~gear
        ink(strip, 54, 0x5b6972, 0x172337)
        ink(strip & (ix % 3 == 0), 54, 0x9caaa9, 0x2b405a)
    for x, y, z, w, d, _ in GARDENS:
        level = layers(z)-1
        plot = rect(x, y, w, d) & (h == level+1)
        ink(plot, level, 0x637c54, 0x1a2c2d)
        ink(plot & (abs(v-y) < 1.25), level, 0x989585, 0x283549)
    ink(rect(480, 599, 72, 3.5) & (h == 5), 4, 0x969b92, 0x27364a)
    for x, y, z, scale in plants():
        k = layers(z)
        dist = np.hypot(u-x, v-y)
        plant = (h == k) & (dist < 1.94*scale)
        peak = plant & (dist < 1.32*scale)
        ink(plant, k, 0x3e6250, 0x0e2026)
        ink(peak, k+1, 0x618058, 0x1b302e)
        h[plant] = k+1
        h[peak] = k+2
    for i in range(6):
        lamp = rect(454.75+14*i, 632, 2, 2) & (h == 5)
        ink(lamp, 4, 0xb4ad95, 0x956743)
    return day, night

def shade(night, scene):
    """Include nearby occluders without shading the original city twice."""
    # Cover the full 1,200 m moonlight query to the northeast, plus the sky
    # samples on all sides. Keep the crop aligned to the district pitch.
    label = 'Harbour Square'
    block = [label, *CENTRE, 0, PITCH, label, 'block', 0., 0, 250., None]
    neighbours = []
    for obj in scene.objects:
        name, x, y, _, _, _, role, _, _, radius, _ = obj
        if role not in ('block', 'landmark') or name in PARCELS:
            continue
        if x+radius >= 440 and x-radius <= 2000 and y+radius >= -590 and y-radius <= 608:
            neighbours.append(obj)
    local = SimpleNamespace(meta={'ground': (430, -660, PITCH)},
                            cut=np.empty((672, 846), np.uint8),
                            vol={**scene.vol, label:night}, objects=neighbours+[block])
    top = city_shadows._canopy(local)
    local.objects = [block]
    city_shadows.shade_buildings(local, top, city_shadows._light_field(top))
    return local.vol[label]


def grouped_windows(day, night):
    """Light neighbouring rooms on exposed glass in the residential wings."""
    lit = night.copy()
    solid = day[..., 3] > 0
    height = len(lit) - np.argmax(solid[::-1], axis=0)
    pad = np.pad(solid, ((0,0), (1,1), (1,1)))
    wall = solid & ~(pad[:,1:-1,:-2] & pad[:,1:-1,2:] &
                     pad[:,:-2,1:-1] & pad[:,2:,1:-1])
    z, j, i = np.nonzero(wall)
    # Sample the daylight glass ribbon. Keep the vertical concrete strips,
    # occupied suites, lobby, parapets and rooftop equipment intact.
    r, g, b = day[z,j,i,:3].T
    glazing = (r <= 130) & (g >= 78) & (b <= 162)
    accept = (glazing & (z % 2 == 1) & (z >= 3) & (z < 53) &
              (height[j,i] >= 54) & (night[z,j,i,3] == 255))
    z, j, i = z[accept], j[accept], i[accept]
    x = WEST + PITCH*i + 1
    y = NORTH + PITCH*j + 1
    u, v = C*x - S*y, S*x + C*y
    # Use one occupancy decision per suite and floor. Dark floors break
    # up long bands. World coordinates keep every lamp still through orbit.
    wing = np.select([u < 446, u < 560], [1+(v > 575), 3], 4)
    floor = z // 2
    bay = x//10 + 97*(y//10)
    activity = _hash(wing, floor, 399421)
    chance = np.select([activity < .15, activity < .42, activity < .8],
                       [.28, .16, .06], .013)
    on = (_hash(bay, floor, 11555) < chance) & ((i + 2*j + wing) % 7 != 0)
    palette = np.array([[243,221,174], [237,191,140], [175,204,218], [221,227,221]])
    tone = np.searchsorted([.48, .74, .91], _hash(bay, floor, 84011))
    strength = _hash(bay, floor, 5183)
    colours = np.rint(palette[tone]*(.77 + .23*strength[:,None])).astype(np.uint8)
    lit[z[on],j[on],i[on],:3] = colours[on]
    lit[z[on],j[on],i[on],3] = 254

    # The original windows already have spill. Apply the same wall rule
    # once for the added rooms and exclude roofs from the receiving mask.
    spill = lit.copy()
    spill[night[...,3] == 254, 3] = 255
    _fixture_spill(spill, PITCH)
    receive = wall & (np.arange(len(day))[:,None,None] < height-1) & (lit[...,3] == 255)
    change = spill[receive,:3].astype(np.int16) - lit[receive,:3]
    lit[receive,:3] = np.clip(lit[receive,:3] + np.rint(change*.65), 0, 255)
    return lit


def add_square(mesh, placement, scene):
    day, night = volume()
    lit = grouped_windows(day, shade(night, scene))
    mesh.voxel(day, lit, placement(*CENTRE, 0, 0, PITCH), 1, underside=True)

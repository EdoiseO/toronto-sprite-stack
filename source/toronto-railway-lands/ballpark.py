"""Rogers Centre, reduced to original solid pixel art at roughly 1.5 m per voxel.

The local bowl axis points north-northwest from home to centre field. The four
roof leaves use a single illustrative partly open position. Tiers, aisle counts,
field contours, hotel bays and gate openings are grouped for readability.

Roof geometry: DeRosa, Mu & Ford, IIBEC, "Reroofing an Icon Is a Moving Target".
Field: Toronto Blue Jays, "History / Rogers Centre" and 2023 outfield dimensions.
"""
from functools import lru_cache
import numpy as np


def rgb(hex_value):
    return tuple(bytes.fromhex(hex_value))


EMITTERS = tuple(map(rgb, ('ffdda4', 'add9ed', 'ffe7b7', '81c4df')))
SIZE = 156
HEIGHT = 52
# Home to second measures about 343.4° on Esri's 2014-06-11 open-roof
# orthophoto (Wayback item 80905345d5c34168b1975656907a1a17).
ORIENTATION = 16  # degrees west of geographic north


def paint(layer, mask, color):
    layer[mask] = (*rgb(color), 255)


def fill_levels(voxels, start, stop, footprint, color):
    voxels[start:stop, footprint, :] = (*rgb(color), 255)


# From behind the plate, around the foul ground and the breaks in the bleachers.
BOUNDARY = [(0,35),(-11,33),(-19,29),(-37,13),(-48,2),(-48,-8),
            (-47,-13),(-46,-18),(-41,-23),(-35,-28),(-31,-28),
            (-28,-32),(-17,-37),(-13,-37),(-11,-39),(9,-39),
            (11,-37),(20,-36),(30,-33),(31,-29),(37,-28),(43,-22),
            (47,-17),(48,-12),(49,-8),(49,0),(40,10),(21,28),(12,33)]


def playing_radius(theta):
    vertices = np.array(BOUNDARY, dtype=float)
    angles = np.arctan2(vertices[:, 1], vertices[:, 0])
    order = angles.argsort()
    return np.interp(theta, angles[order],
                     np.hypot(vertices[:, 0], vertices[:, 1])[order], period=2*np.pi)


def field(v, u, d, dist, boundary):
    """Striped turf, a dirt cutout, the four bags and two chalk foul lines."""
    floor = v[2]
    paint(floor, dist <= boundary + 2, 'ac7253')
    paint(floor, dist <= boundary - 1, '629658')
    inside = dist < boundary - 1
    paint(floor, inside & (np.floor((d-u*.21)/7).astype(int) % 2 == 0), '75a55f')

    home = 22
    forward = home - d
    dirt = (np.hypot(u, forward-6) < 15.4) & (forward >= np.abs(u)-2)
    home_circle = np.hypot(u, forward) < 3.1
    paint(floor, (dirt | home_circle) & inside, 'c78b59')
    paint(floor, (np.abs(u)+np.abs(forward-9) < 6.8) & inside, '60965c')
    paint(floor, np.hypot(u, forward-9) <= 1.9, 'b78158')
    chalk = (forward >= 1) & (np.abs(np.abs(u)-forward) <= .60)
    paint(floor, chalk & (dist < boundary), 'dbd9b0')
    for bx, by in ((0,0), (9,9), (-9,9), (0,18)):
        paint(floor, (np.abs(u-bx)<1.0) & (np.abs(forward-by)<1.0), 'f8eec9')
    for side in (-1,1):
        pole = np.hypot(u - side*40.0, d+18.0) <= .95
        fill_levels(v, 3, 11, pole, 'f1c36b')


def interiors(v, u, d, radius, theta, boundary):
    """Build actual raked surfaces with separate concrete aisles and concourses."""
    run = (radius-boundary) / (68-boundary)
    phase = (theta/(2*np.pi)*29) % 1
    # Stairways increasingly fan out toward the upper levels.
    aisle = np.minimum(phase, 1-phase) < .065
    section = np.floor(theta / (2*np.pi) * 29).astype(int)
    decks = ((.04,.45,4,11), (.49,.67,13,17), (.70,1,19,27))
    for lo, hi, z0, z1 in decks:
        for z in range(z0, z1+1):
            station = lo + (hi-lo)*(z-z0)/(z1-z0+1)
            footprint = (run >= station) & (radius <= 68.2)
            paint(v[z], footprint, '203e68')
            # The row's front riser is navy; its seatbacks pick up stadium light.
            step = (hi-lo)/(z1-z0+1)
            row = footprint & (run < station + step*.87)
            paint(v[z], row, '4874ac')
            paint(v[z], row & (section % 3 == 0), '547fb4')
            paint(v[z], row & aisle, 'a4a9a4')
            paint(v[z], row & ~aisle & (phase > .40) & (phase < .52)
                  & (z in (z0, z0+1)), '182e4d')
    for z, station in ((12,.47),(18,.68)):
        paint(v[z], (run>=station-.018) & (radius<=68.3), '8e979a')
        paint(v[z-1], (run>=station-.016) & (run<station+.015), '668aaa')
    paint(v[3], (run>=-.01) & (run<=.045), '2e5777')

    # A screen in centre field under the retractable roof and two low dugout roofs.
    board = (np.abs(u) <= 16) & (np.abs(d+42) <= 1.7)
    fill_levels(v, 5, 14, board, '354451')
    face = board & (d > -42.0)
    fill_levels(v, 7, 13, face & (np.abs(u) < 14.2), '48799b')
    fill_levels(v, 8, 12, face & (u < -3) & (u > -13), '346c79')
    for z in (8,10):
        paint(v[z], face & (u>1) & (u<11) & (np.floor(u)%4!=0), 'b2c5ae')
    for side in (-1,1):
        dugout = (d > 8) & (d < 19) & (np.abs(side*u + d - 47)<1.65)
        fill_levels(v, 3, 5, dugout, '244665')
        paint(v[5], dugout, '5a8198')

    hotel_face = (np.abs(u) < 31) & (np.abs(d+46)<1.4)
    fill_levels(v, 14, 23, hotel_face, 'a2aaa9')
    rooms = hotel_face & (d>-46.6) & (u % 5 < 3.4)
    for z in (15,16,19,20):
        paint(v[z], rooms, '4c6982')
        paint(v[z], rooms & (np.floor((u+31)/5).astype(int) % 4 == z//4), 'd0ba94')


def exterior(v, u, d, radius, theta):
    """The concrete drum, glass gates, column piers and hotel set into its north arc."""
    perimeter = np.hypot(u, d*.985)
    grid = (theta / (2*np.pi) * 48) % 1
    repeated_gate = (theta/(2*np.pi)*8 + .5) % 1
    gate = (np.minimum(repeated_gate,1-repeated_gate) < .19) & (d > -45)
    panes = (grid>.15) & (grid<.84)
    near_pier = np.minimum(grid,1-grid) < .12
    hotel = (d < -40) & (np.abs(u) < 58)
    fill_levels(v, 0, 2, perimeter<=74, '626e7f')
    for z in range(2,28):
        outer = 69.6 if z < 7 else 70.8
        ring = (perimeter > 67.6) & (perimeter <= outer)
        paint(v[z], ring, '788490' if z<17 else '87929b')
        ribbon = z in (4,5,9,10,15,16,20,21,25)
        if ribbon:
            paint(v[z], ring & panes, '3d5366')
        if z in (6,12,18,23):
            paint(v[z], (perimeter>67.5) & (perimeter<=71.8), 'a1a7a8')
        paint(v[z], (perimeter>68) & (perimeter<72.0) & near_pier, '78848c')

        if z < 13:
            paint(v[z], ring & gate & panes, '557788')
            paint(v[z], ring & gate & panes & (z in (3,4,8)), 'd9b387')
            paint(v[z], ring & gate & panes & (z==4) & (grid<.53), 'ffdda4')
        if z in (5,6):
            paint(v[z], (perimeter>70)&(perimeter<74.3)&gate, '8a9caa')

        # The actual hotel shares the outfield structure. Its tighter, staggered
        # window rhythm breaks the stadium concourse bands on this elevation.
        if z<24:
            hotel_wall = (perimeter>=68) & (perimeter<=73.8) & hotel
            paint(v[z], hotel_wall, '8b8991')
            window = ((theta/(2*np.pi)*86) % 1 < .62) & (z%4 in (1,2))
            paint(v[z], hotel_wall & window, '42556d')
            lit = (np.floor(theta/(2*np.pi)*86).astype(int) + z//4*2)%5 < 2
            paint(v[z], hotel_wall & window & lit, 'cfb398')
        if z in (2,3):
            paint(v[z], (perimeter>71) & (perimeter<74.5) & near_pier, 'a1a09c')

    # Track parapets and work lights around the exposed infield half.
    paint(v[27], (perimeter >= 67.9) & (perimeter <= 71.8), 'bac0c0')
    paint(v[28], (perimeter >= 69.7) & (perimeter<=71.0), '737f8b')
    lights = (perimeter>=67.1) & (perimeter<68.25) & (repeated_gate>.24) & (repeated_gate<.59)
    paint(v[27], lights, 'ffe7b7')
    # Bremner gate, the approach from the tower and northwest hotel entrance.
    # Offset glass bays make their doorways visible outside the concrete ring.
    for direction, width in ((15,9),(81,13),(141,8),(-139,9)):
        a = np.deg2rad(direction)
        tangent = d*np.cos(a)-u*np.sin(a)
        normal = u*np.cos(a)+d*np.sin(a)
        jamb = (normal>68)&(normal<73.8)&(np.abs(tangent)<=width)
        fill_levels(v,1,12,jamb,'586d80')
        glazing = jamb & (normal>72.1) & ((tangent+width) % 5 < 3.2)
        fill_levels(v,3,10,glazing,'91aebb')
        fill_levels(v,3,5,glazing,'ffdda4')
        fill_levels(v,8,10,glazing,'d6ae7e')
        portico = (normal>68) & (normal<76.5) & (np.abs(tangent)<width+1)
        fill_levels(v,6,8,portico,'556b81')
        paint(v[8],portico,'92a7ad')
        fill_levels(v,9,12,jamb & (np.abs(tangent)>width-2),'a2a7a8')
        paint(v[12],jamb,'aab2b4')


def roof(v, u, d):
    """Four shell sections with their own elevations, fascia and track shoes."""
    shell_radius = np.hypot(u/71.0, d/73.3)
    distance = np.clip(shell_radius, 0, 1)
    fixed_height = 26 + 20.5 * np.sqrt(1-distance**2)
    beam_height = (28 + 20 * np.sqrt(np.maximum(0, 1 - (u/71)**2))
                   - 5 * np.clip((-d-24)/29, 0, 1)**1.5)
    inside = shell_radius <= 1
    # The quarter-domes slide into the north half. Two barrel vaults stack
    # above them, with their steel truss edges visible from the field side.
    parts = (
        (inside & (d < -23), fixed_height, d < -69, 0),
        (inside & (d < -21 + .11*u), fixed_height + 1.4, d < -65, 1),
        (inside & (d >= -46) & (d < -17), beam_height-1.5, np.abs(d+17)<1.8, 2),
        (inside & (d >= -28) & (d < -7), beam_height+1.5, np.abs(d+7)<1.8, 3),
    )
    palette = ('8b9daa','9aabb8','aebdca','bccbd1')
    for cover, elevation, lip, number in parts:
        zmap = np.rint(elevation).astype(int)
        # Group membrane panels into four broad bands across the curve.
        light = np.select([u < -38, u < -14, u < 24], [1,3,2], default=1)
        if number < 2:
            light = np.clip(light - (d < -53).astype(int), 0, 3)
        strips = ((u+2) % 14 < 1.1) & (number>=2)
        for z in range(25,HEIGHT):
            underside = cover & (zmap >= z) & (zmap <= z+2)
            top = cover & (zmap == z)
            paint(v[z], underside, '708699')
            paint(v[z], underside & lip, '42556b')
            for i,col in enumerate(palette):
                paint(v[z], top & (light==i), col)
            paint(v[z], top & strips, '8b9ca9')
            paint(v[z], top & lip, 'cfdae0')
        if number>=2:
            # Box trusses under each long, arched front edge.
            front_edge = (-17,-7)[number-2]
            beam = cover & (np.abs(d-front_edge)<1.9)
            zigzag = np.abs(((u+72)%8)-4)/4
            for z in range(24,HEIGHT):
                drop = zmap - z
                members = (drop == 5) | (np.abs(drop - (2+zigzag*3)) < .75)
                paint(v[z], beam & (drop >= 2) & (drop<=5) & members, '3d526a')

    for side in (-1,1):
        track = (np.abs(u-side*68.6) < 1.4) & (d>-25) & (d<15) & inside
        fill_levels(v,27,29,track,'6a7884')


@lru_cache(maxsize=1)
def model():
    y,x = np.indices((SIZE,SIZE), dtype=float)
    x -= (SIZE-1)/2
    y -= (SIZE-1)/2
    a = np.deg2rad(ORIENTATION)
    u = x*np.cos(a) - y*np.sin(a)
    d = x*np.sin(a) + y*np.cos(a)
    radius = np.hypot(u,d)
    theta = np.arctan2(d,u)
    boundary = playing_radius(theta)
    v = np.zeros((HEIGHT,SIZE,SIZE,4), np.uint8)
    exterior(v,u,d,radius,theta)
    field(v,u,d,radius,boundary)
    interiors(v,u,d,radius,theta,boundary)
    roof(v,u,d)
    v.flags.writeable = False
    return v

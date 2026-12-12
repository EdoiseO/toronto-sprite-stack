"""Two neighbouring landmarks drawn from OpenStreetMap contributor footprints.

The full plan is oriented east (+X), south (+Y). Coordinates are in metres
relative to the aquarium bounding-box centre or the roundhouse turntable pivot.
All roof breaks, glazing, material colours and night illumination are interpreted
from the architectural references. The preserved roundhouse track fan is edited
to four display sidings, with the turntable shown at one fixed indexing angle.

Aquarium: https://bharchitects.com/en/project/ripley-aquarium-canada/
Architect's proposed southwest entrance and inclined glazing:
https://www.toronto.ca/legdocs/mmis/2010/te/bgrd/backgroundfile-32554.pdf
Roundhouse: https://www.pc.gc.ca/apps/dfhd/page_nhs_eng.aspx?i=47235&id=544
Turntable and modern aerial: https://www.trha.ca/collections/structures/john-street-roundhouse/
Footprint credit and licence: https://www.openstreetmap.org/copyright
"""
from functools import lru_cache
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


LANDMARKS = Path(__file__).with_name('survey') / 'landmarks.json'
TURNTABLE = (-79.38593755, 43.6410692)
AMBER = (247, 188, 116)
AQUA = (116, 223, 232)
EMITTERS = (AMBER, AQUA)
STEEL = (62, 75, 88)


def _grid(name, scale, pivot=None):
    with LANDMARKS.open() as source:
        ring = np.array(json.load(source)[name]['lonlat'])
    centre = np.array(pivot) if pivot else (ring.min(axis=0) + ring.max(axis=0)) / 2
    points = (ring - centre) * [111320 * math.cos(math.radians(centre[1])), -111132]
    origin = np.floor(points.min(axis=0) * scale) - 2
    end = np.ceil(points.max(axis=0) * scale) + 3
    width, depth = (end - origin).astype(int)
    raster = Image.new('L', (width, depth))
    ImageDraw.Draw(raster).polygon([tuple(p) for p in points * scale - origin], fill=255)
    y, x = np.indices((depth, width), dtype=float)
    return np.asarray(raster) > 0, (x + origin[0]) / scale, (y + origin[1]) / scale


def _set(layer, mask, colour):
    layer[mask] = (*colour, 255)


@lru_cache(maxsize=1)
def aquarium():
    """The southwest nose lifts above blue curtain wall. Horizontal 1.15 px/m."""
    mask, x, y = _grid('aquarium', 1.15)
    # Building coordinates follow the lower downtown street grid. U parallels
    # Bremner, increasing eastward. V increases toward the south frontage.
    u = .963*x - .269*y
    v = .269*x + .963*y
    # A valley folds down the west elevation before it rises over the lobby.
    # The roof is ruled by three large facets that meet at this low crease.
    fore = v + .23*u - 4
    diag = v - .40*u - 18
    ridge = np.maximum(0, fore)*.19 + np.maximum(0, diag)*.22
    roof = 12.8 + .035*u + ridge
    lobby = (u < -17) & (v > 8)
    lobby_depth = np.minimum(np.maximum(-u-17, 0), np.maximum(v-7, 0))
    shell_edge = 2.0 + 7.0*np.clip(1 - np.abs(v+8)/19, 0, 1)
    volume = np.zeros((int(np.ceil(roof[mask].max()))+5, *mask.shape, 4), np.uint8)
    for z, layer in enumerate(volume):
        wall = mask & (z <= roof)
        _set(layer, wall, (70, 89, 111))
        folds = mask & (z <= roof+0.3) & (z > roof-shell_edge)
        _set(layer, folds, (167, 182, 195))
        _set(layer, folds & (u>0), (144, 169, 189))
        _set(layer, folds & (np.mod(u+z*.3, 9)<.8), (105, 132, 156))
        if z < 3:
            _set(layer, wall, (72, 88, 99))
        if 2 <= z <= 13:
            factory = (u > -3) & ((np.floor(u/4).astype(int)%3)==1)
            _set(layer, wall & factory, (59, 105, 133))
        glass = wall & lobby & (z < roof-3)
        # Mullions stagger slightly with height to suggest the glazed wall lean.
        _set(layer, glass, (40, 137, 165))
        transom = np.mod(z, 5)==1
        bars = (np.mod(u + z*.18, 5.6)<.8) | (np.mod(v + z*.16, 5.6)<1)
        _set(layer, glass & bars, STEEL)
        _set(layer, glass & (~bars) & (v>20) & (z//5==1), (83, 186, 197))
        if transom:
            _set(layer, glass, (68, 120, 146))
        if 2 < z < 7:
            _set(layer, glass & (np.mod(u,9)<3) & (v>15), AQUA)
        soffit = lobby & (z >= roof - 3) & (z < roof - 1.4)
        _set(layer, mask & soffit, (223, 171, 112))
        # Withdraw the lower doors under the folded lip, enough to cast a
        # stable overhang shadow in all four proof views.
        inset = (u < -47+.12*(13-z)) | (v > 41-.13*(13-z))
        layer[glass & inset & (lobby_depth > 5)] = 0
        surface = mask & (roof-z >= -.4) & (roof-z < 1.1)
        _set(layer, surface, (173, 187, 199))
        _set(layer, surface & (fore>0), (204, 209, 211))
        _set(layer, surface & (diag>0), (159, 178, 202))
        _set(layer, surface & (diag>0) & (fore<0), (128, 154, 178))
        # Quiet rows of large panels preserve the two strong diagonal creases.
        panel_joint = (np.mod(u + .13*v, 14)<.8) & (np.mod(v,17)>3)
        _set(layer, surface & panel_joint, (138, 157, 175))
        _set(layer, surface & ((np.abs(fore)<.75)|(np.abs(diag)<.75)), (217, 218, 219))

        # A low rectangular plant screen is confined to the rear service end.
        plant = mask & (v < -25) & (u > 5) & (u < 24)
        if 13 <= z < 18:
            _set(layer, plant, (96, 116, 129) if z<17 else (139,156,166))
            _set(layer, plant & (np.mod(u,5)<1.7), (76, 94, 109))
    volume.flags.writeable = False
    return volume


@lru_cache(maxsize=1)
def roundhouse():
    """Thirty-two radial bays around a 120-foot indexing bridge, horizontal .82 px/m."""
    scale = .82
    mask, x, y = _grid('roundhouse', scale, TURNTABLE)
    r = np.hypot(x, y)
    angle = (np.degrees(np.arctan2(y,x)) + 20) % 360 - 20
    # Surviving inner arc spans approximately -16° to 198° from east.
    pitch = (198+16)/32
    door_unit = (angle + 16)/pitch
    bay = np.floor(door_unit).astype(int)
    frac = door_unit - bay
    chamber = (r < 58) & (r > 45)
    annex = (x < -69) & (r > 76)
    volume = np.zeros((16, *mask.shape, 4), np.uint8)
    # Visible spoke tracks occupy the museum section of the apron. A concrete
    # lip encircles the recessed dirt pit; dark webs and pale rails span it.
    apr = (r <= 37.7)&(r >= 18.05)&(angle>=-16)&(angle<198)
    _set(volume[0], apr, (116, 104, 98))
    _set(volume[0], apr & (np.mod(r,4)<.56), (124, 111, 103))
    for stall in (12,14,16,18):
        a = math.radians(-16 + (stall+.5)*pitch)
        along = x*math.cos(a) + y*math.sin(a)
        cross = -x*math.sin(a) + y*math.cos(a)
        track = apr & (along > 0) & (np.abs(cross)<2)
        _set(volume[0], track & (np.mod(along, 2.5)<1.15), (62, 62, 61))
        _set(volume[1], track & (np.abs(np.abs(cross)-1.04)<.52), (158, 161, 157))

    _set(volume[0], r<=18.5, (162, 151, 137))
    _set(volume[0], r<16, (107, 100, 93))
    _set(volume[1], (r<=18.4)&(r>16.8), (176,166,150))
    bridge_angle = math.radians(-16 + (14+.5)*pitch)
    along = x*math.cos(bridge_angle) + y*math.sin(bridge_angle)
    cross = -x*math.sin(bridge_angle) + y*math.cos(bridge_angle)
    bridge = (r<=18.3)&(np.abs(cross)<2.9)
    _set(volume[1], bridge, (49, 58, 68))
    _set(volume[2], bridge, (102, 99, 91))
    _set(volume[3], bridge & (np.abs(np.abs(cross)-1.0)<.48), (195, 195, 186))
    _set(volume[4], bridge & (np.abs(cross)>2), (154, 163, 163))
    _set(volume[3], bridge & (np.abs(cross)>2) & (np.mod(along,4)<1.1), STEEL)
    cabin = (along>8)&(along<12)&(cross>1)&(cross<4)
    for z in range(2,7):
        _set(volume[z], cabin, (121,141,135) if z not in (4,6) else STEEL)

    # The low inner and outer roof planes flank a raised curved clerestory.
    # The southwest machine shop reads as a distinct rectangular roof.
    roof = np.where(chamber, 12.8, 8.9) + np.where(r < 52, .35, 0)
    roof = np.where(annex, 8, roof)
    for z, layer in enumerate(volume):
        wall = mask & (z <= roof)
        _set(layer, wall, (163,91,70) if z%4 else (147,83,67))
        bays = (frac>.13)&(frac<.85)&(bay>=0)&(bay<32)
        door = wall & (r<41) & bays & (z>0) & (z<=7)
        _set(layer, door, (66,85,91))
        pane = (frac>.20)&(frac<.79)&((frac<.42)|(frac>.56))
        if z in (3,4,6):
            _set(layer, door & pane, AMBER)
        window = wall & bays & (r>68) & (z>=2) & (z<7)
        _set(layer, window, (52,79,93))
        if z not in (4,6):
            _set(layer, window & pane & (bay%5<3), (180,148,113))
        if 9<=z<=11:
            _set(layer, wall & chamber, (81,103,119))
            _set(layer, wall & chamber & bays & (bay%3!=1), (181,169,143))
        if z==0:
            _set(layer, mask, (99,99,97))
        top = wall & (roof-z<1.1)
        _set(layer, top, (87,97,111))
        _set(layer, top & chamber, (98,107,123))
        _set(layer, top & annex, (76,87,101))
        _set(layer, top & (np.minimum(frac,1-frac)<.075), (112,119,130))
        # Metal firewall caps separate the historic stall blocks in silhouette.
        cap = mask & (np.abs(door_unit-11)<.095) & (np.abs(roof-z)<1.7)
        _set(layer, cap, (186,170,146))
    for stall in (2,6,9,13,20,26,30):
        a = math.radians(-16+(stall+.5)*pitch)
        vent = (x-51.7*math.cos(a))**2 + (y-51.7*math.sin(a))**2 < 1.6**2
        _set(volume[13], vent, STEEL)
        _set(volume[14], vent, (122,132,139))
    volume.flags.writeable = False
    return volume

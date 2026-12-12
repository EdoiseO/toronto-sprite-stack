"""Road-ready versions of the six proof-sheet trucks. The nose is local +Y."""
from functools import lru_cache
import math

import numpy as np

from buildings import Blocks
import truck_logistics as logistics
import truck_worksites as worksites
from vehicles import VEHICLE_EMITTERS


SEMI_FRONT = "semi-tractor"
SEMI_REAR = "semi-trailer"
BUILDERS = {**logistics.MODELS, **worksites.MODELS}
TRUCK_KINDS = tuple(BUILDERS)
# Dimensions are width, length, height. The two articulated pieces retain the
# original ground plane and width, so they have no lateral or vertical offset.
TRUCK_SIZES = {
    "moving-truck": (26, 73, 34), "recovery": (26, 70, 29), "semi": (26, 121, 37),
    "tipper": (24, 55, 27), "mixer": (24, 61, 33), "farm-truck": (24, 53, 27),
    SEMI_FRONT: (26, 53, 37), SEMI_REAR: (26, 85, 37),
}
SEMI_TRACTOR_FROM_CENTRE = 34.0
SEMI_TRAILER_FROM_CENTRE = -18.0
SEMI_HITCH_FROM_CENTRE = 19.0
SEMI_TRACTOR_HITCH_Y = -15.0
SEMI_TRAILER_HITCH_Y = 37.0
SEMI_TRAILER_AXLE_Y = -25.0
SEMI_HITCH_TO_TRAILER_AXLE = 62.0

# Center-of-voxel coordinates measured from the tail of each original volume.
_AXLES = {
    "moving-truck": (15.5, 64.5), "recovery": (16.5, 61.5),
    "semi": (12.5, 22.5, 78.5, 88.5, 111.5),
    "tipper": (10.5, 22.2, 46.0), "mixer": (12.5, 24.0, 51.0),
    "farm-truck": (10.0, 43.0),
}


def truck_axles(kind):
    """Longitudinal axle centers in voxels, relative to this piece's midpoint."""
    if kind == SEMI_FRONT:
        axles = (y - 68 for y in _AXLES["semi"][2:])
    elif kind == SEMI_REAR:
        axles = _AXLES["semi"][:2]
    else:
        axles = _AXLES[kind]
    return tuple(y - TRUCK_SIZES[kind][1] / 2 for y in axles)


@lru_cache(maxsize=None)
def _original(kind):
    volume = BUILDERS[kind]()
    volume.flags.writeable = False
    return volume


@lru_cache(maxsize=1)
def _tractor_mask():
    # In y=68..84 the trailer box, kingpin and frame sit over the tractor's
    # tandem. Recover those wheels and frame rails from their original builder,
    # including the bolts and the full-width axles behind them.
    original = _original("semi")
    chassis = Blocks(26, 121, 37, 13)
    logistics.chassis(chassis, 70, 118)
    for axle in (78, 88):
        logistics.wheel(chassis, axle, dual=True)
    mask = np.zeros(original.shape[:3], bool)
    overlap = chassis.volume[:, 68:85]
    match = np.all(overlap == original[:, 68:85], axis=-1)
    mask[:, 68:85] = (overlap[..., 3] != 0) & match
    mask[:, 85:] = True
    return mask


def _split(kind, phase):
    volume = truck_volume("semi", phase)
    if kind == SEMI_FRONT:
        return np.where(_tractor_mask()[:, 68:, :, None], volume[:, 68:], 0)
    return np.where(_tractor_mask()[:, :85, :, None], 0, volume[:, :85])


@lru_cache(maxsize=None)
def _hub_marks(kind):
    """Visible sidewall faces only. A stopped vehicle keeps the same hub phase."""
    model = _original(kind)
    z, y, x = np.ogrid[:model.shape[0], :model.shape[1], :model.shape[2]]
    yy = y + .5
    zz = z + .5 - 4.8
    xx = np.abs(x + .5 - model.shape[2] / 2)
    if kind in logistics.MODELS:
        side = xx == 11.5
        colors = (logistics.CHROME, logistics.STEEL, logistics.DARK)
        tones = (logistics.CHROME, logistics.STEEL, logistics.DARK)
    else:
        side = (xx >= 9.3) & (xx <= 10.6)
        tones = worksites.PIGMENT["rim"]
        colors = tones
    rgb = model[..., :3]
    rim = np.logical_or.reduce([np.all(rgb == tuple(bytes.fromhex(c.lstrip("#"))), axis=-1)
                                for c in colors])
    palette = np.array([tuple(bytes.fromhex(c.lstrip("#"))) for c in tones], np.uint8)
    marks = []
    for axle in _AXLES[kind]:
        dy = yy - axle
        r2 = zz * zz + dy * dy
        indices = np.nonzero(side & rim & (r2 > 1.12**2) & (r2 < 2.88**2))
        iz, iy, _ = indices
        angles = np.arctan2(iz + .5 - 4.8, iy + .5 - axle)
        marks.append((indices, angles))
    return palette, marks


@lru_cache(maxsize=1)
def _drum_surface():
    # Rotate the two painted bands around the same tapered, inclined axis as
    # the approved mixer. The ladder, steel hoops and fixed lighting stay put.
    original = _original("mixer")
    z, y, x = (a + .5 for a in np.ogrid[:33, :61, :24])
    radius = np.interp(y, [7, 11, 16, 23, 30, 35, 38, 39],
                      [3.3, 5.0, 7.5, 9.2, 8.8, 6.8, 4.0, 2.8])
    dz = z - (21.8 - .145 * (y - 7))
    dx = x - 12
    drum = (y >= 7) & (y < 39) & (dx * dx + dz * dz <= radius * radius)
    paints = worksites.PALETTE[[worksites.P[c] for c in ("ivory", "coral", "cobalt")]]
    tones = np.full(original.shape[:3], -1, dtype=np.int8)
    for ramp in paints:
        for tone, color in enumerate(ramp):
            tones[drum & np.all(original[..., :3] == color, axis=-1)] = tone
    indices = np.nonzero(tones >= 0)
    helix = (np.arctan2(dz, dx) / math.tau + (y - 7) / 17.3)[indices]
    return indices, helix, paints, tones[indices]


def truck_volume(kind, phase=0, mixer_phase=0):
    """Read-only z/y/x/RGBA. Four wheel poses and eight mixer-barrel poses."""
    return _pose(kind, int(phase) % 4, int(mixer_phase) % 8 if kind == "mixer" else 0)


@lru_cache(maxsize=None)
def _pose(kind, phase, mixer_phase):
    if kind in (SEMI_FRONT, SEMI_REAR):
        model = _split(kind, phase)
    elif phase == 0 and mixer_phase == 0:
        return _original(kind)
    else:
        model = _original(kind).copy()
        if phase:
            silver, marks = _hub_marks(kind)
            for indices, angles in marks:
                alignment = np.cos(angles + phase * math.pi / 2)
                tones = np.where(alignment > .50, 0, np.where(alignment < -.38, 2, 1))
                model[(*indices, slice(0, 3))] = silver[tones]
        if mixer_phase:
            indices, helix, paints, tones = _drum_surface()
            turn = (helix + mixer_phase / 8) % 1
            color = np.where(turn < .29, 1, np.where(turn > .92, 2, 0))
            model[(*indices, slice(0, 3))] = paints[color, tones]
    model.flags.writeable = False
    return model


@lru_cache(maxsize=None)
def truck_lamps(kind):
    """Local x/y/z and red flag for the two bulbs on each applicable bumper."""
    model = truck_volume(kind)
    _, length, width = model.shape[:3]
    rgb = model[..., :3]
    lamps = []
    for red, colors in enumerate((VEHICLE_EMITTERS[:3], VEHICLE_EMITTERS[3:6])):
        mask = np.logical_or.reduce([np.all(rgb == color, axis=-1) for color in colors])
        z, y, x = np.nonzero(mask)
        for side in (x < width / 2, x >= width / 2):
            if side.any():
                lamps.append((float(x[side].mean() + .5 - width / 2),
                              float(y[side].mean() + .5 - length / 2),
                              float(z[side].mean() + .5), bool(red)))
    return tuple(lamps)


def truck_emitters(kind):
    """Colors of live fixtures for the night material pass."""
    if kind in worksites.MODELS:
        amber = tuple(tuple(bytes.fromhex(c)) for c in worksites.PIGMENT["amber"])
        return VEHICLE_EMITTERS[:6] + amber
    if kind == SEMI_REAR:
        return VEHICLE_EMITTERS[3:6]
    return VEHICLE_EMITTERS

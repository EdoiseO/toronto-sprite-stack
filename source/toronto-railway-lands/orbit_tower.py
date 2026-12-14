"""The 3D CN Tower uses the original artist's stack at district scale.

The six channels are windows into the concrete, with two moving cabs per
bay. Keep fixed lamps in the atlas and drive the colour and motion in
orbit.glsl. Classic has its own baked lift animation and is left intact.
"""

import numpy as np

import tower


# The day colours double as material IDs for the lift glass. Keep the
# antialias-free pairs together so the indexed night ramp is replaceable.
NIGHT = {
    tower.SHAFT_SHADE: (21, 30, 48),
    tower.CONCRETE: (34, 43, 62),
    tower.LIT_CONCRETE: (49, 57, 75),
    tower.ROSE: (57, 58, 78),
    tower.CLOUD: (70, 81, 102),
    (191, 196, 206): (45, 57, 75),
    tower.FASCIA: (54, 71, 92),
    tower.IRON: (11, 19, 32),
    tower.GLASS: (19, 34, 53),
    tower.TEAL: (52, 86, 119),
    tower.MUTED_LIGHT: (191, 153, 112),
    tower.IVORY: (252, 217, 159),
    tower.LED: (233, 54, 61),
}


def tower_colours(day):
    """Preserve 320 layers, the Y taper, two belted decks and the thin tip."""
    sunlight = day.copy()
    unit = tower.METRES_PER_VOXEL
    z = (np.arange(len(day)) + .5) * unit
    shaft = sunlight[:np.searchsorted(z, 318)]
    row, col = np.indices(day.shape[1:3])
    x = (col - (day.shape[2] - 1) / 2) * unit
    y = (row - (day.shape[1] - 1) / 2) * unit

    # Clear the approval sheet's two painted cars, including any pixels
    # beside the recessed bay left over from horizontal registration.
    for paint in (tower.IVORY, tower.GLASS, tower.TEAL, tower.ROSE):
        mask = np.all(shaft[..., :3] == paint, axis=-1)
        shaft[mask] = (*tower.SHAFT_SHADE, 255)
    for a in np.radians((96, 216, 336)):
        front = x*np.cos(a) + y*np.sin(a)
        side = y*np.cos(a) - x*np.sin(a)
        slot = (front >= 4.6) & (abs(side) <= 4.1)
        shaft[:, slot & (front > 8.3)] = 0
        face = slot & (front <= 8.3)
        shaft[:, face] = (*tower.GLASS, 255)
        shaft[:, face & (side >= 0)] = (*tower.TEAL, 255)

    # The horizontal palette changes belong to the solid. The restaurant
    # keeps its own amber and blue rooms during every tower light program.
    night = sunlight.copy()
    solid = night[..., 3] != 0
    pixels = sunlight[solid, :3]
    ink = np.empty_like(pixels)
    assigned = np.zeros(len(pixels), bool)
    for colour, tint in NIGHT.items():
        take = np.all(pixels == colour, axis=-1)
        ink[take] = tint
        assigned |= take
    if not assigned.all():
        raise ValueError(f'Unknown CN Tower material {pixels[~assigned][0]}')
    night[solid, :3] = ink
    return sunlight, night

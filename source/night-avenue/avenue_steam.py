"""Pixel-scale condensation above the bathhouse chimney."""
import math

import numpy as np
from PIL import Image


SIZE = (26, 38)
ANCHOR = (12, 37)
Y, X = np.indices((SIZE[1], SIZE[0]), dtype=float)

# Each parcel is a short wisp which broadens as it leaves the warm vent.
# These fixed phases repeat once per twelve-second traffic cycle.
PHASES = (0, 28, 63, 88, 121, 154, 180, 213, 238, 269, 299, 335)


def steam(frame: int) -> Image.Image:
    """Return a translucent RGBA plume, with the vent at native (12, 37)."""
    density = np.zeros_like(X)
    for index, phase in enumerate(PHASES):
        age = (frame - phase) % 360
        life = 185 + (index % 3) * 7
        if age >= life:
            continue
        t = age / life
        rise = 33 * t
        curl = math.sin(7.4 * t + 1.8 * index) * (0.4 + 2.5 * t)
        center_x = ANCHOR[0] - 6.8 * t - 1.8 * t*t + curl
        center_y = ANCHOR[1] - rise
        width, height = 1.6 + 5.0 * t, 2.9 + 3.0 * t
        # A skewed core and smaller trailing fold give the plume a changing edge.
        local_x = X - center_x + (Y - center_y) * (0.18 + .24 * math.sin(index))
        core = (local_x / width)**2 + ((Y - center_y) / height)**2
        fold = ((local_x - 1.5) / (.72 * width))**2 + ((Y - center_y - 2) / height)**2
        shape = np.maximum(np.maximum(0, 1-core), .65 * np.maximum(0, 1-fold))
        strength = min(t * 15, 1) * (1-t)**.82
        density += shape * strength

    # Broad alpha bands keep adjacent pixels grouped as the wisp drifts by.
    alpha = np.clip(np.round(density * 8) * 7, 0, 70)
    rgba = np.zeros((*X.shape, 4), dtype=np.uint8)
    rgba[..., :3] = (160, 172, 183)
    rgba[..., 3] = alpha.astype(np.uint8)
    return Image.fromarray(rgba)

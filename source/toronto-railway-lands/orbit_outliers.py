"""Limit isolated survey slivers without flattening real shared roofs.

Some 2 m cells at the edges of multi-building envelopes inherit the top
height of a tower elsewhere on the same parcel. Work across ownership
boundaries before any of the landmark-specific refinements. Never apply
this to architectural details, antennas, freestanding objects or sprites.
"""
import numpy as np

from orbit_roofs import height_grid


def supported_height(h, window):
    """Require 32 m² of a tall roof within a 14 m square.

    Do not widen a footprint or raise a single cell. Use the eighth-highest
    local sample only for severe vertical outliers on an otherwise large
    parcel. This leaves slender equipment, setbacks and ordinary parapets
    alone. The input window has a three-cell border on all four sides.
    """
    if max(h.shape) < 8 or h.max() < 40 or np.count_nonzero(h) < 64:
        return h
    crops = np.lib.stride_tricks.sliding_window_view(window, (7, 7))
    tall = h >= 40
    support = np.partition(crops[tall].reshape(-1, 49), -8, axis=1)[:, -8]
    if not np.any(h[tall]-support >= 24):
        return h
    result = h.copy()
    result[tall] = np.where(h[tall]-support >= 24, support, h[tall])
    return result


def corrections(scene, bounds):
    """Sparse overrides for aggregate 2 m survey meshes only."""
    rows = []
    for name, x, y, yaw, unit, key, kind, z, *_ in scene.objects:
        if kind != 'block' or unit != 2 or yaw or z:
            continue
        if not (bounds[0] <= x < bounds[2] and bounds[1] <= y < bounds[3]):
            continue
        h = height_grid(scene.vol[key])
        rows.append((name, int((x-h.shape[1]+1)//2), int((y-h.shape[0]+1)//2), h))
    if not rows:
        return {}
    left = min(x for _, x, _, _ in rows)-3
    top = min(y for _, _, y, _ in rows)-3
    right = max(x+h.shape[1] for _, x, _, h in rows)+3
    bottom = max(y+h.shape[0] for _, _, y, h in rows)+3
    field = np.zeros((bottom-top, right-left), np.int16)
    for _, x, y, h in rows:
        x, y = x-left, y-top
        area = field[y:y+len(h), x:x+h.shape[1]]
        np.maximum(area, h, out=area)
    revised = {}
    for name, x, y, h in rows:
        x, y = x-left, y-top
        new = supported_height(h, field[y-3:y+len(h)+3, x-3:x+h.shape[1]+3])
        if new is not h:
            revised[name] = new
    return revised

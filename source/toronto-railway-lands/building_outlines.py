"""Cache horizontal building ownership for the daylight renderer's silhouette pass."""
import os
from pathlib import Path
import tempfile

import numpy as np


def _islands(mask):
    """Label four-connected components by joining occupied horizontal runs."""
    spans = []
    parents = [0]
    previous = []

    def root(index):
        while index != parents[index]:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    for y, row in enumerate(mask):
        changes = np.flatnonzero(np.diff(np.r_[False, row, False]))
        current = []
        first_overlap = 0
        for left, right in changes.reshape(-1, 2):
            index = len(parents)
            parents.append(index)
            while first_overlap < len(previous) and previous[first_overlap][1] <= left:
                first_overlap += 1
            j = first_overlap
            while j < len(previous) and previous[j][0] < right:
                prior_root = root(previous[j][2])
                this_root = root(index)
                if prior_root != this_root:
                    parents[this_root] = prior_root
                j += 1
            current.append((left, right, index))
            spans.append((y, left, right, index))
        previous = current

    labels = np.zeros(mask.shape, np.uint16)
    compact = {}
    for y, left, right, index in spans:
        label = compact.setdefault(root(index), len(compact) + 1)
        labels[y, left:right] = label
    return labels


def _core_structure(height, unit, anchors=()):
    components = _islands(height > 0)
    areas = np.bincount(components.ravel())
    # Ignore detached roof furniture and other small incidental components.
    large = np.flatnonzero(areas >= max(6, round(28 / unit**2)))
    large = large[large > 0]
    base = np.zeros_like(components)
    for i, component in enumerate(large, 1):
        base[components == component] = i
    upper = base.copy()
    split_at = np.zeros(height.shape, np.uint8)
    last = len(large)

    for index in range(1, len(large) + 1):
        inside = base == index
        top = int(height[inside].max())
        if top * unit < 24:
            continue
        # A surveyed podium can contain named towers that still touch high up.
        # The same centres already register their materials in district_blocks.
        # Within this parcel the rasterizer also requires a real depth break.
        local = [
            p for p in anchors
            if inside[np.clip(round(p[1]), 0, height.shape[0] - 1),
                      np.clip(round(p[0]), 0, height.shape[1] - 1)]
        ]
        if len(local) > 1:
            yy, xx = np.indices(height.shape)
            nearest = np.argmin([(xx - x)**2 + (yy - y)**2 for x, y in local], axis=0)
            level = max(2, round(12 / unit))
            for k in range(len(local)):
                part = inside & (nearest == k) & (height > level)
                if np.count_nonzero(part) * unit**2 < 65:
                    continue
                last += 1
                upper[part] = last
                split_at[part] = level
            continue

        for metres in (8, 14, 22, 32, 44, 60, 82, 102, 126, 150):
            level = max(2, round(metres / unit))
            if (top - level) * unit < 12:
                break
            # Look for occupied tower plates above a physically connected podium.
            plates = _islands((height > level) & inside)
            counts = np.bincount(plates.ravel())
            sizeable = np.flatnonzero(counts >= max(9, round(65 / unit**2)))
            towers = [
                n for n in sizeable
                if n > 0 and (height[plates == n].max() - level) * unit >= 12
            ]
            if len(towers) < 2:
                continue
            for tower in towers:
                part = plates == tower
                last += 1
                upper[part] = last
                split_at[part] = level
            break

    return _pack(base, upper, split_at) if last >= 2 else None


def _pack(base, upper, split_at):
    if max(base.max(), upper.max()) >= 4096:
        raise ValueError('Local building identifiers exceed 12 bits')
    return (base.astype(np.uint32) << 20) | (upper.astype(np.uint32) << 8) | split_at.astype(np.uint32)


def _build(objects, volumes):
    from district_blocks import FAR_LEFT, FAR_TOP, FAR_UNIT, SITES, _extension_grid

    surveyed, _ = _extension_grid()
    plans = {}
    for obj in objects:
        name, x, y, _, unit, model, role = obj[:7]
        if role != 'block':
            continue
        volume = volumes[model]
        h, d, w = volume.shape[:3]
        if unit == FAR_UNIT and name.startswith('City block '):
            left = round((x - FAR_LEFT) / unit - w / 2)
            top = round((y - FAR_TOP) / unit - d / 2)
            # This clipped view holds the original City BUILDINGID at every cell.
            ids = surveyed[top:top+d, left:left+w].copy()
            ids[volume[0, :, :, 3] == 0] = 0
            codes = np.unique(ids[ids > 0])
            if len(codes) > 1:
                base = np.where(ids > 0, np.searchsorted(codes, ids) + 1, 0)
                plans[model] = _pack(base, base, np.zeros_like(base))
                continue

        if unit > 2 and ' / ' not in name:
            continue
        solid = volume[..., 3] != 0
        height = h - np.argmax(solid[::-1], axis=0)
        height[~solid.any(axis=0)] = 0
        names = name.split(' / ')
        anchors = [
            ((east - x) / unit + w / 2 - .5, (south - y) / unit + d / 2 - .5)
            for label, east, south, _ in SITES if label in names and 'facade' not in label.lower()
        ]
        regions = _core_structure(height, unit, anchors)
        if regions is not None:
            plans[model] = regions
    return plans


def load_regions(bake, objects, volumes):
    """Precompute once beside the immutable bake and share across film workers."""
    bake = Path(bake)
    path = bake / 'building_regions_v2.npz'
    if path.is_file() and path.stat().st_mtime_ns >= (bake / 'district.json').stat().st_mtime_ns:
        with np.load(path) as data:
            return {key: data[key] for key in data.files}

    plans = _build(objects, volumes)
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix='.npz', delete=False) as stream:
        temporary = Path(stream.name)
    try:
        np.savez_compressed(temporary, **plans)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return plans

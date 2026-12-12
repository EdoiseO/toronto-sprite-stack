"""Daylight albedos and the solar reflection on Royal Bank Plaza's bronze-gold glass."""
from functools import lru_cache

import numpy as np

from district_blocks import MATERIALS


# Wall, shaded glass, sky glass, mullion, coping, roof, roof shadow.
# Glazing shares a subdued steel-blue sky colour. Masonry retains its diffuse
# red and brown reflection while granite and limestone have separate near-neutrals.
DAY = {
    'office':     '73818a 3e535e 708593 919c9e 9ca7a7 808a8f 596670',
    'glacier':    '627a87 394e5b 8599a4 99a7af adb8ba 84959b 596b75',
    'lagoon':     '506b68 344e50 708682 849691 9ea99e 748786 53696b',
    'silver':     '7f8b90 4a595e 80939b 9aa6a8 abb4af 939f9e 697780',
    'gold':       'ad9156 816b44 b5a475 b69f69 9b8968 858475 655f55',
    'mies':       '46515a 303d49 60717a 727c7f 7c8586 646f75 46515a',
    'ice':        '78888e 465a66 8a9ba2 aab4b3 b9bfba 97a7a6 687a81',
    'condo':      '758086 444f58 74858c 939e9d a5ada4 828e8d 5d686e',
    'masonry':    '886f65 41494d 677779 a89080 b79f8a 827b76 655d5a',
    'sandstone':  '998b77 464e50 778185 b8aa94 c3b79e 98978a 736e66',
    'brick':      '835b52 41464b 687579 a38d80 b39a85 776e6b 594f50',
    'porcelain':  'a5adaf 485660 798992 b1bab9 c3c9c0 9fa9a5 657178',
    'porphyry':   '8e6262 55454d 85686b a37c76 b19587 887d7f 675e66',
    'arena':      '9b8e7d 40515b 73858c b2a79b c2b199 939895 6a777c',
}


@lru_cache(maxsize=1)
def table():
    entries = {}
    glazing = []
    for family, (name, source) in enumerate(MATERIALS.items()):
        colors = [tuple(bytes.fromhex(c)) for c in DAY[name].split()]
        glazing.append(colors[2])
        for j, c in enumerate(source):
            entries[int(c, 16)] = (family, colors[j])
    keys = np.array(sorted(entries), np.uint32)
    return (keys, np.array([entries[k][0] for k in keys], np.uint8),
            np.array([entries[k][1] for k in keys], np.uint8), np.array(glazing, np.uint8))


def _gold_glass(volume, east, south, unit):
    # Stair-stepped survey footprints carry both towers in the same solid.
    # Estimate the true façade plane over a few metres to keep the reflection
    # continuous as it crosses voxel stairs on the diagonal curtain wall.
    ink = volume[..., 3]
    height = ink.shape[0] - np.argmax(ink[::-1] > 0, axis=0)
    height[~np.any(ink, axis=0)] = 0
    d, w = height.shape
    yy, xx = np.indices((d, w))
    world_x = east + (xx + .5 - w/2) * unit
    world_y = south + (yy + .5 - d/2) * unit
    north = (world_x-545)**2 + (world_y+463)**2 < (world_x-592)**2 + (world_y+421)**2
    ex = world_x - np.where(north, 545, 592)
    sy = world_y - np.where(north, -463, -421)
    angle = np.deg2rad(-16.)
    u = ex*np.cos(angle) + sy*np.sin(angle)
    v = -ex*np.sin(angle) + sy*np.cos(angle)
    for z, layer in enumerate(volume):
        zm = z * unit
        if zm < 10:
            continue
        inside = height > z
        rim = np.pad(inside, 1)
        wall = inside & ~((rim[1:-1, :-2] & rim[1:-1, 2:]) &
                          (rim[:-2, 1:-1] & rim[2:, 1:-1])) & (height > z+1)
        if not wall.any():
            continue
        p = np.pad(inside.astype(np.float32), 2)
        nx = np.zeros_like(height, np.float32)
        ny = np.zeros_like(nx)
        for shift in range(5):
            nx += p[shift:shift+d, :w] - p[shift:shift+d, 4:w+4]
            ny += p[:d, shift:shift+w] - p[4:d+4, shift:shift+w]
        norm = np.maximum(1., np.hypot(nx, ny))
        incidence = (-.83*nx - .56*ny)/norm
        # Each tower reflects a continuous diagonal strip of bright sky. It
        # widens across the cut faces of each prism and breaks at the mullions.
        along = np.where(np.abs(nx) > np.abs(ny), v, u)
        center = np.where(north, -7., -12.) + zm*.10
        gap = np.abs(along-center)
        hot = wall & (incidence > .23) & (gap < 9.0)
        soft = wall & (incidence > .12) & (gap < 17.5) & ~hot
        mullion = np.remainder(np.floor(along/unit), 6) == 0
        spandrel = z % 2 == 0
        for mask, glass, frame in ((soft, (205,185,131), (171,147,99)),
                                   (hot, (238,219,163), (194,169,115))):
            layer[mask,:3] = frame if spandrel else glass
            layer[mask & mullion,:3] = frame


def day_block(volume, key, east, south, unit):
    """Replace material albedos in the tagged copy, then unlight the window marks."""
    keys, families, palette, glass = table()
    rgb = volume[..., :3]
    code = (rgb[..., 0].astype(np.uint32)<<16) | (rgb[..., 1].astype(np.uint32)<<8) | rgb[..., 2]
    idx = np.minimum(np.searchsorted(keys, code), len(keys)-1)
    known = keys[idx] == code
    ink = volume[..., 3]
    roof = ink.shape[0]-1 - np.argmax(ink[::-1] > 0, axis=0)
    yy, xx = np.indices(roof.shape)
    family = families[idx[roof, yy, xx]]
    rgb[known] = palette[idx[known]]
    z, y, x = np.where(ink == 254)
    rgb[z, y, x] = glass[family[y, x]]
    ink[z, y, x] = 255
    if key.startswith('Royal Bank Plaza'):
        _gold_glass(volume, east, south, unit)
    return volume

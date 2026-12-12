"""Scene-scale tile, brick and metal finishes on exposed architectural voxels."""
import numpy as np
from PIL import Image, ImageDraw
from buildings import rgba


# Rear wall Y, original wall pigment, service-door X and width, drainpipe X,
# and individual windows (left, bottom, width, height, glazing).
_REAR_WALLS = {
    "bathhouse": (5, "795745", 13, 8, 62, (
        (29, 8, 11, 7, "ab815d"), (43, 8, 11, 7, "405369"))),
    "theater": (5, "633847", 13, 17, 60, (
        (38, 15, 7, 6, "405369"), (49, 15, 7, 6, "ab815d"))),
    "apartments": (5, "5d525e", 35, 8, 61, (
        (11, 6, 8, 6, "405369"), (22, 6, 8, 6, "bf916c"),
        (12, 17, 8, 6, "ab815d"), (23, 17, 8, 6, "405369"),
        (37, 17, 8, 6, "405369"), (49, 17, 8, 6, "bf916c"))),
    "rowhouse": (3, "61535a", 39, 8, 51, (
        (9, 7, 10, 8, "405369"), (23, 7, 10, 8, "ab815d"))),
    "warehouse": (4, "4b5263", 13, 20, 60, (
        (40, 8, 15, 6, "405369"),)),
    "tankhouse": (5, "60515a", 46, 8, 11, (
        (18, 7, 9, 7, "ab815d"), (30, 7, 9, 7, "405369"))),
    "shop": (6, "866457", 13, 8, 55, (
        (28, 6, 8, 7, "ab815d"), (41, 6, 8, 7, "405369"))),
}


def _rear_facade(kind, source, result):
    y, wall_color, door_x, door_w, pipe_x, windows = _REAR_WALLS[kind]
    h, _, w = source.shape[:3]
    wall = (source[:, y, :, :3] == tuple(bytes.fromhex(wall_color))).all(axis=2)
    exposed = wall & (source[:, y - 1, :, 3] == 0)
    paint = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(paint)
    timber = kind in ("rowhouse", "bathhouse")
    right = door_x + door_w - 1
    door_top = 13 if kind in ("theater", "apartments", "warehouse") else 12
    d.rectangle((door_x, 2, right, door_top), fill="#303449")
    d.rectangle((door_x + 1, 2, right - 1, door_top - 1),
                fill="#795342" if timber else "#405369")
    d.line((door_x - 1, door_top + 1, right + 1, door_top + 1), fill="#77788a")
    if kind == "warehouse":
        for z in range(4, door_top - 1, 3):
            d.line((door_x + 1, z, right - 1, z), fill="#2e3c50")
            d.line((door_x + 1, z + 1, right - 1, z + 1), fill="#586574")
    elif kind == "theater":
        d.line((door_x + door_w // 2, 2, door_x + door_w // 2, door_top - 1), fill="#303449")
        for x in (door_x + 2, door_x + 10):
            d.rectangle((x, 7, x + 4, 7), fill="#82909a")
        d.rectangle((door_x + 6, door_top + 3, door_x + 10, door_top + 5), fill="#34323e")
        d.line((door_x + 7, door_top + 4, door_x + 9, door_top + 4), fill="#d0925e")
    else:
        d.rectangle((door_x + 2, door_top - 5, right - 2, door_top - 2),
                    fill="#bf916c" if kind == "bathhouse" else "#2e3c50")
        d.point((right - 1, 6), fill="#9c918b")

    for x, z, ww, hh, glazing in windows:
        xr, zt = x + ww - 1, z + hh - 1
        d.rectangle((x, z, xr, zt), fill="#34323e")
        d.rectangle((x + 1, z + 1, xr - 1, zt - 1), fill="#" + glazing)
        mullion = "#73513f" if timber else "#3d454f"
        for sx in range(x + (3 if timber else 4), xr - 1, 4):
            d.line((sx, z + 1, sx, zt - 1), fill=mullion)
        if timber:
            d.line((x + 1, z + 3, xr - 1, z + 3), fill=mullion)
        d.line((x - 1, z - 1, xr + 1, z - 1), fill="#77788a")

    rows = np.flatnonzero(exposed[:, pipe_x])
    if len(rows):
        pipe_top = int(rows[-1]) - 1
        d.line((pipe_x, 3, pipe_x, pipe_top), fill="#34323e", width=2)
        d.line((pipe_x, 3, pipe_x, pipe_top), fill="#5b6b7c")
        for z in range(6, pipe_top, 7):
            d.line((pipe_x - 1, z, pipe_x + 1, z), fill="#77788a")
    ink = np.asarray(paint)
    mask = exposed & (ink[..., 3] > 0)
    result[:, y, :, :3][mask] = ink[..., :3][mask]


def finish_architecture(kind, source):
    """Dress exposed building materials and service facades on a copy of the model."""
    z, y, x = np.indices(source.shape[:3])
    solid = source[..., 3] != 0
    p = np.pad(solid, 1)
    top = solid & ~p[2:, 1:-1, 1:-1]
    side = solid & (~p[1:-1, 1:-1, :-2] | ~p[1:-1, 1:-1, 2:])
    end = solid & (~p[1:-1, :-2, 1:-1] | ~p[1:-1, 2:, 1:-1])
    rgb = source[...,:3].astype(np.int32)
    ids = (rgb[...,0] << 16) | (rgb[...,1] << 8) | rgb[...,2]
    # Stored as integer offsets so the six approved colour families remain distinct.
    delta = np.zeros(ids.shape, dtype=np.int16)

    def material(palette):
        return np.isin(ids, [int(col,16) for col in palette.split()])

    # Staggered membrane sheets on flat roofs. Their lap joints have a shadow
    # and a narrow raised lip; patches stay wider than a single game pixel.
    deck = top & material("464b60")
    row = (y+2)//12
    seam = (x+4+9*(row%2))%21
    course = (y+2)%12
    deck_panel = (x+4+9*(row%2))//21
    metal = ((deck_panel+row*2)%3-1)*3
    metal = np.where(course==0, -13, np.where(course==1,6,metal))
    metal = np.where((seam==0)&(course>1), -11, metal)
    metal = np.where((seam==1)&(course>5)&(course<11), 7, metal)
    # An occasional soldered repair breaks the regular roof grid.
    repair = (seam>=10)&(seam<15)&(course==5)&((deck_panel+row)%3==0)
    delta[deck] = np.where(repair,10,metal)[deck]

    # The ridge geometry already defines the tile shape. Colour variations run
    # with the ceramic lengths, leaving the stronger existing eave edges intact.
    ceramic = material("387f85 326a76 64a5a2 518995 3c5271 31435f 607a9a 4a6384")
    on_roof = ceramic & (top|side)
    tile_row = (y-2)//5
    tile_x = (x+tile_row%2*4)//9
    roll = (tile_x*3+tile_row*2)%7
    glint = ((x+tile_row%2*4)%9<4)&((y-2)%5==1)&(roll<4)
    low = ((x+tile_row%2*4)%9==8)&((y-2)%5>=2)
    finish = np.where(glint,14,np.where(low,-9,(roll%3-1)*4))
    delta[on_roof] = finish[on_roof]

    # Brick courses wrap around the corners, with slightly varied mortar beds.
    # Restrict them to masonry solids so the glazing, decorative caps and
    # balcony railings retain their original uninterrupted material.
    masonry = material("633847 854653 5d525e 69626d 60515a 594d59 4b5263")
    along = np.where(side,y,x)
    brick_row = (z+1)//4
    brick_x = (along+5*(brick_row%2))//10
    joint = (along+5*(brick_row%2))%10
    offset = ((brick_row*2+brick_x)%4-2)*3
    bed = ((z+1)%4==0)&((joint<8)|((brick_x+brick_row)%3!=0))
    joint_end = (joint==0)&((z+1)%4>0)
    finish = np.where(bed,-12,np.where(joint_end,-9,offset))
    face = masonry & (side|end) & ~top
    delta[face] = finish[face]

    boards = material("795745 61535a 735a50 866457 85634c")
    board = (along+1)%7
    grain = ((along//7)*3+(z//17))%4
    finish = np.where(board==0,-12,np.where((board==1)&(grain<2),7,(grain-2)*2))
    face = boards & (side|end) & ~top
    delta[face] = finish[face]

    if kind == "warehouse":
        # Folded steel roof bays: muted shoulder and seam on the long panels.
        steel = top & material("415570 62758b")
        fold=(x-4)%6
        paint=np.where(fold==1,8,np.where(fold==5,-8,0))
        delta[steel]=paint[steel]
    if kind == "tankhouse":
        barrel = material("966c4d") & (side|end)
        sector = (np.arctan2(y-18,x-45)+np.pi)*(32/(2*np.pi))
        staves = np.floor(sector).astype(int)
        finish = np.where((sector-staves)<.23,-14,((staves*3)%5-2)*3)
        delta[barrel] = finish[barrel]

    result = source.copy()
    result[...,:3] = np.clip(rgb+delta[...,None],0,255)
    if kind in _REAR_WALLS:
        _rear_facade(kind, source, result)
    if kind == 'tankhouse':
        # The narrow door fits between the two existing inner windows.
        result[2:15,38:40,26:33] = rgba('41424b')
        result[2:14,39,27:32] = rgba('735848')
        result[7:12,39,28:31] = rgba('d8a675')
        result[5:7,39,30:32] = rgba('af8b69')
        result[14:16,38:42,25:34] = rgba('87776c')
        result[1:2,38:43,25:34] = rgba('978b81')
        result[0:1,38:45,24:35] = rgba('7d7776')
    elif kind == 'apartments':
        # The original street landing met the first-floor balcony rail. Split
        # that rail around a two-leaf lobby door under the second-floor balcony.
        result[2:14,38:46,30:43] = 0
        result[1:15,37:39,30:43] = rgba('55535a')
        result[2:13,38,31:42] = rgba('6e6159')
        for x in (32,37):
            result[5:12,38,x:x+4] = rgba('d0925e')
            result[5:7,39,x+2:x+3] = rgba('a18a73')
        result[12:15,38:42,30:43] = rgba('827f80')
        result[13:14,41,31:42] = rgba('b39678')
        result[1:2,39:45,30:43] = rgba('a39788')
    return result

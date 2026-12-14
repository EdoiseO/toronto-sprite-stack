"""Printable tile overlay for map.py --png. All status data comes from the register."""
from collections import Counter
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont

import grid


def draw(board, key, recheck):
    unit, left, top = 64, 88, 196
    side = unit * grid.SIDE
    right, bottom = left + side, top + side
    ink, grey = '#142f3c', '#435d69'
    img = Image.new('RGB', (right + left, bottom + 284), '#f8faf9')
    pen = ImageDraw.Draw(img, 'RGBA')

    def label(x, y, s, size, fill=ink, anchor='lm'):
        pen.text((x, y), s, font=ImageFont.load_default(size=size), fill=fill, anchor=anchor)

    def marker(x, y, color, text):
        pen.rounded_rectangle((x-19, y-19, x+19, y+19), 11, color, ink, 3)
        label(x, y, text, 24, ink, 'mm')

    tiles = [r for r in board['rows'].values() if 'surface' in r]
    counts = Counter(t['status'] for t in tiles)
    hints = [t for t in tiles if t['status'] == 'unreviewed' and t['notes'].strip()]
    label(left, 62, 'Toronto coverage', 62)
    label(left, 123, f'Railway Lands and Harbourfront    /    {len(tiles):,} tiles    /    {grid.SIZE} m each', 29, grey)
    stamp = datetime.fromisoformat(board['asOf']).strftime('%d %b %Y, %H:%M UTC')
    label(right, 65, 'GitHub snapshot' if board['live'] else 'Local snapshot', 31, ink, 'rm')
    label(right, 117, stamp, 25, grey, 'rm')

    with Image.open(grid.HERE / 'toronto.webp') as plate:
        img.paste(plate.resize((side, side), Image.Resampling.LANCZOS), (left, top))
    for i, t in enumerate(tiles):
        y, x = divmod(i, grid.SIDE)
        x, y = left + unit*x, top + unit*y
        name = t['status']
        if name != 'unreviewed':
            color = key[name][1]
            pen.rectangle((x, y, x+unit-1, y+unit-1), color + '60')
            marker(x+unit//2, y+unit//2, color, name[0].upper())
        elif t['notes'].strip():
            marker(x+unit//2, y+unit//2, recheck, '?')
    for i in range(grid.SIDE + 1):
        xy = unit * i
        tone = (245, 252, 255, 155 if i % 4 == 0 else 72)
        pen.line((left+xy, top, left+xy, bottom), tone, 2)
        pen.line((left, top+xy, right, top+xy), tone, 2)
        if i < grid.SIDE:
            mid = xy + unit//2
            for y in (top-26, bottom+27):
                label(left+mid, y, f'C{i+1:02d}', 21, grey, 'mm')
            for x in (left-36, right+36):
                label(x, top+mid, f'R{i+1:02d}', 21, grey, 'mm')
    for i, (status, (name, color, _)) in enumerate(key.items()):
        x, y = left + 20 + 342*i, bottom + 102
        marker(x, y, color, '-' if status == 'unreviewed' else status[0].upper())
        label(x+35, y, f'{name}  {counts[status]:,}', 26)
    marker(left+20, bottom+173, recheck, '?')
    ids = '    '.join(t['id'] for t in hints[:8])
    if len(hints) > 8:
        ids += f'    +{len(hints)-8} more'
    label(left+55, bottom+173, f'Rechecks ({len(hints)})    {ids}', 26)
    label(right, bottom+173, 'North up    /    Use the live map to check claims', 23, grey, 'rm')
    label(left, bottom+243, 'Toronto Sprite Stack    /    ' + grid.CREDIT, 21, grey)
    return img

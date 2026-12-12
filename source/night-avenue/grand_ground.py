"""Pixel-paved four-arm boulevard. Map Y is the foreshortened world Y."""
from PIL import Image

from grand_lots import BAYS, CHERRY_COURTS, CROSS, EXTENT
from junction_ground import (
    GroundPen as JunctionPen, _bay_markings, _curbs, _lamp_pools, _paved_atlas,
    _private_paving as _site_paving, _ramps, _weathered_paint, _wet_asphalt,
)
from studio import SQUASH


LEFT, TOP, RIGHT, BOTTOM = EXTENT
SIZE = (RIGHT - LEFT, BOTTOM - TOP)
MAIN = (100, 284)
CROSS_LANES = (251.28, 275.76, 300.24, 324.72)


class GroundPen(JunctionPen):
    def __init__(self, image):
        super().__init__(image, EXTENT)


def _private_paving(p, objects):
    _site_paving(p, objects, CROSS)


def _road_mask():
    image = Image.new('L', SIZE)
    p = GroundPen(image)
    lo, hi = CROSS
    p.rect(MAIN[0], TOP, MAIN[1] - 1, BOTTOM, 255)
    p.rect(LEFT, lo, RIGHT, hi - 1, 255)
    # Stone returns round each corner. Both curb ramps stay outside the radius.
    for x, dx in ((100, -1), (283, 1)):
        for y, dy in ((lo, -1), (hi - 1, 1)):
            p.poly([(x, y), (x, y+4*dy), (x+dx, y+2*dy),
                    (x+3*dx, y+dy), (x+8*dx, y)], 255)
    return image


def _lane_arrow(p, x, y, dx, dy, turn, ink):
    """One split arrow constructed in world units and projected onto the ground."""
    # Clockwise from travel is the driver's right on a map whose positive Y is south.
    side_x, side_y = -dy * turn, dx * turn
    def at(along, side):
        return x+dx*along+side_x*side, y+SQUASH*(dy*along+side_y*side)
    def poly(points):
        p.poly([at(a, b) for a, b in points], ink)
    poly([(-12,-1), (4,-1), (4,-4), (13,0), (4,4), (4,1), (-12,1)])
    poly([(-7,0), (-2,4), (0,7), (0,9), (-3,9), (1,15),
          (5,9), (2,9), (2,6), (0,3), (-4,0)])


def _markings(image):
    ink = Image.new('RGBA', SIZE)
    p = GroundPen(ink)
    yellow, bronze, gray, white = '#bb975e', '#927749', '#939d9c', '#b5b9af'
    shoulder = '#63717c'
    for start, end in ((TOP, 202), (374, BOTTOM)):
        for x, color in ((190,yellow), (193,bronze)):
            p.rect(x, start, x+1, end, color)
        for x in (157, 225):
            for y in range(start//34*34, end+1, 34):
                a, b = max(start,y), min(end,y+13)
                if a <= b:
                    p.rect(x, a, x+1, b, gray)
        for x in (123, 260):
            p.line([(x,start), (x,end)], shoulder)

    for start, end in ((LEFT, 78), (307, RIGHT)):
        for y, color in ((286,yellow), (289,bronze)):
            p.rect(start, y, end, y, color)
        for y in (263.52, 312.48):
            for x in range(start//47*47, end+1, 47):
                a, b = max(start,x), min(end,x+18)
                if a <= b:
                    p.rect(a, y, b, y+1, gray)
        for y in (238.6, 336.7):
            p.line([(start,y),(end,y)], shoulder)

    # Stop bars span the approaching half only. Four sets of zebra bars connect
    # directly to the tactile ramps in the furnishing strips on either side.
    for box in ((194,203,260,205), (123,371,189,373),
                (79,239,81,285), (303,290,305,337)):
        p.rect(*box, white)
    for y in (207,363):
        for x in range(101,283,11):
            p.rect(x, y, x+5, y+6, white)
    for x in (84,294):
        for y in range(223,353,8):
            p.rect(x, y, x+6, y+3, white)
    # Under left-hand traffic rules the curb lane also serves left turns and
    # the lane by the median also serves right turns.
    for y, dy, outer, inner in ((177,1,243,209), (399,-1,141,175)):
        _lane_arrow(p, outer, y, 0, dy, -1, gray)
        _lane_arrow(p, inner, y, 0, dy, 1, gray)
    for x, dx, outer, inner in ((45,1,251.28,275.76), (339,-1,324.72,300.24)):
        _lane_arrow(p, x, outer, dx, 0, -1, gray)
        _lane_arrow(p, x, inner, dx, 0, 1, gray)
    _bay_markings(p, BAYS,white,gray)
    return _weathered_paint(image,ink)


def ground_atlas(objects):
    objects = list(objects)
    pavement = _paved_atlas(objects, EXTENT, CROSS, CHERRY_COURTS)
    mask = _road_mask()
    pavement = _wet_asphalt(pavement, mask, EXTENT, CROSS, CROSS_LANES)
    pavement = _curbs(pavement, mask, EXTENT, CROSS)
    pavement = _markings(pavement)
    _ramps(GroundPen(pavement), CROSS)
    return _lamp_pools(pavement, objects, mask, EXTENT, CROSS)

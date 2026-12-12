"""Parcels, paid curb parking and signal foundations for the four-arm boulevard."""
from dataclasses import replace
import math

from assemble_avenue import Site, front_reach
from avenue_landscape import _ground_bounds
from avenue_outer_lots import BANDS, plan_size
from avenue_parking import Bay
from junction_lots import (
    BATH as OLD_BATH, CLOCK as OLD_CLOCK, MARKET as OLD_MARKET,
    THEATER as OLD_THEATER, CHERRY_COURTS as OLD_COURTS, MEWS,
    avenue_site, cross_site, district as original_district,
)
from junction_signals import SIGNAL_SIZES, _BASE_CENTER
from studio import SQUASH


CROSS = (222, 354)
EXTENT = (-745, -450, 1129, 1070)
BAYS = (
    Bay('east', 264, 95, 284, 134), Bay('east', 264, 134, 284, 173),
    Bay('west', 100, 430, 120, 469), Bay('west', 100, 469, 120, 508),
)
# Far-side fixtures face the arriving traffic. Every approach has two heads.
SIGNAL_BASES = ((96, 217, 0), (288, 359, 180),
                (290, 218.88, 90), (94, 357.12, -90))


def _offset_y(y):
    return y - 40 if y < 288 else y + 40


def _move(site):
    return replace(site, y=_offset_y(site.y))


BATH, THEATER, CLOCK, MARKET = map(_move, (OLD_BATH, OLD_THEATER, OLD_CLOCK, OLD_MARKET))
CHERRY_COURTS = tuple((l, _offset_y(t), r, _offset_y(b)) for l, t, r, b in OLD_COURTS)


def signal_axis(site):
    return 'main' if site.angle % 180 == 0 else 'cross'


def signal_sites():
    kind = 'main-signal'
    width, depth, _ = SIGNAL_SIZES[kind]
    dx, dy = _BASE_CENTER[0] - width / 2, _BASE_CENTER[1] - depth / 2
    result = []
    for bx, by, yaw in SIGNAL_BASES:
        a = math.radians(yaw)
        x = bx - (math.cos(a) * dx - math.sin(a) * dy)
        y = by - SQUASH * (math.sin(a) * dx + math.cos(a) * dy)
        result.append(Site(kind, x, y, yaw))
    return result


def _end_blocks(objects):
    """Carry the housing rows and both sides of the avenue past the orbit edges."""
    result = [
        avenue_site('grocer-flats', 'west', -272, 1.42),
        avenue_site('corner-hotel', 'east', -280, 1.48),
        avenue_site('bookshop', 'west', 939, 1.38),
        avenue_site('glass-tower', 'east', 958, 1.37),
    ]
    kinds = ('grocer-flats', 'warehouse', 'balcony-flats', 'rowhouse',
             'bookshop', 'apartments', 'mansion-tower', 'market-hall')
    for i, (l, r, _, angle, _) in enumerate(BANDS):
        offset = -40 if l < 192 else 40
        l, r = l + offset, r + offset
        row = [_ground_bounds(site) for site in objects if l < site.x < r]
        near = min(s[1] for s in row)
        far = max(s[3] for s in row)
        for k, edge, direction in ((kinds[i], near, -1), (kinds[-i-1], far, 1)):
            width, length = plan_size(k, (), angle)
            scale = min(1.37, (r - l - 4) / width)
            x = r - width * scale / 2 - 1 if angle == -90 else l + width * scale / 2 + 1
            y = edge + direction * (11 + length * scale * SQUASH / 2)
            result.append(Site(k, x, y, angle, scale))
    return result


def _outer_frontages():
    """The next blocks across the outer mews close the skyline at oblique angles."""
    result = []
    shops = ('bookshop', 'grocer-flats', 'balcony-flats', 'shop',
             'mansion-tower', 'apartments', 'warehouse')
    stations = (-244, -166, -87, -8, 71, 128, 450, 531, 612, 693, 774, 855)
    for index, (mews, side) in enumerate(((-485, -1), (876, 1))):
        for n, y in enumerate(stations):
            kind = shops[(n + 3 * index) % len(shops)]
            scale = (1.15, 1.22, 1.17)[n % 3]
            if mews == -485 and y == 128:
                # The short apartment frontage fits between the tower and corner rowhouses.
                scale, y = 1.0, 123
            x = mews + side * (8 + front_reach(kind, ()) * scale)
            result.append(Site(kind, x, y, -90 if side == -1 else 90, scale))
        for n, (left, right) in enumerate(((-688, -602), (-594, -496))
                                           if side == -1 else ((888, 977), (988, 1081))):
            for bank, kind in (('north', ('market-hall', 'rowhouse')[n]),
                               ('south', ('apartments', 'tankhouse')[n])):
                result.append(_move(cross_site(kind, bank, left, right, 1.27)))
    return result


def district():
    """Return static sites with the corridors, thresholds and cycle bays registered."""
    inner = [_move(site) for site in original_district() if site.kind not in SIGNAL_SIZES]
    perimeter = _end_blocks(inner) + _outer_frontages()
    for x in (94, 290):
        for y in (-253, 936):
            perimeter.append(Site('lantern', x, y, 0 if x < 192 else 180, .99))
    for y in (218, 358):
        for x in (-619, -505, 917, 1038):
            perimeter.append(Site('lantern', x, y, 90 if y < 288 else 270, .97))
    return inner + perimeter + signal_sites()

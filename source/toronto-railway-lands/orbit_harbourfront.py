"""Toronto's York Slip, Harbour Square and ferry approach. See HARBOURFRONT.md.

Local u runs along Queens Quay towards Yonge. v increases towards the lake.
This part of the shoreline is rotated a further 10 degrees from Bremner.
"""
import math

import numpy as np

from orbit_materials import facade

from orbit_southcore import (
    _Site, _rect, _rgb, _garden, _plant, _equipment, _membrane, _entrance,
    SILVER, CHARCOAL, SEAM, STONE, ROOF, MOSS, GLASS, CLEAR, WOOD, LAMP,
)


ANGLE = -26
C, S = math.cos(math.radians(26)), math.sin(math.radians(26))
PIER = 'Survey block 461250'
CONFERENCE = 'Survey block 461285'
YORK = 'Survey block 461290'
SQUARE = 'Survey block 461291'
HOTEL = 'Survey block 461313'
HARBOUR = 'City tower 461313'
LANDING = 'City block 21 / 17'
QUAY = 'City block 21 / 16'

# Tight bounds on occupied 2 m cells of the eight original parcels. The hotel
# crosses a survey seam. Its two halves must be cleared in different passes.
PARCELS = {
    PIER: (366, 382, 524, 542), CONFERENCE: (690, 750, 400, 495),
    YORK: (405, 462, 522, 570), SQUARE: (405, 652, 521, 642),
    HOTEL: (696, 755, 522, 586), HARBOUR: (716, 798, 522, 654),
    LANDING: (697, 716, 653, 697), QUAY: (804, 815, 526, 558),
}


def reserve(name, heights, x, y):
    """Remove only these structures. Both generic City blocks may have neighbours."""
    if name not in PARCELS:
        return heights
    left, right, back, front = PARCELS[name]
    u, v = C*x-S*y, S*x+C*y
    replace = (u > left) & (u < right) & (v > back) & (v < front)
    if name == LANDING:
        replace &= heights == 4
    if name == QUAY:
        replace &= heights == 18
    return np.where(replace, 0, heights)


PRECAST = (0xcbbfae, 0x474954)
LIMESTONE = (0xe3dccc, 0x5f6470)
FLINT = (0x8e857b, 0x31313c)
BRONZE = (0x5e534a, 0x292532)
BLUE = (0x186697, 0x214971)
RUBY = (0xb4463d, 0x652d30)
TRIM = (0xdde4dc, 0x8296a6)


class _Shore(_Site):
    def __init__(self, mesh, placement):
        super().__init__(mesh, placement)
        self.transform, _ = placement(0, 0, 0, ANGLE, 1)

    def walls(self, ring, lo, hi, levels, skin):
        # _Site accepts a tuple of different materials, one per face. A single
        # two-colour swatch here is uniform all the way around the ring.
        if isinstance(skin, tuple) and isinstance(skin[0], int):
            skin = (skin,)*len(ring)
        super().walls(ring, lo, hi, levels, skin)


def _rooms(width, floors, style, seed):
    """Tint each suite independently, keeping adjacent panes in the same room."""
    hotel = style == 'westin'
    york = style == 'york'
    count = max(1, round(width/(3.65 if hotel else 4.25)))
    y, x = np.indices((floors*5, count*6))
    row, bay = y//5, x//6
    # A fixed generator per wall keeps hotel rooms stable between scene bakes.
    rng = np.random.default_rng(seed)
    key = rng.integers(0, 1000, (floors, count))[row, bay]
    sky = ((row//4*11+bay*17+seed) % 9 - 4)*3 + (key % 13 - 6)
    pane = 0x52768b if hotel else 0x728f9c if york else 0x5b7c8f
    day = (_rgb(pane)+sky[..., None]).astype(np.uint8)
    night = (_rgb(0x192e42)+(sky//3)[..., None]).astype(np.uint8)
    warm = key % 11 < 9
    on = key < (345 if hotel else 263)
    blinds = (key % 17 < 4) & (y % 5 == 4)
    day[blinds] = np.minimum(255, day[blinds].astype(int)+33)
    on &= ~blinds
    night[on & warm] = _rgb(0xb37b50)
    night[on & ~warm] = _rgb(0x608eaa)
    night[on & warm & (key % 3 == 0)] = _rgb(0xffd79b)
    night[on & ~warm & (key % 3 == 0)] = _rgb(0xabcee0)

    def stripe(mask, colour):
        day[mask], night[mask] = map(_rgb, colour)

    stripe(x % 6 == 3, BRONZE if hotel else SEAM)
    if york:
        # Number One York Quay has green and blue frames, with occasional
        # rust-coloured ends. Carry the colours around the balcony returns.
        stripe(y % 5 == 0, SILVER)
        stripe(y % 5 == 1, (0x748d92, 0x314450))
        stripe((x % 6 == 0) & (bay % 3 == 0), (0x31877e, 0x194341))
        stripe((x % 6 == 0) & (bay % 3 != 0), (0x376d95, 0x213452))
        stripe((x == 0) & (seed % 4 == 1), RUBY)
    elif hotel:
        stripe(y % 5 == 0, PRECAST)
        stripe(y % 5 == 1, BRONZE)
        stripe(x % 6 == 0, LIMESTONE)
    else:
        stripe(x % 6 == 0, FLINT)
        stripe(y % 5 == 1, STONE)
        stripe(y % 5 == 0, LIMESTONE)
        stripe((x % 12 == 0) | (x == 6*count-1), PRECAST)
    return day, night


def _edges(ring):
    points = np.asarray(ring, float)
    return zip(points, np.roll(points, -1, axis=0))


def _tower(site, ring, base, cap, levels, style):
    """Recessed windows and extruded vertical precast piers follow each fold."""
    site.phase += 1
    for k, (p, q) in enumerate(_edges(ring)):
        width = math.dist(p, q)
        material = _rooms(width, levels, style, site.phase*100+k)
        site.wall(p, q, base, cap-1, material)
        site.wall(p, q, cap-1, cap, SILVER if style == 'york' else LIMESTONE)
        if width < 7:
            continue
        across = (q-p)/width
        out = np.array([across[1], -across[0]])
        count = material[0].shape[1]//6
        stride = 1 if style == 'westin' else 3 if style == 'york' else 2
        for j in range(0, count, stride):
            origin = p+across*(j+.0833)*width/count
            a, b = origin-.28*across, origin+.28*across
            c, d = a+.46*out, b+.46*out
            site.wall(a, c, base, cap, FLINT)
            site.wall(c, d, base, cap, SILVER if style == 'york' else PRECAST)
            site.wall(d, b, base, cap, STONE)
            site.quad((*a, cap), (*c, cap), (*b, cap), SILVER)
        if style == 'square' and width > 35:
            # Juliet rails run close to the windows in each stack. Keep the
            # returns off the foreground face of the vertical piers.
            for i in range(1, levels):
                z = base+i*(cap-1-base)/levels
                a, b = p+.3*out, q+.3*out
                site.wall(a, b, z+1.125, z+1.3, BRONZE)
                site.quad((*a, z+.24), (*b, z+.24), (*p, z+.24), PRECAST)
    site.lid(ring, cap, ROOF)
    _coping(site, ring, cap)


def _coping(site, ring, z, rise=.55):
    """Wrap the roof edge with a narrow coping visible from either side."""
    for p, q in _edges(ring):
        a, b = (q-p)/math.dist(p, q)
        inside = np.array([-b, a])*.625
        site.wall(p, q, z, z+rise, LIMESTONE)
        site.wall(q+inside, p+inside, z, z+rise, SEAM)
        site.quad((*p, z+rise), (*q, z+rise), (*(p+inside), z+rise), SILVER)


def _plinth(site, ring, height, levels, top, side=PRECAST):
    """A darker glazed public floor below horizontal parking and service ribbons."""
    site.walls(ring, 0, 4.75, 1, 'lobby')
    for p, q in _edges(ring):
        for i in range(levels):
            step = (height-5.5)/levels
            z = 4.75+i*step
            site.wall(p, q, z, z+.56*step, side)
            site.wall(p, q, z+.56*step, z+step, SEAM)
        site.wall(p, q, height-.75, height, LIMESTONE)
    site.lid(ring, height, top)
    _coping(site, ring, height)


def _lobby(site, ring, inset):
    """Open the full service-drive width below the projecting upper storeys."""
    recessed = [inset.get(index, p) for index, p in enumerate(ring)]
    site.walls(recessed, 0, 5, 1, 'lobby')
    if inset:
        # Reverse the flat strips so the underside is visible from the street.
        first = len(site.points)
        site.lid(ring, 5, FLINT, step=.75)
        for i in range(first, len(site.points)):
            p, q, r = site.points[i]
            site.points[i] = (p, r, q)


def _harbour_square(site):
    """Split a single broad 114 m survey extrusion into folded slabs and gardens."""
    # At the west end of the block the gap between the two Number One York
    # Quay towers overlooks the parking deck and York Street Slip.
    garage = [(419, 564), (491, 561), (530, 603), (535, 614),
              (532, 638), (442, 638), (442, 617), (434, 608), (419, 592)]
    _plinth(site, garage, 10.5, 2, MOSS, STONE)
    site.panes(_rect(449, 534.5, 21, 17), 0, 7., 1, 'lobby', _membrane(21, 17))
    _entrance(site, 450, 526, 12, -1, 5.25)
    _garden(site, 468, 582, 10.5, 62, 22, 7)
    _garden(site, 485, 616, 10.5, 70, 22, 8)
    site.deck(480, 599, 10.7, 72, 3.5, LIMESTONE)
    for j in range(6):
        u = 450+14*j
        _plant(site, u, 632, 10.5, 1.15+.18*(j % 3))
        site.box(u+3, 632, 10.5, 3, 1., .62, STONE, WOOD)
        site.box(u+4.75, 632, 10.5, .35, .35, 1.15, SEAM, LAMP)
    for north in (True, False):
        v = 522 if north else 594
        top = 112 if north else 114
        ring = [(407, v), (419, v), (420, v+2), (430, v+3), (431, v+2),
                (443, v+4), (438, v+20), (432, v+40), (431, v+44),
                (421, v+42), (416, v+45), (410, v+44), (409, v+35),
                (409, v+28), (407, v+16)]
        inset = {} if north else {0: (409, 594), 7: (431.5, 624), 8: (431, 634),
                                  9: (421, 634), 10: (416, 634.5), 11: (410, 634),
                                  12: (409.5, 629), 14: (409, 610)}
        _lobby(site, ring, inset)
        _tower(site, ring, 5, top-4, 38 if north else 39, 'york')
        _equipment(site, 423, v+21, top-4, 12, 19, 3.5, horizontal=False, lamps=True)
        for side in (-1, 1):
            site.box(424, v+21+side*13, top-4, 15, 2, 1, SEAM, SILVER)

    # The seventh-floor terrace belongs to 33 Harbour Square. Its open
    # central garden is framed by the two diagonals of the residential wings.
    terrace = [(512, 545), (536, 523), (605, 523), (621, 540), (645, 540),
               (646, 552), (611, 594), (517, 584), (505, 569)]
    _plinth(site, terrace, 21, 5, MOSS)
    _garden(site, 569, 536, 21, 59, 15, 6)
    _garden(site, 568, 564, 21, 48, 16, 5)
    for j in range(16):
        u = 532+j*5
        v = 550+1.8*math.sin(j*.65)
        site.box(u, v, 21, 5.25, 2.5, .18, STONE, LIMESTONE)
        if j % 2:
            _plant(site, u, v-3.2, 21, .9)
    for u in (557, 582):
        _plant(site, u, 579, 21, 1.32)
        site.box(u+3, 579, 21, 3.5, .8, .7, STONE, WOOD)

    harbourside = [(489, 522), (511, 522), (511, 544), (554, 592),
                   (556, 615), (555, 641), (533, 641), (533, 607), (489, 560)]
    square = [(629, 523), (647, 523), (651, 553), (602, 603),
              (601, 628), (582, 628), (581, 597), (629, 548)]
    for ring, plants, inset in (
            (harbourside, [(500, 541), (544, 618)], {4: (552, 615), 5: (552, 641)}),
            (square, [(639, 540), (592, 609)], {4: (601, 626), 5: (582, 625.5)})):
        _lobby(site, ring, inset)
        _tower(site, ring, 5, 109.5, 36, 'square')
        for x, y in plants:
            _equipment(site, x, y, 109.5, 11, 18, 4., horizontal=False, lamps=True)
    for x, y, direction in ((522, 576, 1), (615, 576, -1)):
        for delta in range(-16, 17, 4):
            site.box(x+delta, y+delta*direction, 109.5, 3.5, 4., 1.5, SEAM, SILVER)


def _court(site):
    """The outdoor tennis court sits along Queens Quay, on the hotel terrace."""
    x, y, z = 754.5, 532.5, 19.
    # Doubles sidelines, singles alleys, two service lines and centre service.
    j, i = np.indices((65, 145))
    u, v = abs(i-72), abs(j-32)
    lines = (((v == 22) | (v == 16)) & (u <= 48)) | ((u == 48) & (v <= 22))
    lines |= ((u == 26) & (v <= 16)) | ((v == 0) & (u <= 26))
    layout = np.where(lines, 2, (u < 48) & (v < 22))
    colours = ((0x5e8c77, 0x233f3e), (0x44748c, 0x23384b), TRIM)
    tile = np.array([[*map(_rgb, p)] for p in colours], np.uint8)[layout]
    site.box(x, y, z, 36, 16, .25, SEAM, (tile[:, :, 0], tile[:, :, 1]))
    site.box(x, y, z+.25, .25, 12.5, 1, CHARCOAL, TRIM)
    for side in (-1, 1):
        site.box(x, y+side*8, z+.25, 36, .25, .5, SEAM)
        site.box(x+side*18, y, z+.25, .25, 16, .5, SEAM)
        for v in (-8, 0, 8):
            site.box(x+side*18, y+v, z+.25, .25, .25, 3., SEAM)
        site.box(x+side*18, y, z+3.25, .25, 16, .25, SEAM)
        site.box(x, y+side*8, z+3.25, 36, .25, .25, SEAM)
        site.box(x, y+side*8, z+.25, .25, .25, 3., SEAM)


def _restaurant(site):
    """Project the round dining room above the southern tower."""
    theta = np.arange(24)*math.pi/12
    circle = np.column_stack((np.cos(theta), np.sin(theta)))
    for r, base, top, style, roof in (
            (12.5, 109.5, 112, BRONZE, PRECAST),
            (15.5, 112, 113.5, LIMESTONE, PRECAST),
            (15., 113.5, 118, 'lobby', ROOF),
            (15.6, 118, 119, LIMESTONE, PRECAST),
            (11., 119, 120.5, SEAM, ROOF)):
        ring = (776, 592)+r*circle
        site.walls(ring, base, top, 1, style)
        # Two annular overhangs cast a distinct shadow below the round window.
        if r in (15.5, 15.6):
            inside = 12.25 if r == 15.5 else 14.75
            for k, (p, q) in enumerate(_edges(ring)):
                v = p-(r-inside)*circle[k]
                site.quad((*p, base), (*v, base), (*q, base), BRONZE)
        if top in (119, 120.5):
            site.lid(ring, top, roof, step=.4)
    for s in (-1, 1):
        site.deck(776+s*3, 592, 120.625, 4, 7, CHARCOAL)
        for dy in range(-3, 4):
            site.deck(776+s*3, 592+dy, 120.75, 4, .25, SEAM)


def _westin(site):
    """Flat north tower, lower diagonal bank and the round-topped lake tower."""
    podium = [(699, 524), (794, 524), (792, 622), (738, 622),
              (738, 596), (699, 557)]
    _plinth(site, podium, 19, 3, STONE)
    _court(site)
    # Garden terrace overlooking the ferry approach. The southern corner
    # narrows quickly where the middle room bank meets the lake tower.
    _garden(site, 749, 610, 19, 16, 15, 3)
    for i in range(6):
        u, v = 707+6*i, 558+6*i
        site.box(u, v, 19, 3, 2, .45, STONE, MOSS)
        _plant(site, u, v, 19.45, .72+.12*(i % 3))
        site.box(u+2, v-2, 19, 2.5, .9, .6, FLINT, WOOD)
        site.box(u+1.75, v+1.75, 19, .38, .38, 1.5, SEAM, LAMP)
    _garden(site, 783, 538, 19, 16, 23, 3)
    _garden(site, 766, 551, 19, 32, 13, 4)
    site.panes(_rect(784, 569, 12, 23), 19, 23.75, 1, 'lobby', CLEAR)
    for y in range(559, 581, 3):
        site.box(784, y, 23.75, 12.25, .3, .25, SILVER)
    for i in range(4):
        site.box(791, 531+i*8, 19, .38, .38, 1.25, SEAM, LAMP)

    north = [(699, 524), (729, 524), (729, 557), (715, 557), (699, 541)]
    rooms = [(715, 557), (729, 557), (729, 554), (736, 554), (739, 551),
             (743, 556), (739, 560), (762, 583), (759, 585), (760, 602)]
    south = [(759, 585), (791, 585), (791, 618), (777, 618), (760, 602)]
    _tower(site, north, 19, 107, 29, 'westin')
    _tower(site, rooms, 19, 81.25, 21, 'westin')
    _tower(site, south, 19, 109.5, 30, 'westin')
    _equipment(site, 714, 536, 107, 17, 15, 3.75, lamps=True)
    _equipment(site, 732, 560.5, 81.25, 12, 6, 2.5)
    for k in range(7):
        site.box(735+3*k, 567+3*k, 81.25, 3, 4, 1.25, SEAM, STONE)
    _restaurant(site)
    # Porte-cochère facing the Bay Street drive, below the east-west bridge.
    site.box(696, 544, 6, 7, 22, .7, BRONZE, CLEAR)
    site.deck(696, 544, 6, 7, 22, STONE, underside=True)
    for v in (535, 541, 547, 553):
        site.box(693, v, 0, .65, .65, 6., PRECAST)
        site.box(696, v, 6.7, 7, .4, .25, SILVER)


def _conference(site):
    """The hotel and 11 Bay meet above the street, with a second span to 33."""
    lower = [(693, 408), (700, 402), (742, 402), (746, 405),
             (746, 483), (738, 491), (703, 491), (693, 480)]
    ballroom = [(694, 424), (711, 403), (728, 403), (745, 424),
                (745, 468), (733, 482), (705, 482), (694, 467)]
    site.walls(lower, 0, 6.5, 1, 'lobby')
    site.walls(lower, 6.5, 7.5, 1, PRECAST)
    site.walls(lower, 7.5, 12.5, 1, 'reveal')
    site.panes(lower, 12.5, 13.75, 1, PRECAST)
    for y in range(411, 479, 7):
        for x in (693, 746):
            site.box(x, y, 0, 1.25, 1.5, 13.75, LIMESTONE, STONE)
    site.walls(ballroom, 13.75, 17.75, 1, FLINT)
    site.panes(ballroom, 17.75, 18.75, 1, PRECAST)
    _coping(site, lower, 13.75)
    _coping(site, ballroom, 18.75, .375)
    site.deck(718.5, 443.5, 18.875, 19, 55, _membrane(19, 55))
    for u in (702, 736):
        site.deck(u, 446, 18.875, 13, 44, _membrane(13, 44))
        for v in (436, 455):
            site.box(u, v, 18.875, 5, 3, .75, STONE, SEAM)
    for v in (423, 465):
        _equipment(site, 719, v, 18.875, 11, 6.5, 1.5)
    site.box(719, 444, 18.875, 8, 29, .65, SEAM, CLEAR)
    for y in range(430, 459, 3):
        site.box(719, y, 19.5, 8, .35, .25, SILVER)
    for u, v, w, d in ((723, 507, 4., 36.), (674, 542.5, 53., 4.)):
        site.box(u, v, 7.75, w+.5, d+.5, .875, FLINT, BRONZE)
        site.deck(u, v, 7.75, w+.5, d+.5, STONE, underside=True)
        site.walls(_rect(u, v, w, d), 8.625, 11.875, 1, 'lobby')
        site.box(u, v, 11.875, w+.5, d+.5, .625, SILVER, ROOF)
        for k in np.arange(-max(w, d)/2+2, max(w, d)/2, 4):
            x, y = (u+k, v) if w > d else (u, v+k)
            site.box(x, y, 8.625, .36 if w > d else w+.4,
                     d+.4 if w > d else .36, 3.25, LIMESTONE)


def _ticket_booths(site):
    """The diagonal queue faces the park, with eight blue numbered windows."""
    # Local x points northeast along the counter. -y faces the queue.
    axis = np.array((.64, -.768))
    cross = np.array((.768, .64))

    def block(x, y, z, w, d, h, ink, top=None):
        ring = (_rect(x, y, w, d) @ np.stack((axis, cross)))+(723, 619)
        site.walls(ring, z, z+h, 1, ink)
        p, q, _, r = ring
        site.quad((*p, z+h), (*q, z+h), (*r, z+h), top or ink)
        if z:
            site.quad((*p, z), (*r, z), (*q, z), SEAM)

    block(0, 0, 4, 26, 8, .65, TRIM, ROOF)
    block(0, -4, 3.625, 26, .25, 1.25, BLUE)
    # Three-by-five numeral bitmaps, viewed from the northwest.
    numerals = (0o26227, 0o71747, 0o71717, 0o55711,
                0o74717, 0o74757, 0o71111, 0o75757)
    for i, digits in enumerate(numerals):
        x = 3*i-10.5
        block(x, 0, 0, 2.25, 2.75, 4, BLUE)
        block(x, -1.4, .98, 1.75, .24, 1.8, GLASS)
        block(x, -1.6, 1., 2., .45, .25, SILVER)
        block(x, -1.6, 2.5, 1.75, .25, .25, LAMP)
        mask = np.array([[(digits >> (3*y+j)) & 1 for j in range(3)]
                         for y in range(5)])
        number = tuple(np.where(mask[..., None], _rgb(t), _rgb(b)).astype(np.uint8)
                       for t, b in zip(TRIM, BLUE))
        p = (723, 619)+(x-.35)*axis-4.3*cross
        site.wall(p, p+.7*axis, 3.75, 4.75, number)
    for x in np.arange(-12, 13, 3):
        block(x, -6, 1., .2, 6.5, .15, SILVER)
        for y in (-9, -3):
            block(x, y, 0, .2, .2, 1., SEAM)


def _terminal(site):
    # A low roof with a recessed centre, behind the tickets. Leave an apron
    # along the water for the three moving ferry landings in orbit_harbour.
    apron = [(718, 642), (738, 622), (790, 622), (790, 647),
             (764, 647), (763, 649), (730, 649)]
    site.panes(apron, 0, 5, 1, 'lobby', ROOF)
    north = [(731, 633), (741, 623), (789, 623), (789, 647),
             (766, 647), (766, 638), (757, 629), (742, 629),
             (733, 637)]
    site.walls(north, 5, 10, 1, 'reveal')
    site.panes(north, 10, 11.125, 1, PRECAST, STONE)
    _equipment(site, 778, 636, 11.125, 10, 6, 1.5)
    _coping(site, north, 11.125)
    site.deck(749, 637, 5.125, 20, 10, _membrane(20, 10))
    site.box(749, 637, 5.125, 14., 6., .875, SEAM, CLEAR)
    for u in range(743, 756, 3):
        site.box(u, 637, 6., .375, 6., .25, SILVER)
    for u in range(732, 765, 4):
        site.box(u, 647, 5, .5, 3, 1.25, TRIM, SEAM)
    site.box(748, 647, 6.25, 34, 3., .3, SILVER, CLEAR)
    site.box(748, 647, 3.7, 34, .4, .7, BLUE)
    _ticket_booths(site)

    washroom = [(702, 638), (706, 640), (700, 651), (695, 648)]
    site.walls(washroom, 0, 3.75, 1, STONE)
    site.panes(washroom, 3.75, 4.25, 1, BLUE, SILVER)
    service = [(699, 656), (715, 656), (715, 667), (704, 667),
               (704, 692), (699, 692)]
    site.walls(service, 0, 3.5, 1, 'lobby')
    site.panes(service, 3.5, 4., 1, BLUE, STONE)
    for v in (673, 681, 688):
        site.box(701.5, v, 4., 3.5, 2., .65, SEAM, CLEAR)

    # Yonge Street Slip. The two narrow footprints are both one storey.
    for v, depth, trim in ((541.5, 29, RUBY), (604.5, 21, BLUE)):
        ring = _rect(809.5, v, 8, depth)
        site.walls(ring, 0, 4, 1, 'lobby')
        site.panes(ring, 4, 5., 1, trim, _membrane(8, depth))
        site.box(809.5, v-3, 5., 4, 5, 1.25, SEAM, SILVER)
        for dv in (-6, 0, 6):
            site.box(805, v+dv, 3., 1.5, 5., .4, trim, TRIM)


def _pier_six(site):
    """Red 1907 waiting room at York Slip, with a glazed south gable."""
    x, y = 373.5, 532.25
    site.box(x, y, 0, 14.25, 17, .5, STONE, WOOD)
    site.box(x, y, .5, 12.5, 14.5, 4.25, RUBY)
    site.box(x, y, 4.75, 12.75, 14.75, .4, TRIM)
    for u in (-1, 1):
        for v in (-4.6, 0, 4.6):
            site.box(x+u*6.25, y+v, .5, .36, 3.9, 3.65, TRIM)
            site.box(x+u*6.45, y+v, .6, .25, 3.35, 2.8, BRONZE)
            site.box(x+u*6.45, y+v, 3.55, .25, 3.35, .56, CLEAR)
            for j in (-1, 0, 1):
                site.box(x+u*6.62, y+v+j*.82, .6, .18, .18, 2.8, RUBY)
                site.box(x+u*6.62, y+v+j*.82, 3.55, .18, .18, .55, TRIM)
        end = y+u*7.25
        site.box(x, end, .5, 3, .45, 3.5, TRIM)
        site.box(x, end+u*.25, .5, 2.66, .25, 3.35, GLASS)
        site.box(x, end+u*.5, .5, .2, .25, 3.35, TRIM)
        for dx in (-4, 4):
            site.box(x+dx, end, 1., 3.1, .4, 2.65, TRIM)
            site.box(x+dx, end+u*.25, 1.25, 2.8, .25, 2.12, GLASS)
        for j in range(26):
            half = 6.625*(1-j/26)
            a, b = (x+u*half, end), (x-u*half, end)
            site.wall(a, b, 5.+j*.125, 5.25+j*.125, CLEAR if u == 1 else RUBY)
        # Two pitched planes, including the projecting eaves on the long sides.
        p = (x, y-u*8, 8.5)
        q = (x+u*7.125, y-u*8, 5)
        r = (x, y+u*8, 8.5)
        y_px, x_px = np.indices((58, 30))
        joint = (x_px % 3 == 0) | ((y_px+x_px//3) % 7 == 0)
        shingles = tuple(np.where(joint[..., None], _rgb(g), _rgb(r)).astype(np.uint8)
                         for g, r in zip(CHARCOAL, (0x4b565c, 0x1f2b39)))
        site.quad(p, q, r, shingles)
        site.quad(p, r, q, TRIM)
        for edge in (-1, 1):
            at = y+edge*8
            a = (x, at, 8.5)
            b = (x+u*7.125, at, 5)
            c = (x, at, 8.2)
            site.quad(a, b, c, TRIM)
            site.quad(a, c, b, TRIM)
        site.box(x+u*7.125, y, 4.75, .25, 16., .32, TRIM)


def add(mesh, placement):
    site = _Shore(mesh, placement)
    with facade(mesh, 'home'):
        _harbour_square(site)
        site.flush()
    with facade(mesh, 'hotel'):
        _westin(site)
        site.flush()
    with facade(mesh, 'public'):
        _conference(site)
        _terminal(site)
        _pier_six(site)
        site.flush()

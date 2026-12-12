"""Adjoining residential mews, warehouse ranges and their service courts."""

from functools import lru_cache

from avenue_sprites import scene_model
from studio import SQUASH


# The bounds are the buildable edges. The spaces between bands are continuous
# service alleys. The front row of each inner mews has its doors on the avenue side.
# Northings in this table are in the same units as Site.y.
BANDS = (
    # Pairs of rows have their entrance elevations on the same continuous
    # mews. Where two back elevations meet, delivery yards share the inner gap.
    (-108, -32, -180, -90, ('shop','rowhouse','balcony-flats','tankhouse','garden','mansion-tower','market-hall','apartments')),
    (-225,-119, -154,  90, ('warehouse','tankhouse','market-hall','balcony-flats','garden','shop','warehouse')),
    (-318,-235, -186, -90, ('rowhouse','apartments','shop','corner-hotel','garden','balcony-flats','rowhouse')),
    (-435,-328, -164,  90, ('tankhouse','warehouse','warehouse','garden','rowhouse','mansion-tower','shop')),
    ( 415, 493, -157,  90, ('apartments','shop','rowhouse','balcony-flats','garden','market-hall','rowhouse','apartments')),
    ( 505, 612, -178, -90, ('warehouse','shop','mansion-tower','garden','tankhouse','apartments','warehouse')),
    ( 622, 705, -148,  90, ('market-hall','rowhouse','garden','corner-hotel','apartments','shop','rowhouse')),
    ( 716, 825, -173, -90, ('apartments','shop','tankhouse','warehouse','garden','rowhouse','shop')),
)


@lru_cache(maxsize=None)
def plan_size(kind, attachments, angle):
    """The whole stack bounds include eaves and joined rooftop equipment."""
    volume, _ = scene_model(kind, attachments)
    depth, width = volume.shape[1:3]
    return (depth, width) if angle % 180 else (width, depth)


def outer_sites():
    from assemble_avenue import Site

    result = []
    for band, (left, right, start, angle, frontage) in enumerate(BANDS):
        span = right - left
        center = (left + right) / 2
        north = start / SQUASH
        number = 0
        # Each facade begins after the end of the preceding parcel. Mixed
        # frontage widths give each block its own pattern of cross alleys.
        while north * SQUASH < 851:
            kind = frontage[number % len(frontage)]
            if kind == 'garden':
                depth = 76
                middle = north + depth / 2
                garden = (
                    ('blossom' if band%3==0 else 'tree', -.24, -.13, 1.15),
                    ('courtyard', .22, .14, 1.14),
                    ('lantern', .28, -.28, .78),
                )
                for plant, dx, dy, size in garden:
                    result.append(Site(plant, center + dx*span,
                                       (middle + dy*depth)*SQUASH, angle, size))
            else:
                attachments = ()
                if kind == 'shop' and (number + band) % 3 == 0:
                    attachments = (('skylight', 23, 16, 28, .72),)
                if kind == 'apartments' and (number + band) % 4 == 0:
                    attachments = (('condenser', 48, 23, 30, .56),)
                width, length = plan_size(kind, attachments, angle)
                scale = min((1.44,1.38,1.49,1.42)[(number+band) % 4], (span-2)/width)
                w, depth = width*scale, length*scale
                # Keep a consistent line of doors along each mews, allowing the
                # narrower roofs to step back a little on the service side.
                if angle == -90:
                    x = right - w/2 - 1
                elif angle == 90:
                    x = left + w/2 + 1
                else:
                    x = center
                result.append(Site(kind, x, (north + depth/2)*SQUASH, angle, scale, attachments))
            north += depth
            if kind in ('warehouse','shop') and (number+band) % 5 == 1:
                # This private delivery court crosses the band. Stack goods
                # beside its wall while preserving a clear way into the alley.
                north += 10
                result.append(Site('crates', left + 15, (north+6)*SQUASH, 0, .83))
                north += 19
            else:
                north += (9,13,10,16)[(number+2*band) % 4]
            number += 1
    return result

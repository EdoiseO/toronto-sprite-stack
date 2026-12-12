"""Parcel and street-furniture placements for the four-lane avenue junction."""
from dataclasses import replace

from assemble_avenue import Site, front_reach, frontage
from avenue_landscape import _ground_bounds
from avenue_outer_lots import outer_sites
from avenue_sprites import scene_model
from junction_signals import signal_sites
from studio import SQUASH


def avenue_site(kind,bank,station,scale,attachments=()):
    site=frontage(kind,bank,station,scale,attachments)
    return replace(site,x=site.x+(-40 if bank=="west" else 40))


def cross_site(kind,side,left,right,scale,attachments=()):
    """Keep both ends of every frontage inside its parcel and behind the walk."""
    volume,_=scene_model(kind,attachments)
    scale=min(scale,(right-left-4)/volume.shape[2])
    reach=SQUASH*front_reach(kind,attachments)*scale
    y=239-reach if side=="north" else 337+reach
    return Site(kind,(left+right)/2,y,0 if side=="north" else 180,scale,attachments)


BATH=avenue_site('bathhouse','west',201,1.48,(('bath-sign',68,35,6,.63),))
THEATER=avenue_site('theater','east',198,1.55,(('condenser',32,12,29,.51),))
CLOCK=avenue_site('clock-tower','west',370,1.57)
MARKET=avenue_site('market-hall','east',387,1.39)
HOTEL=avenue_site('corner-hotel','east',477,1.51)
MEWS=(-485,-270,-62,444,657,876)

# The cherry courts are separated by the intersection and serve two different
# buildings. Gate entries from the sidewalks run between the tree and the doors.
CHERRY_COURTS=((2,145,73,160),(312,431,374,444))

def _avenue_parcels():
    west=[
        avenue_site('shop','west',-150,1.5),
        avenue_site('mansion-tower','west',-62,1.43),
        avenue_site('apartments','west',22,1.45,(('balcony',37,40,6,.55),)),
        avenue_site('balcony-flats','west',104,1.37), BATH,CLOCK,
        avenue_site('market-hall','west',460,1.42),
        avenue_site('rowhouse','west',549,1.48),
        avenue_site('shop','west',639,1.52,(('cistern',48,21,19,.68),)),
        avenue_site('apartments','west',725,1.48),
        avenue_site('tankhouse','west',813,1.48),
    ]
    east=[
        avenue_site('tankhouse','east',-155,1.46),
        avenue_site('warehouse','east',-70,1.43),
        avenue_site('shop','east',20,1.50,
                    (('skylight',24,16,28,1.08),('condenser',49,25,19,.50))),
        avenue_site('glass-tower','east',103,1.39),THEATER,MARKET,HOTEL,
        avenue_site('mansion-tower','east',561,1.49),
        avenue_site('rowhouse','east',644,1.51),
        avenue_site('apartments','east',728,1.48,(('vent',53,25,29,.64),)),
        avenue_site('shop','east',812,1.47),
    ]
    return west+east


# Each pair of commercial/residential frontages shares a block between vertical
# service mews. The corner landmarks already fill the four central parcels.
CROSS_PARCELS=(
    (-475,-384,'tankhouse','warehouse'),(-375,-280,'shop','apartments'),
    (-260,-171,'rowhouse','mansion-tower'),(-161,-73,'shop','balcony-flats'),
    (455,546,'apartments','shop'),(555,647,'market-hall','rowhouse'),
    (667,762,'rowhouse','shop'),(772,865,'tankhouse','warehouse'),
)


# Short pairs of differently occupied premises break up the longer market and
# apartment fronts. Each tenant has its own threshold onto the cross-street walk.
_SPLIT_PARCELS = {
    (-260,"south"): (("mansion-tower",1.04),("bookshop",1.08)),
    (-161,"north"): (("bookshop",1.18),("grocer-flats",1.13)),
    (455,"south"): (("grocer-flats",1.10),("mansion-tower",1.04)),
    (555,"south"): (("bookshop",1.26),("grocer-flats",1.20)),
}


def _cross_parcels():
    blocks=[]
    for index,(left,right,north,south) in enumerate(CROSS_PARCELS):
        for side,kind,scale in (("north",north,(1.37,1.41,1.34)[index%3]),
                                ("south",south,(1.33,1.40,1.45)[index%3])):
            pair=_SPLIT_PARCELS.get((left,side))
            if pair is None:
                blocks.append(cross_site(kind,side,left,right,scale))
                continue
            for i,(tenant,size) in enumerate(pair):
                width=scene_model(tenant)[0].shape[2]*size
                center=left+1+width/2 if i==0 else right-1-width/2
                # The size cap refers to a standalone plot, not its neighbors.
                blocks.append(cross_site(tenant,side,center-width/2-2,
                                         center+width/2+2,size))
    return blocks


def _mews_infill():
    # A threshold set just behind the existing service paving lets these
    # shallow rear lots open onto the mews without redirecting the main doors.
    # Each row is (mews centerline, side occupied, northing, building, scale).
    plots=(
        (-270,-1,398,"grocer-flats",1.09),
        (-270, 1,150,"balcony-flats",1.05),
        (-270, 1,414,"warehouse",1.05),
        (-62,-1,409,"apartments",1.10),
        (-62, 1,431,"bookshop",1.22),
        (-62, 1,497,"grocer-flats",1.08),
        (444,-1,365,"grocer-flats",1.14),
        (444,-1,429,"bookshop",1.10),
        (444, 1,177,"bookshop",1.20),
        (657,-1,421,"rowhouse",1.06),
        (657, 1,165,"grocer-flats",1.12),
    )
    infill=[]
    for mews,side,y,kind,scale in plots:
        x=mews+side*(8+front_reach(kind,())*scale)
        infill.append(Site(kind,x,y,-90 if side==-1 else 90,scale))
    return infill


def _mews_parcels():
    """Reserve both cross-street front rows before bringing in the adjoining mews."""
    result=[]
    for site in outer_sites():
        _,north,_,south=_ground_bounds(site)
        if south>181 and north<397:continue
        result.append(replace(site,x=site.x+(-40 if site.x<192 else 40)))
    return result


def _street_furniture():
    items=[
        # A privately planted court at the bathhouse and another at the market.
        Site('blossom',60,150,270,1.12), Site('courtyard',20,152,0,.87),
        Site('lantern',39,154,0,.67),
        Site('blossom',324,440,90,1.10), Site('courtyard',358,438,180,.80),
        # Machines address the avenue from service bays on different frontages.
        Site('vending',43,224,-90,.91), Site('vending',333,362,90,.88),
        Site('bike',62,86,90,.80), Site('bike',322,168,90,.77),
        Site('bike',63,526,90,.80), Site('bike',322,494,90,.82),
        Site('bike',61,657,90,.78),
        Site('crates',-18,474,90,.77), Site('crates',399,402,90,.78),
        # The pay kiosks face pedestrians and the parked cars follow lane direction.
        Site('parked-teal',110,407,180,.90), Site('parked-coupe',274,193,0,.90),
        Site('pay-station',94,429,90,.96), Site('pay-station',290,174,-90,.96),
    ]
    # Restrict the planting line to private land with space for full mature crowns.
    for x,stations in ((62,(-114,-27,65,228,408,508,604,690,771)),
                       (322,(-108,-24,69,136,220,348,531,604,687,772))):
        for i,y in enumerate(stations):
            items.append(Site('tree',x,y,(0,90,180,270)[i%4],(.93,1.0,.97)[i%3]))
    # Lights occupy the strip nearest each curb. Opposite corners stay clear
    # for signal foundations, curb ramps, retail doors and cycle parking.
    for x,stations in ((94,(-82,29,131,228,351,475,583,697,813)),
                       (290,(-42,73,136,224,351,462,570,685,790))):
        for y in stations:
            items.append(Site('lantern',x,y,0 if x<192 else 180,.99))
    for y,stations in ((258,(-413,-301,-192,-97,29,366,480,591,702,811)),
                       (318,(-456,-329,-202,-86,29,367,485,600,713,832))):
        for x in stations:
            items.append(Site('lantern',x,y,90 if y<287 else 270,.97))
    return items


def district():
    """Static buildings, plantings, parking, lighting and the four signal fixtures."""
    return _mews_parcels()+_mews_infill()+_cross_parcels()+_avenue_parcels()+_street_furniture()+signal_sites()

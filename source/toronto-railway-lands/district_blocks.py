"""Surveyed context architecture for the Toronto Railway Lands district.

City Building Outline Polygon records supply the ground polygons, roof breaks
and DERIVED_HEIGHT. BUILDINGID joins component roofs sharing a podium. The
source sometimes attributes the peak of a whole complex to its outer envelope;
broad shells with occupied tower plates are treated as podiums. Wall bays,
occupied offices, signs and rooftop equipment are original pixel art.

The material registry centres are approximate, in metres east/south from the
CN Tower survey midpoint. Local axes in each returned volume are true east and
south. Roof outlines, street clearances and touching buildings are resolved
before voxelization, so an outer shell cannot overwrite its neighbour.

Sources:
https://gis.toronto.ca/arcgis/rest/services/cot_geospatial3/MapServer/2
https://www.kpmb.com/project/southcore-financial-centre/
https://www.kpmb.com/project/maple-leaf-square-bremner-blvd/
https://www.menkes.com/commercial/projects/25-york-street
https://www.tdcentre.com/
https://www.scotiabankarena.com/stadium/about-us/history
https://www.smithgill.com/work/160_front_street/
https://bharchitects.com/en/project/16-york/
https://bharchitects.com/en/project/first-canadian-place-recladding/
https://www.commercecourt.ca/building/history/
https://scotiaplaza.com/about/
https://www.openstreetmap.org/way/616121212
https://www.openstreetmap.org/way/686163960
https://www.openstreetmap.org/copyright
"""
from collections import defaultdict
from functools import lru_cache
from itertools import chain
from pathlib import Path
import json
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

DATA = Path(__file__).resolve().parent / 'survey'
ORIGIN = -79.38712005, 43.64256515
DX = 111319.49 * math.cos(math.radians(43.643))
DY = 111102.
VOXEL = 2.
LEFT, TOP, RIGHT, BOTTOM = -640, -726, 908, 650
WIDTH, DEPTH = round((RIGHT-LEFT)/VOXEL), round((BOTTOM-TOP)/VOXEL)
HEROES = ('tower','stadium','station','hotel','aquarium','roundhouse','turntable',
          'mtcc_north','mtcc_south','cbc','concert')


def _read(name):
    return json.loads((DATA/f'{name}.json').read_text())


def _pixels(ring):
    return [(((p[0]-ORIGIN[0])*DX-LEFT)/VOXEL, ((ORIGIN[1]-p[1])*DY-TOP)/VOXEL) for p in ring]


def _area(ring):
    return abs(sum(x0*y1-y0*x1 for (x0,y0),(x1,y1) in zip(ring,ring[1:])))*.5


def _mask(size, rings, offset):
    ox,oy=offset
    mask=Image.new('L',size)
    draw=ImageDraw.Draw(mask)
    for i,ring in enumerate(rings):
        draw.polygon([(round(x-ox),round(y-oy)) for x,y in ring],fill=255 if i==0 else 0)
    return np.asarray(mask)>0


def _reserved():
    places=_read('landmarks')
    ink=Image.new('L',(WIDTH,DEPTH))
    pen=ImageDraw.Draw(ink)
    for key in HEROES:
        pen.polygon(_pixels(places[key]['lonlat']),fill=255)
    ink=ink.filter(ImageFilter.MaxFilter(5))
    reserved=np.asarray(ink)>0
    rails=Image.new('L',ink.size)
    lines=ImageDraw.Draw(rails)
    for route in _read('rail_detail'):
        if route['kind']=='track':
            lines.line(_pixels(route['lonlat']),fill=255,width=3)
    # Preserve the walking and trolley entrances to the park; their small
    # structures and decoupled rolling stock are in the dedicated props layer.
    park=Image.new('L',ink.size)
    ImageDraw.Draw(park).polygon(_pixels(places['park']['lonlat']),fill=255)
    exclude=reserved | (np.asarray(rails)>0) | (np.asarray(park)>0)
    for road in _read('streets')['features']:
        label=road['properties']['FEATURE_CODE_DESC']
        if label not in ('Local','Collector','Minor Arterial','Major Arterial'): continue
        points=_pixels(road['geometry']['coordinates'])
        lines.line(points, fill=255,width=2)
    return exclude | (np.asarray(rails)>0),reserved


def _storeys(building, area, z, children):
    """Identify an aggregate roof carrying high-rise children above a lower base."""
    if z<24 or area<195: return z
    # The arena's 48 m covered event roof is a continuous large span. Its
    # narrow integrated 15-floor office block is a separate roof plate.
    if building==461255 and 2400<area<3350 and 45<=z<=50: return z
    upper=[a for a,h in children if .04*area<a<.75*area and h>=.72*z]
    if not upper: return z
    share=sum(upper)/area
    if share<.23 or (len(upper)<2 and area<900): return z
    # A two-metre raster cell has four square metres of footprint.
    # Smaller nested tower plates retain their measured height.
    if area < 450 and z < 100: return z
    if area > 900 or (area>490 and z>=95 and share>.62):
        low=[h for a,h in children if 4<=a and 8<=h<min(43,z*.38)]
        podium=np.percentile(low,40) if low else (19 if z>70 else 11)
        return min(z,max(8.,podium))
    return z


def _current_towers(owner,zmap,exclude):
    """Two newer towers fall in gaps in the city extract. Use mapped OSM parts.

    Rings are rounded local metres from OSM ways 616121212 and 686163960
    and their constituent building:part ways. The two 16 York masses step
    at about 102 m; the TD crown curves into the sky instead of ending flat.
    """
    york=(
        (12,[(448,28),(456,26),(442,-22),(362,5),(378,51)]),
        (102,[(372,5),(382,39),(446,20),(436,-14)]),
        (155,[(373,3),(383,37),(449,17),(438,-17)]),
    )
    terrace=(
        (23,[(158,-346),(190,-356),(201,-318),(231,-326),(245,-279),
             (222,-273),(207,-271),(179,-262),(167,-301),(173,-302)]),
        (240,[(167,-301),(173,-302),(203,-311),(226,-318),(237,-279),
              (222,-275),(207,-271),(179,-262)]),
    )
    for ident, parts in ((616121212,york),(686163960,terrace)):
        for h,points in parts:
            ring=[((x-LEFT)/VOXEL,(y-TOP)/VOXEL) for x,y in points]
            mask=_mask((WIDTH,DEPTH),[ring],(0,0)) & ~exclude
            yy,xx=np.nonzero(mask)
            roof=np.full(len(xx),float(h))
            if ident==686163960 and h==240:
                x=(xx+.5)*VOXEL+LEFT-202; y=(yy+.5)*VOXEL+TOP+289
                # Architectural east/west crown taper and rounded north/south edges.
                u=.957*x-.290*y; v=.290*x+.957*y
                end=np.clip((np.abs(u)-15)/21,0,1)
                edge=np.clip((np.abs(v)-15)/8,0,1)
                roof-=74*end**1.7+28*edge**1.8
            owner[yy,xx]=ident;zmap[yy,xx]=np.rint(roof/VOXEL).astype(np.uint8)


@lru_cache(maxsize=1)
def _district():
    groups=defaultdict(list)
    for feat in chain(_read('buildings')['features'], _read('district_fringe')['features']):
        props=feat['properties']; height=props.get('DERIVED_HEIGHT')
        if height is None or height<3.8 or props['SUBTYPE_DESC']!='Building Outline':continue
        assigned=props['BUILDINGID']
        if assigned is None:continue
        geometry=feat['geometry']; polys=geometry['coordinates']
        if geometry['type']=='Polygon':polys=[polys]
        for poly in polys:
            rings=[_pixels(ring) for ring in poly]
            area=_area(rings[0])
            if area>=3:
                groups[assigned].append((area,float(height),rings))
    exclude,heroes=_reserved()
    owner=np.zeros((DEPTH,WIDTH),np.int32)
    zmap=np.zeros(owner.shape,np.uint8)
    # Smaller parcels resolve the uncommon case of several building IDs on a block.
    ranked=sorted(groups.items(),key=lambda item:-max(part[0] for part in item[1]))
    for ident,parts in ranked:
        if sum(a for a,_,_ in parts)<38:continue
        points=np.concatenate([r[0] for a,h,r in parts])
        l,t=np.maximum(np.floor(points.min(0)).astype(int)-1,(0,0))
        r,b=np.minimum(np.ceil(points.max(0)).astype(int)+2,(WIDTH,DEPTH))
        if r<=l or b<=t:continue
        heights=np.zeros((b-t,r-l),np.uint8)
        masks=[(area,height,_mask((r-l,b-t),rings,(l,t)))
               for area,height,rings in sorted(parts,key=lambda p:-p[0])]
        for i,(area,height,mask) in enumerate(masks):
            children=[(a,h) for a,h,cm in masks[i+1:]
                      if a<area and (mask & cm).sum()>.70*cm.sum()]
            z=_storeys(ident,area,height,children)
            heights[mask]=max(2,min(150,round(z/VOXEL)))
        filled=heights>0; occupied=filled.sum()
        if occupied<28 or (filled & heroes[t:b,l:r]).sum()>.65*occupied:continue
        heights[exclude[t:b,l:r]]=0
        # Clip at the actual survey boundary. Visible edge plots stay intact.
        occupied=heights>0
        if occupied.sum()<25:continue
        owner[t:b,l:r][occupied]=ident; zmap[t:b,l:r][occupied]=heights[occupied]
    _current_towers(owner,zmap,exclude)
    return owner,zmap,heroes


def building_at(east,south):
    """Lookup for site furnishing. Include the ten separately modeled landmarks."""
    x=math.floor((east-LEFT)/VOXEL); y=math.floor((south-TOP)/VOXEL)
    if not (0<=x<WIDTH and 0<=y<DEPTH):return False
    owner,_,heroes=_district()
    return bool(owner[y,x] or heroes[y,x])


# Anchors identify the material treatment on a single complex. The neighbouring
# towers can share one podium, city ID, or mask without sharing one facade.
SITES=(
 ('Simcoe Place',101,-269,'office'),('RBC Centre',79,-335,'glacier'),
 ('Ritz-Carlton',2,-308,'silver'),('Citigroup Place',326,-259,'sandstone'),
 ('Bremner Tower',321,-54,'lagoon'),('PwC Tower',394,-65,'glacier'),
 ('Delta Toronto',261,-57,'silver'),('TELUS Harbour',500,-98,'lagoon'),
 ('Scotiabank Arena',646,-96,'arena'),('Ice East',443,61,'ice'),
 ('Ice West',408,102,'ice'),('Maple Leaf Square North',525,-27,'condo'),
 ('Maple Leaf Square South',511,36,'condo'),('16 York',408,14,'lagoon'),
 ('Royal Bank Plaza south',592,-421,'gold'),('Royal Bank Plaza north',545,-463,'gold'),
 ('TD South Tower',473,-451,'mies'),('TD West Tower',357,-507,'mies'),
 ('Toronto Dominion Bank Tower',487,-551,'mies'),('TD North Tower',412,-592,'mies'),
 ('Metro Hall',-132,-386,'silver'),('TD Terrace',201,-309,'glacier'),
 ('300 Front',-178,-189,'condo'),('Harbour View Estates 1',-383,239,'condo'),
 ('Harbourview Estates 2',-402,320,'ice'),('Harbourview Estates',-264,310,'condo'),
 ('Harbourview Estates 3a',-305,244,'condo'),('Optima',-347,130,'ice'),
 ('Matrix East',-348,-52,'condo'),('Matrix West',-396,-34,'condo'),
 ('Apex East',-445,-16,'ice'),('Apex West',-494,-6,'ice'),
 ('SoHo Hotel',-441,-265,'masonry'),('The Icon I',-336,-276,'masonry'),
 ('The Icon II',-261,-298,'masonry'),('OneEleven',-241,-73,'masonry'),
 ('Bell Lightbox',-273,-461,'silver'),('Festival Tower',-250,-473,'condo'),
 ('Royal Alexandra Theatre',-41,-539,'brick'),('Princess of Wales Theatre',-171,-499,'brick'),
 ('Theatre Park',-17,-552,'ice'),('Harbourfront Centre',332,410,'brick'),
 ('Queens Quay Terminal',524,412,'sandstone'),('Amsterdam BrewHouse',191,518,'brick'),
 ('John Street Pumping Station',-64,282,'brick'),('Air Canada Centre east facade',709,-112,'arena'),
 ('1 University Avenue',316,-360,'sandstone'),('Dominion Public Building',749,-391,'sandstone'),
 ('First Canadian Place',437,-689,'porcelain'),('Commerce Court West',612,-624,'silver'),
 ('Commerce Court North',652,-669,'sandstone'),('Brookfield Place',707,-531,'silver'),
 ('Scotia Plaza',610,-770,'porphyry'),('Bay Adelaide West',534,-862,'glacier'),
 ('Bay Adelaide East',613,-884,'silver'),('Sheraton Centre',294,-945,'masonry'),
 ('Waterpark Place',743,104,'office'),('RBC WaterPark Place',681,161,'glacier'),
 ('Sun Life Financial Tower',550,122,'office'),('Ten York',453,162,'ice'),
 ('One York residential pair',600,75,'condo'),('Harbour Plaza',652,73,'condo'),
)

# Wall, dark glass, reflected sky, frame, cornice, roof and shadowed roof.
MATERIALS={
 'office':('6b8089','25434e','527582','a4adb0','b1b5af','819098','5a6871'),
 'glacier':('587480','274750','7295a0','a0b1b4','b9c7c5','82969d','566e78'),
 'lagoon':('518174','204b4e','68978c','84a69f','aac1ae','749491','4c6c70'),
 'silver':('839398','3d535c','78929b','a7b6b7','c5c5b8','98a5a3','6b7c83'),
 'gold':('987f53','584d39','b49b66','caaf76','e2c28d','9a927a','70695c'),
 'mies':('3b4951','203440','4a6269','69777a','83908d','596770','364551'),
 'ice':('748c95','375665','789aa2','bac7c5','c9cfca','a2b3b1','637b84'),
 'condo':('6e7d84','364850','66818b','9faaa7','b0b7a8','879393','55646e'),
 'masonry':('877567','3d4c50','607476','bea487','c7b096','847d78','665c59'),
 'sandstone':('a19075','424c4c','778485','cab798','d6c5a6','9e9d91','746f63'),
 'brick':('916c5c','36464a','697370','baa184','c5ac91','776e6a','594e4b'),
 'porcelain':('a9b4b6','44555d','738791','b9c0bc','d3d6c8','a8b1ac','626f78'),
 'porphyry':('8a5755','4b3c49','78565e','b87a70','b78f82','877b81','655c68'),
 'arena':('9e8e78','35505b','6d858b','c4b5a1','d2bf9d','9d9f99','697982'),
}
LIT=tuple(tuple(bytes.fromhex(c)) for c in ('e4b579','f1cea0','bf9870','a5d1ca'))
STYLE_NAMES=list(MATERIALS)


def _ink(c):return tuple(bytes.fromhex(c))


@lru_cache(maxsize=1)
def _site_lookup():
    owner,_,_=_district();mapping=defaultdict(list)
    for name,e,n,kind in SITES:
        col=round((e-LEFT)/VOXEL); row=round((n-TOP)/VOXEL)
        if not(0<=row<DEPTH and 0<=col<WIDTH):continue
        ident=owner[row,col]
        if not ident:
            l=max(0,col-7);t=max(0,row-7)
            yy,xx=np.nonzero(owner[t:row+8,l:col+8])
            if not len(xx):continue
            i=np.argmin((xx+l-col)**2+(yy+t-row)**2); ident=owner[yy[i]+t,xx[i]+l]
        mapping[int(ident)].append((name,e,n,kind))
    return mapping


def _style_field(ids, height, east, south, properties):
    if not properties:
        n=int(height.max()); family=('glacier','office','silver','condo') if n>35 else ('masonry','sandstone','brick')
        name=family[ids%len(family)]
        return np.full(height.shape,STYLE_NAMES.index(name),np.uint8)
    distance=np.full(height.shape,np.inf)
    style=np.zeros(height.shape,np.uint8)
    for _,x,y,name in properties:
        dd=(east-x)**2+(south-y)**2
        take=dd<distance
        style[take]=STYLE_NAMES.index(name)
        distance[take]=dd[take]
    return style


def _render(ident,height,l,t,properties,*,style=None):
    """Occupied surface, spandrel band, mullion and room lighting in metre scale."""
    depth,width=height.shape; tall=int(height.max())
    yy,xx=np.indices(height.shape)
    east=LEFT+(l+xx+.5)*VOXEL; south=TOP+(t+yy+.5)*VOXEL
    if style is None:
        style=_style_field(ident,height,east,south,properties)
    ramps=np.asarray([[_ink(c) for c in MATERIALS[s]] for s in STYLE_NAMES],np.uint8)
    # Most streets here turn sixteen degrees toward the lake from true east.
    a=math.radians(-16.0)
    u=np.rint((east*math.cos(a)+south*math.sin(a))/VOXEL).astype(int)
    v=np.rint((-east*math.sin(a)+south*math.cos(a))/VOXEL).astype(int)
    height=height.astype(int)
    neighbors=np.pad(height,1)
    left,right=neighbors[1:-1,:-2],neighbors[1:-1,2:]
    front,back=neighbors[:-2,1:-1],neighbors[2:,1:-1]
    low_x=np.minimum(left,right); low_y=np.minimum(front,back)
    along=np.where(low_x<low_y,v,u)
    bay=np.floor_divide(along+ident%11,2)
    cross=np.where(low_x<low_y,u,v)
    family=np.array(STYLE_NAMES)[style]
    historic=np.isin(family,['masonry','brick','sandstone'])
    terrace=np.isin(family,['condo','ice'])
    arena=family=='arena'
    warm=np.any(historic)|bool(ident%5==0)
    vol=np.zeros((tall,depth,width,4),np.uint8)
    # Roof materials vary between sections of a real compound. Ridges and
    # packed vents are drawn on roofs only after their footprint is known.
    roofborder=(low_x<height-1)|(low_y<height-1)
    roofid=(u//9+v//11+ident)%7
    for z in range(tall):
        mass=height>z
        if not mass.any():continue
        facade=(low_x<=z)|(low_y<=z)
        roof=height==z+1
        story=z//2
        frame=((along+ident)%7==0)
        phase=(bay*73+story*29+ident*17+((bay//3)*story)%31)%113
        reflected=((cross//3+along//9+story//5+ident)%8<3)
        indices=np.where(reflected,2,1)
        indices[frame]=3
        if z%2==0:
            indices[:]=0
            indices[terrace]=3
            indices[historic & ((along+ident)%5<2)]=3
        else:
            indices[historic & ((along+ident)%5>1)]=0
            indices[historic & (((along+ident)%5==0)|(z<3))]=1
        if z in (0,1):
            indices[:]=1
            indices[(along%4==0)]=3
        elif z%9==0:
            indices[historic]=4
        room=(phase<(17 if warm else 14))&(z%2==1)&~frame
        room|= ((bay+ident)%11<4)&(z==1)
        room&=~(historic & ((along+ident)%5>1)) | (z==1)
        rgb=ramps[style,indices]
        for k,color in enumerate(LIT):
            illumination=room & ((bay//3+story+ident)%4==k)
            rgb[illumination]=color
        valid_roof=roof & mass
        rgb[valid_roof]=ramps[style[valid_roof],5]
        trim=valid_roof & roofborder
        rgb[trim]=ramps[style[trim],4]
        broad_roof=valid_roof & ~roofborder
        membrane=broad_roof & ((v+ident)%12==0)
        rgb[membrane]=ramps[style[membrane],6]
        plant=broad_roof & ((u+ident)%17<3)&((v+ident//9)%23<5)&(roofid<3)
        rgb[plant]=ramps[style[plant],6]
        coils=plant & ((v+ident)%2==0)
        rgb[coils]=ramps[style[coils],3]
        # Arena roof has a broad seam pattern and a low cap running along
        # the central shed, unlike its surrounding tall office neighbours.
        ribs=broad_roof & arena & ((u+ident)%6==0)
        rgb[ribs]=ramps[style[ribs],3]
        draw=mass & (facade | roof)
        # A dense interior ensures rays always intersect a solid at oblique
        # angles. Paint the visible facade first, then the neutral interior.
        layer=vol[z];layer[mass,:3]=ramps[style[mass],0];layer[mass,3]=255
        layer[draw,:3]=rgb[draw]
    return vol


@lru_cache(maxsize=1)
def _core_blocks():
    """Return (name, east, south, yaw, metres per voxel, z/y/x/RGBA) tuples."""
    owner,zmap,_=_district();names=_site_lookup();result=[]
    for ident in np.unique(owner):
        if not ident:continue
        yy,xx=np.nonzero(owner==ident)
        if not len(yy):continue
        l,r=int(xx.min()),int(xx.max())+1;t,b=int(yy.min()),int(yy.max())+1
        shape=np.where(owner[t:b,l:r]==ident,zmap[t:b,l:r],0)
        if np.count_nonzero(shape)<24:continue
        label=' / '.join(name for name,_,_,_ in names.get(int(ident),())) or f'Survey block {ident}'
        volume=_render(int(ident),shape,l,t,names.get(int(ident),()))
        result.append((label,LEFT+(l+r)*VOXEL/2, TOP+(t+b)*VOXEL/2,0.,VOXEL,volume))
    return tuple(result)

# Distant occupied rooms share the same emissive palette as the detailed core.
# The market camera shows both sides of the survey boundary in the foreground.
# Keep the same roof and floor sampling on the entire visible skyline.
FAR_UNIT = int(VOXEL)
FAR_LEFT, FAR_TOP, FAR_RIGHT, FAR_BOTTOM = -2100, -2172, 2500, 1452
FAR_SHAPE = ((FAR_BOTTOM-FAR_TOP)//FAR_UNIT, (FAR_RIGHT-FAR_LEFT)//FAR_UNIT)


@lru_cache(maxsize=1)
def _extension_grid():
    """Register the wider City survey without double-filling the detailed core."""
    core, _, _ = _district()
    known = set(np.unique(core)) - {0}
    near_exclude, heroes = _reserved()
    groups = defaultdict(list)
    for _, ident, height, polygons in _read('district_extension')['roofs']:
        for poly in polygons:
            rings = [[((x - FAR_LEFT)/FAR_UNIT - .5, (y - FAR_TOP)/FAR_UNIT - .5)
                       for x,y in ring] for ring in poly]
            if len(rings[0]) < 3:
                continue
            area = _area(rings[0])
            if area >= .5:
                groups[ident].append((area, height, rings))
    owners = np.zeros(FAR_SHAPE, np.int32)
    roofs = np.zeros(FAR_SHAPE, np.uint8)
    square_metres_per_old_cell = 4
    area_factor = FAR_UNIT**2 / square_metres_per_old_cell
    for ident, parts in sorted(groups.items(), key=lambda kv:-max(p[0] for p in kv[1])):
        points = np.concatenate([p[2][0] for p in parts])
        lo = np.maximum(np.floor(points.min(0)).astype(int)-1, (0,0))
        hi = np.minimum(np.ceil(points.max(0)).astype(int)+2, FAR_SHAPE[::-1])
        left,top = lo; right,bottom = hi
        if right <= left or bottom <= top:
            continue
        fully_in_core = (FAR_LEFT+left*FAR_UNIT >= LEFT and FAR_LEFT+right*FAR_UNIT <= RIGHT and
                         FAR_TOP+top*FAR_UNIT >= TOP and FAR_TOP+bottom*FAR_UNIT <= BOTTOM)
        if ident in known and fully_in_core:
            continue
        shape = (bottom-top,right-left)
        masks = [(a*area_factor, h, _mask(shape[::-1], rings, lo))
                 for a,h,rings in sorted(parts,key=lambda item:-item[0])]
        heights = np.zeros(shape,np.uint8)
        for i,(area,height,mask) in enumerate(masks):
            children=[(a,h) for a,h,child in masks[i+1:] if a<area and (mask & child).sum()>.70*child.sum()]
            height = _storeys(ident, area, height, children)
            heights[mask] = max(1,min(160,round(height/FAR_UNIT)))
        y,x = np.indices(shape)
        cx = np.floor((FAR_LEFT+(left+x+.5)*FAR_UNIT-LEFT)/VOXEL).astype(int)
        cy = np.floor((FAR_TOP+(top+y+.5)*FAR_UNIT-TOP)/VOXEL).astype(int)
        within = (cx>=0)&(cy>=0)&(cx<WIDTH)&(cy<DEPTH)
        if within.any():
            cx = cx.clip(0,WIDTH-1); cy = cy.clip(0,DEPTH-1)
            if (within & heroes[cy,cx] & (heights>0)).sum()>.55*np.count_nonzero(heights):
                continue
            # Known core footprints have finer sampling. Continue across the
            # survey join for the portion of a long podium beyond that border.
            reserved = (core[cy,cx]!=0)|near_exclude[cy,cx]
            heights[within & (reserved | (ident in known))] = 0
        filled = heights>0
        if filled.sum()<4:
            continue
        owners[top:bottom,left:right][filled] = ident
        roofs[top:bottom,left:right][filled] = heights[filled]
    return owners, roofs


def _extension_blocks():
    owners, roofs = _extension_grid()
    y,x = np.nonzero(owners)
    order = np.argsort(owners[y,x],kind='stable')
    y,x=y[order],x[order]
    values=owners[y,x]
    cuts=np.r_[0,np.flatnonzero(np.diff(values))+1,len(x)]
    batches=defaultdict(list)
    labels={}; style_map=np.zeros(FAR_SHAPE,np.uint8)
    named=defaultdict(list)
    for name,east,south,material in SITES:
        cx=math.floor((east-FAR_LEFT)/FAR_UNIT); cy=math.floor((south-FAR_TOP)/FAR_UNIT)
        if 0<=cx<FAR_SHAPE[1] and 0<=cy<FAR_SHAPE[0] and (site:=int(owners[cy,cx])):
            named[site].append((name,east,south,material))
    for start,end in zip(cuts[:-1],cuts[1:]):
        xs,ys=x[start:end],y[start:end]; ident=int(values[start]); tallest=int(roofs[ys,xs].max())
        if named[ident]:
            props=named[ident];labels[ident]=' / '.join(p[0] for p in props)
            east=FAR_LEFT+(xs+.5)*FAR_UNIT; south=FAR_TOP+(ys+.5)*FAR_UNIT
            distance=np.full(xs.size,np.inf)
            for _,e,n,material in props:
                delta=(east-e)**2+(south-n)**2; take=delta<distance
                style_map[ys[take],xs[take]]=STYLE_NAMES.index(material); distance[take]=delta[take]
        else:
            types=('office','glacier','condo','silver','lagoon') if tallest*FAR_UNIT>=52 else ('brick','masonry','sandstone','office')
            style_map[ys,xs]=STYLE_NAMES.index(types[ident%len(types)])
        # Consolidate nearby low buildings into render batches. Allocate every
        # building to a batch by its centre so a roof never ends at a tile seam.
        if tallest*FAR_UNIT>48 or ident in labels:
            batch_key=('tower',ident,0)
        else:
            batch_key=('street',int(xs.mean()*FAR_UNIT)//144,int(ys.mean()*FAR_UNIT)//144)
        batches[batch_key].append((ident,xs,ys))
    result=[]
    for family, members in batches.items():
        xs=np.concatenate([p[1] for p in members]);ys=np.concatenate([p[2] for p in members]);ids=owners[ys,xs]
        left,right=int(xs.min()),int(xs.max()+1);top,bottom=int(ys.min()),int(ys.max()+1)
        height=np.zeros((bottom-top,right-left),np.uint8); height[ys-top,xs-left]=roofs[ys,xs]
        sites=np.zeros_like(height,dtype=np.int32);sites[ys-top,xs-left]=ids
        styles=style_map[top:bottom,left:right]
        # Sample the original footprint, with the same alternating glass and
        # spandrel courses used south of the boundary. Keep each site's material.
        col=left+round((FAR_LEFT-LEFT)/VOXEL)
        row=top+round((FAR_TOP-TOP)/VOXEL)
        volume=_render(int(members[0][0]),height,col,row,(),style=styles)
        label=labels.get(members[0][0],f'City tower {members[0][0]}') if family[0]=='tower' else f'City block {family[1]} / {family[2]}'
        result.append((label,FAR_LEFT+(left+right)*FAR_UNIT/2,FAR_TOP+(top+bottom)*FAR_UNIT/2,0.,FAR_UNIT,volume))
    return result


@lru_cache(maxsize=2)
def blocks(extended=False):
    """Return core solids or the full district including the surrounding streets."""
    core=_core_blocks()
    return core+tuple(_extension_blocks()) if extended else core


@lru_cache(maxsize=1)
def royal_bank_complex():
    """Render both gold towers and their interleaved registered façade strips together."""
    owner, zmap, _ = _district()
    named, sites = next((i, s) for i, s in _site_lookup().items()
                        if any(n.startswith('Royal Bank Plaza') for n, *_ in s))
    # The surveyed spandrel/grid pieces sit throughout the tower envelopes
    # under a second BuildingID. Their voxels fill openings in the named solid.
    footprint = (owner == named) | (owner == 457192)
    yy, xx = np.nonzero(footprint)
    left, right = int(xx.min()), int(xx.max()) + 1
    top, bottom = int(yy.min()), int(yy.max()) + 1
    sl = np.s_[top:bottom, left:right]
    height = np.where(footprint[sl], zmap[sl], 0)
    panel = owner[sl] == 457192
    plate_y, plate_x = np.nonzero(owner[sl] == named)
    # The separate casing was assigned the complex maximum on both towers.
    # The property manual records 112 m north and 180 m south; reconstruct each
    # casing's cap from its contiguous surveyed roof, preserving minor coping.
    # https://royalbankplaza.com/wp-content/uploads/2025/09/RBP_TenantManual_R6.pdf.pdf
    for py, px in zip(*np.nonzero(panel)):
        distance = (plate_y-py)**2 + (plate_x-px)**2
        near = np.argpartition(distance, 6)[:7]
        cap = int(np.median(height[plate_y[near], plate_x[near]]))
        if height[py, px] > cap+2:
            height[py, px] = cap
    raw = _render(named, height, left, top, sites)
    key = ' / '.join(name for name, *_ in sites)
    return key, LEFT+(left+right)*VOXEL/2, TOP+(top+bottom)*VOXEL/2, 0., VOXEL, raw


def reviewed_blocks(context):
    """Resolve attached named architecture before light, shadows and sprite export."""
    bank = royal_bank_complex()
    return tuple(bank if o[0] == bank[0] else o for o in context
                 if o[0] != 'Survey block 457192')

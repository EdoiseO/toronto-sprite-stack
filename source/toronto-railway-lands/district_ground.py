"""Toronto Railway Lands ground, footbridges and street furniture.

The atlas is east/south in metres from the CN Tower survey origin. Surface
centreline/outline sources are City of Toronto (OGL Toronto). Additional paths,
planting, crossings, tramways, shoreline and bridge polygons are a compact
OpenStreetMap extract (© OpenStreetMap contributors, ODbL). Rebuild that
extract with `python district_ground.py --refresh`. Deck heights, landscaping
colours, furniture shapes and night illumination are illustrative.
"""
from collections import defaultdict
from functools import lru_cache
import json
import math
from pathlib import Path
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
SURVEY = ROOT / 'survey'
ORIGIN = (-79.38712005, 43.64256515)
LON_METRES = 111319.49 * math.cos(math.radians(43.643))
LAT_METRES = 111102.
LEFT, TOP, RIGHT, BOTTOM = -1150, -1050, 1350, 1050
WIDTH, HEIGHT = RIGHT - LEFT, BOTTOM - TOP
BBOXES = ((-79.4022,43.6327,-79.3858,43.6429),(-79.3858,43.6327,-79.3696,43.6429),
          (-79.4022,43.6429,-79.3858,43.6524),(-79.3858,43.6429,-79.3696,43.6524))
DISTRICT = (-590,-570,805,522)


def local(lonlat):
    return ((lonlat[0]-ORIGIN[0])*LON_METRES,(ORIGIN[1]-lonlat[1])*LAT_METRES)


def _extract(files):
    """Select surface features from OSM API /map XML. Snap to 1 m ground pixels."""
    import xml.etree.ElementTree as ET
    groups=defaultdict(dict)
    roads={'motorway':13,'motorway_link':6,'trunk':13,'trunk_link':6,'primary':15,'secondary':13,
           'tertiary':11,'unclassified':8,'residential':8,'living_street':5,'service':4}
    for path in files:
        root=ET.parse(path).getroot()
        nodes={n.get('id'):tuple(round(k) for k in local((float(n.get('lon')),float(n.get('lat')))))
               for n in root.findall('node')}
        for n in root.findall('node'):
            t={el.get('k'):el.get('v') for el in n.findall('tag')}
            kind=next((tag for tag,key,val in [('tree','natural','tree'),('lamp','highway','street_lamp'),
                      ('bench','amenity','bench')] if t.get(key)==val),None)
            if kind:
                groups[kind][n.get('id')]=nodes[n.get('id')]
        for w in root.findall('way'):
            wid=w.get('id')
            t={el.get('k'):el.get('v') for el in w.findall('tag')}
            hw=t.get('highway'); rw=t.get('railway')
            if t.get('indoor') in ('yes','room') or t.get('tunnel') in ('yes','building_passage') or t.get('layer','0').startswith('-'):
                continue
            coords=[nodes[p.get('ref')] for p in w.findall('nd')]
            coords=[p for i,p in enumerate(coords) if not i or p!=coords[i-1]]
            if len(coords)<2: continue
            g=groups
            def put(kind, value=coords):
                g[kind][wid]=value
            if wid=='22952597': put('lakeshore')
            if t.get('man_made')=='water_tower' and 'Whistle' in t.get('name',''): put('water-tower')
            if wid=='1385897212': put('rod-robbie')
            if hw in roads and t.get('area')!='yes':
                width=roads[hw]
                try: width=min(23,max(4,float(t.get('lanes'))*3.4+1.6))
                except (ValueError,TypeError): pass
                put('streets',[hw,t.get('name',''),round(width),t.get('oneway')=='yes',coords])
            if rw=='rail': put('rails')
            if rw=='miniature': put('miniature')
            if rw=='tram': put('tram')
            if rw=='platform' and t.get('subway')!='yes': put('platforms')
            if len(coords)>2 and coords[0]==coords[-1]:
                if t.get('natural')=='water' or t.get('amenity')=='fountain': put('pond')
                if t.get('leisure') in ('park','garden','pitch','playground') or t.get('landuse') in ('grass','flowerbed') or t.get('natural') in ('wood','grassland'):
                    if t.get('layer','0')=='0': put('greens')
                if hw=='pedestrian' or t.get('area:highway')=='footway': put('plazas')
                if t.get('landuse')=='railway': put('yards')
                if t.get('man_made')=='pier': put('piers')
            if hw in ('footway','pedestrian','path','cycleway','steps') and t.get('area')!='yes' and coords[0]!=coords[-1] and t.get('layer','0')=='0':
                if t.get('footway')=='crossing': put('crossings')
                elif t.get('footway') not in ('sidewalk','traffic_island'): put('paths',[3 if hw in ('pedestrian','cycleway') else 2,coords])
    return {'source':'© OpenStreetMap contributors · ODbL · https://www.openstreetmap.org/copyright',
            'origin':ORIGIN,'units':'east/south metres','bbox':BBOXES,
            **{k:list(dict(sorted(v.items(),key=lambda pair:int(pair[0]))).values()) for k,v in groups.items()}}


def refresh_surface(files=None):
    from tempfile import TemporaryDirectory
    from urllib.request import Request, urlopen
    if files:
        extracted=_extract(files)
    else:
        with TemporaryDirectory() as temp:
            paths=[]
            for i,b in enumerate(BBOXES):
                url='https://api.openstreetmap.org/api/0.6/map?bbox='+','.join(map(str,b))
                p=Path(temp)/f'{i}.xml'
                with urlopen(Request(url,headers={'User-Agent':'Railway-Lands-art/1.0'}),timeout=60) as response:
                    p.write_bytes(response.read())
                paths.append(p)
            extracted=_extract(paths)
    (SURVEY/'ground_detail.json').write_text(json.dumps(extracted,separators=(',',':')))


@lru_cache(None)
def read(name):
    return json.loads((SURVEY/(name+'.json')).read_text())


def at(p):
    return round(p[0]-LEFT),round(p[1]-TOP)


def pixelpath(path):
    return [at(p) for p in path]


def inside(pt, extent=DISTRICT):
    return extent[0]<pt[0]<extent[2] and extent[1]<pt[1]<extent[3]


def road_data():
    # Use the surveyed centrelines throughout the original model area. Outside
    # that rectangle the OSM extract continues the real streets to the horizon.
    core=(local((-79.3964,43.6479)),local((-79.3766,43.6381)))
    city_bounds=(*core[0],*core[1])
    bands={'Expressway':13,'Expressway Ramp':6,'Major Arterial':17,'Minor Arterial':13,
           'Major Arterial Ramp':6,'Collector':11,'Local':8,'Laneway':4,'Other':5}
    for hw,name,w,one,path in read('ground_detail')['streets']:
        # Minimal cartographic overlap at tile boundaries, with the City pass last.
        for a,b in zip(path,path[1:]):
            mid=((a[0]+b[0])/2,(a[1]+b[1])/2)
            if not inside(mid,city_bounds):
                yield name,w,hw=='motorway',one,[a,b]
    for f in read('streets')['features']:
        p=f['properties']; typ=p['FEATURE_CODE_DESC']
        if typ not in bands: continue
        path=[local(ll) for ll in f['geometry']['coordinates']]
        name=p.get('LINEAR_NAME_FULL') or ''
        divided=typ=='Expressway' or 'Ramp' in typ or 'Lake Shore' in name
        w=bands[typ] if 'Lake Shore' not in name else 12
        yield name,w,typ=='Expressway',divided,path


def segments(path):
    for a,b in zip(path,path[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1]; length=math.hypot(dx,dy)
        if length>0: yield a,dx/length,dy/length,length


def stripes(draw,path,dash,gap,offset,ink,width=1,project=at):
    dist=0.
    for a,ux,uy,length in segments(path):
        # The phase stays continuous across bends. Clip both ends to the segment.
        cursor=-(dist%(dash+gap))
        while cursor<length:
            lo,hi=max(0,cursor),min(length,cursor+dash)
            if hi>lo:
                x,y=a[0]-uy*offset,a[1]+ux*offset
                draw.line([project((x+ux*lo,y+uy*lo)),project((x+ux*hi,y+uy*hi))],fill=ink,width=width)
            cursor+=dash+gap
        dist+=length


def _rail(draw, path,mini=False):
    # At 1 m/px the 1.435 m gauge gets two distinct one-pixel rails. Only
    # widely spaced sleepers are drawn; scale would merge individual sleepers.
    dist=0.
    for a,ux,uy,length in segments(path):
        span=1.0 if mini else 1.52
        x,y=a; pos=(-dist)% (4 if mini else 3.5)
        while pos<length:
            u,v=x+pos*ux,y+pos*uy
            draw.line((at((u-uy*span,v+ux*span)),at((u+uy*span,v-ux*span))),fill=(75,67,61))
            pos+=4 if mini else 3.5
        half=.52 if mini else .82
        for k,col in ((-half,(129,126,111)),(half,(102,103,101))):
            x0,y0=x-uy*k,y+ux*k
            draw.line((at((x0,y0)),at((x0+ux*length,y0+uy*length))),fill=col)
        dist+=length


def _tone(grains,base):
    return Image.fromarray(np.clip(np.asarray(base,dtype=np.int16)+grains[...,None],0,255).astype(np.uint8))


def _ground_texture():
    rng=np.random.default_rng(993)
    yy,xx=np.ogrid[:HEIGHT,:WIDTH]
    grains=rng.integers(-3,4,(HEIGHT,WIDTH),dtype=np.int8).astype(np.int16)
    slabs=((xx+yy//4)%19==0) | ((yy-xx//3)%31==0)
    return _tone(grains-4*slabs,(64,68,75))


def _terrain():
    data=read('ground_detail')
    base=_ground_texture(); d=ImageDraw.Draw(base)
    for poly in data['lakeshore']:
        outline=list(poly)
        if outline[-1][0]<outline[0][0]:outline.reverse()
        coords=outline+[(outline[-1][0],BOTTOM+800),(outline[0][0],BOTTOM+800)]
        d.polygon(pixelpath(coords),fill='#254451')
        d.line(pixelpath(outline),fill='#6b787a',width=2)
    for poly in data.get('piers',[]): d.polygon(pixelpath(poly),fill='#777971',outline='#a1a094')
    for poly in data['greens']: d.polygon(pixelpath(poly),fill='#395443',outline='#4a634f')
    for poly in data['yards']: d.polygon(pixelpath(poly),fill='#4b4848')
    for poly in data['plazas']: d.polygon(pixelpath(poly),fill='#858383',outline='#686b70')
    for poly in data['pond']: d.polygon(pixelpath(poly),fill='#446c77',outline='#819195')
    sites=read('landmarks')
    # Paved aprons around the large public buildings continue into the surveyed
    # pedestrian polygons and avoid filling whole surrounding rectangular lots.
    for kind in ('stadium','tower','aquarium','mtcc_north','mtcc_south','hotel','station'):
        path=pixelpath([local(coord) for coord in sites[kind]['lonlat']]); width={'tower':15,'stadium':17,'station':15}.get(kind,8)
        d.line(path,fill='#676a6e',width=width+2,joint='curve')
        d.line(path,fill='#858486',width=width,joint='curve');d.polygon(path,fill='#797c7c')
    for width,path in data['paths']: d.line(pixelpath(path),fill='#8a8986',width=width)
    # Broad arterial sidewalks get a stone edge and two-tone carriageway.
    rd=[r for r in road_data() if not r[2]]
    for _,w,_,_,p in rd: d.line(pixelpath(p),fill='#85868a',width=w+(7 if w>=10 else 4),joint='curve')
    for _,w,_,_,p in rd: d.line(pixelpath(p),fill='#a09e96',width=w+2,joint='curve')
    for _,w,_,_,p in rd: d.line(pixelpath(p),fill='#3e4853',width=w,joint='curve')
    for _,w,_,one,p in rd:
        if w>=10:
            stripes(d,p,5,7,0,'#a39774' if not one else '#858a89')
        if w>=15:
            for k in (-w/4,w/4): stripes(d,p,3,9,k,'#7f8586')
    for path in data['crossings']:
        # Ladders cross perpendicular to the pedestrian route.
        for a,ux,uy,length in segments(path):
            for k in np.arange(1,length,3.6):
                x,y=a[0]+ux*k,a[1]+uy*k
                d.line([at((x-uy*1.8,y+ux*1.8)),at((x+uy*1.8,y-ux*1.8))],fill='#b2b2a5',width=2)
    for path in data['tram']:
        for a,ux,uy,length in segments(path):
            for k in (-.7,.7):
                x,y=a[0]-uy*k,a[1]+ux*k
                d.line((at((x,y)),at((x+length*ux,y+length*uy))),fill='#848587')
    railmask=Image.new('L',base.size); mp=ImageDraw.Draw(railmask)
    for path in data['rails']:
        mp.line(pixelpath(path),fill=255,width=5,joint='curve')
    rng=np.random.default_rng(1931)
    ballast=_tone(rng.integers(-9,9,(HEIGHT,WIDTH),dtype=np.int8),(66,66,68))
    base.paste(ballast,(0,0),railmask); d=ImageDraw.Draw(base)
    for path in data['rails']: _rail(d,path)
    for path in data.get('miniature',[]): _rail(d,path,True)
    for path in data['platforms']:
        if len(path)>=4 and path[0]==path[-1]:
            pts=pixelpath(path); d.polygon(pts,fill='#777b7c');d.line(pts,fill='#a69869',width=1)
    arr=np.array(base)
    grass=np.all(arr==[57,84,67],axis=-1); water=np.all(arr==[37,68,81],axis=-1)
    road=np.all(arr==[62,72,83],axis=-1);stone=np.all(arr==[133,131,131],axis=-1)
    yy,xx=np.ogrid[:HEIGHT,:WIDTH]
    tex=rng.integers(-3,4,(HEIGHT,WIDTH),dtype=np.int8)
    tuft=(xx*31+yy*83)%97<3
    ripple=(np.sin(yy*.78+xx*.06)>.8) & ((xx//8+yy*13)%7<3)
    tone=tex*(grass|water|road|stone)+grass*tuft*8+water*ripple*8
    tone+=stone*((xx+yy//4)%7==0)*4
    arr=np.clip(arr.astype(np.int16)+tone[...,None],0,255).astype(np.uint8)
    # Public lighting stays in world space as the camera turns. Give the
    # mapped lamps small amber pools, and use quieter cool light around water.
    for name,x,y,_,_,_ in props():
        if name=='lamp':
            _pool(arr,(x,y),7.8,6.1,(31,22,11))
    for point in ((-138,195),(-293,146),(-209,22),(-36,24),(57,45),
                  (159,-25),(471,-280),(564,-303),(108,141)):
        _pool(arr,point,14,6.5,(26,19,10))
    result=Image.fromarray(arr);draw=ImageDraw.Draw(result)
    for pool in data['pond']:
        coords=np.asarray(pool)
        if np.max(np.ptp(coords,axis=0))>90: continue
        (x,y)=coords.mean(axis=0)
        # A few discontinuous glints on top of the mapped fountain surface.
        for q in range(0,len(pool)-1,4):
            a,b=pool[q],pool[q+1]
            s=((a[0]*.78+.22*x),(a[1]*.78+.22*y))
            t=((b[0]*.78+.22*x),(b[1]*.78+.22*y))
            draw.line((at(s),at(t)),fill='#749da1',width=1)
    return result


def _pool(arr,position,rx,ry,lamp):
    x,y=at(position)
    l,r=max(0,int(x-2*rx)),min(WIDTH,int(x+2*rx+1))
    t,b=max(0,int(y-2*ry)),min(HEIGHT,int(y+2*ry+1))
    if l>=r or t>=b: return
    yy,xx=np.ogrid[t:b,l:r]
    glow=np.exp(-((xx-x)/rx)**2-((yy-y)/ry)**2)
    # Gentle puddle streaks pass through the light without extending up walls.
    glow*=.76+.24*(np.sin(.88*yy+.1*xx)>.1)
    target=arr[t:b,l:r]
    target[:]=np.minimum(255,target+glow[...,None]*lamp).astype(np.uint8)


@lru_cache(2)
def ground(extended=False):
    if extended:
        from district_waterfront import waterfront_ground
        return waterfront_ground(ground()[0])
    return _terrain(), LEFT, TOP, 1.


def light_waterfront(image,west,north,step):
    from district_waterfront import light_waterfront as light
    return light(image,west,north,step)


def color(hex_value):
    return (*bytes.fromhex(hex_value),255)


@lru_cache(None)
def _tree(kind):
    # Separate crowns and branches leave sky gaps under a street tree. Variation
    # is fixed in model space, so highlights do not crawl during the camera orbit.
    rng=random.Random(223+kind)
    v=np.zeros((18,16,16,4),np.uint8); zz,yy,xx=np.indices(v.shape[:3])
    bark='655344';v[0:9,7:9,7:9]=color(bark)
    leaves=('355745','42694e','517754','61905d') if kind!=3 else ('5e5944','796e4d','8f8557','a89967')
    for i in range(6):
        ang=math.tau*i/6+rng.uniform(-.2,.2); radius=3.0 if kind%2 else 2.6
        cx=7.5+radius*math.cos(ang);cy=7.5+radius*math.sin(ang); height=10.8+rng.uniform(-.4,1.8)
        for j in range(7):
            v[5+j,round(7.6+(cy-7.6)*j/6),round(7.6+(cx-7.6)*j/6)]=color(bark)
        q=((xx-cx)/(3.5+rng.random()*.6))**2 + ((yy-cy)/3.6)**2 + ((zz-height)/4.4)**2
        lum=(height-zz)*-.21+(cx-xx)*.21+(cy-yy)*.16
        for level,(a,b) in enumerate(((-50,-.9),(-.9,-.05),(-.05,1.1),(1.1,50))):
            v[(q<1.0)&(lum>=a)&(lum<b)]=color(leaves[level])
    crown=((xx-7.)/3.4)**2+((yy-7.2)/3.5)**2+((zz-13.7)/3.0)**2
    v[crown<1]=color(leaves[2]);v[(crown<1)&(zz>15)]=color(leaves[3])
    return v


@lru_cache(None)
def _street_prop(kind):
    if kind=='lamp':
        v=np.zeros((19,7,5,4),np.uint8)
        v[:2,3:6,1:4]=color('54565b');v[2:16,4:6,2:3]=color('849194')
        v[15:17,1:6,2:3]=color('7b898e')
        v[15:17,0:3,1:4]=color('556066');v[15,0:3,1:4]=color('ffd093')
    elif kind=='bench':
        v=np.zeros((4,5,8,4),np.uint8)
        v[:2,1:4,1:2]=color('4d575c');v[:2,1:4,6:7]=color('4d575c')
        v[2,1:4,0:8]=color('a99878');v[3,1:2,0:8]=color('ab9776')
    elif kind=='water tower':
        v=np.zeros((39,22,22,4),np.uint8);z,y,x=np.indices(v.shape[:3]);r=np.hypot(x-10.5,y-10.5)
        for a,b in ((5,5),(5,16),(16,5),(16,16)):
            v[:23,b:b+1,a:a+1]=color('677473')
            for h in range(3,20):
                offset=round((h-3)*11/17)
                v[h,b,5+offset]=color('667674');v[h,5+offset,a]=color('667674')
        v[(z>=21)&(z<=34)&(r<9)]=color('5b8070')
        v[(z>=24)&(z<=31)&(r<9)&(x<9)]=color('77927b')
        v[(np.isin(z,[22,27,33]))&(r<9.3)]=color('829c84')
        v[(z>=34)&(z<38)&(r<10-(z-34)*2.6)]=color('8b988a')
        v[38,10:12,10:12]=color('a5ada2')
    else:
        # A compact interpretation of the museum's black-and-gold CNR Northern
        # 4-8-4 and coal tender. The locomotive nose is local +Y.
        v=np.zeros((13,78,11,4),np.uint8); z,y,x=np.indices(v.shape[:3])
        v[3:6,4:74,2:9]=color('41474b')
        v[4:10,3:25,1:10]=color('383d40');v[10,4:24,2:9]=color('515352')
        v[9:11,11:18,2:6]=color('2d3235');v[8,3:25,1:10]=color('ac945d')
        v[(np.hypot(x-5,z-7.1)<3.6)&(y>=34)&(y<69)]=color('33383b')
        for band in (42,48,55,62):
            v[(np.hypot(x-5,z-7.1)<3.8)&(y==band)]=color('7f8077')
        v[5:12,27:39,1:10]=color('3a4548');v[10:12,29:34,1:10]=color('80979b')
        v[12,26:39,0:11]=color('454b4a');v[10:13,62:66,4:7]=color('413d3c')
        v[10:12,49:54,3:8]=color('62615b');v[7:9,69,4:7]=color('cbad72')
        for axle in (6,10,18,22,31,36,42,48,54,60,67,71):
            rr=2.05 if axle in (42,48,54,60) else 1.6
            wheels=(np.hypot(y-axle,z-2.5)<rr)&((x<3)|(x>7))
            v[wheels]=color('414951');v[wheels&((x==1)|(x==9))]=color('738184')
        v[3,41:61,1]=v[3,41:61,9]=color('a4a295')
        v[3,69:76,1:10]=color('584e45');v[2,72:77,2:9]=color('414449')
    return v


def _pedestrian_bridge(name,a,b,width,open_air=False):
    dx,dy=b[0]-a[0],b[1]-a[1]; dist=math.hypot(dx,dy)
    m=.65; w=max(4,round(width/m)); n=math.ceil(dist/m)+1
    deck=16 if open_air else 15
    v=np.zeros((deck+(8 if open_air else 11),n,w,4),np.uint8)
    v[deck-2:deck,:,:]=color('6d7880');v[deck-1,:,:]=color('a29e92')
    if open_air:
        for side in (0,w-1):
            v[deck:deck+3,:,side]=color('637479');v[deck+3,:,side]=color('aaa895')
            for j in range(0,n,8):
                v[deck:deck+5,j,side]=color('829299')
                v[deck+4,j,side]=color('e6bf85')
        # Main pedestals stay behind the two rail-cut abutments.
        v[:deck,:3,2:w-2]=color('7d7e7b');v[:deck,-3:,2:w-2]=color('7d7e7b')
    else:
        v[deck:deck+4,:,:]=color('52727d')
        for side in (0,w-1):
            for j in range(0,n,9):
                v[deck:deck+7,j:j+1,side]=color('a4b2b3')
            v[deck+1,:,side]=color('b3a68b')
        for xx in range(w):
            h=deck+5+round(2.6*math.sin(math.pi*(xx+.5)/w))
            v[h,:,xx]=color('849ca8' if xx<w*.57 else '71909c')
            v[h,::9,xx]=color('b3c1c0')
    return name,(a[0]+b[0])/2,(a[1]+b[1])/2,math.degrees(math.atan2(-dx,dy)),m,v


def _bridges():
    data=read('ground_detail');poly=data['rod-robbie'][0][:-1]
    # Principal axis of the actual bridge polygon gives the endpoints at each
    # abutment, independent of the map's oblique grid.
    pts=np.asarray(poly,float)
    axis=np.linalg.svd(pts-pts.mean(0))[2][0];along=(pts-pts.mean(0))@axis
    a=pts.mean(0)+axis*along.min();b=pts.mean(0)+axis*along.max()
    yield _pedestrian_bridge('Rod Robbie Bridge',a,b,13.,True)
    for way in read('rail_detail'):
        if way['kind']!='skywalk': continue
        points=[local(ll) for ll in way['lonlat']]
        # This is the named outdoor above-rail bridge. Other named pieces of
        # the SkyWalk run inside the convention centre and station volumes.
        if way['osm_way']==32023075:
            for i,(a,b) in enumerate(zip(points,points[1:])):
                if math.dist(a,b)>5:
                    yield _pedestrian_bridge('SkyWalk span '+str(i+1),a,b,6.)

    yield from _gardiner(False)


def _pier_shift(project):
    """Keep the columns beneath the deck out of the Lake Shore traffic lanes."""
    from night_traffic import _circuits
    rows = np.concatenate([points for _,points,*_ in _circuits()])
    lanes = np.array([project(p) for p in rows])
    def shift(u,v,ux,uy):
        # Keep the original 42 m spacing wherever possible. Where the
        # street crosses below, move the pier along its span first, then
        # toward the edge of the deck. Never plant a column in a lane.
        close = lanes[(abs(lanes[:,0]-u)<25)&(abs(lanes[:,1]-v)<25)]
        for across in (0,2,-2,4,-4):
            for along in (0,3,-3,6,-6,9,-9,12,-12,15,-15):
                x = round(u+ux*along-uy*across)
                y = round(v+uy*along+ux*across)
                if not np.any((abs(close[:,0]-x)<=4)&(abs(close[:,1]-y)<=5)):
                    return x,y
        return None
    return shift


def _gardiner(extended):
    # Rasterize all carriageways once into small world-axis chunks. This gives
    # the deck an uninterrupted curve and matching barriers at section joins.
    if extended:
        from district_waterfront import WEST, EAST
        paths=[(13,path) for name,typ,path in read('waterfront')['roads']
               if typ=='Expressway' and name in ('F G Gardiner Xy E','F G Gardiner Xy W')]
        left_world,top_world=WEST,-855
        size=EAST-WEST,1885
    else:
        paths=[(w,path) for _,w,fly,_,path in road_data() if fly]
        left_world,top_world=LEFT,TOP
        size=WIDTH,HEIGHT
    def project(point):
        return round(point[0]-left_world),round(point[1]-top_world)
    shift=_pier_shift(project) if extended else None
    deck=Image.new('RGBA',size)
    layers=[Image.new('L',deck.size) for _ in range(3)]
    p=ImageDraw.Draw(deck); lower,edge,piers=[ImageDraw.Draw(im) for im in layers]
    for w,path in paths:
        pts=[project(q) for q in path]
        p.line(pts,fill=color('7e8583'),width=w+2,joint='curve')
        lower.line(pts,fill=255,width=w+2,joint='curve');edge.line(pts,fill=255,width=w+2,joint='curve')
        if extended:
            for x,y in (pts[0],pts[-1]):
                r=(w+2)//2; cap=(x-r,y-r,x+r,y+r)
                p.ellipse(cap,fill=color('7e8583'));lower.ellipse(cap,fill=255);edge.ellipse(cap,fill=255)
    for w,path in paths:
        pts=[project(q) for q in path];p.line(pts,fill=color('56606a'),width=w,joint='curve')
        edge.line(pts,fill=0,width=max(w-1,1),joint='curve')
        if extended:
            for x,y in (pts[0],pts[-1]):
                r=(w-1)//2; cap=(x-r,y-r,x+r,y+r)
                p.ellipse(cap,fill=color('56606a'));edge.ellipse(cap,fill=0)
        if w>=10:
            for off in (-w/6,w/6): stripes(p,path,5,8,off,color('a5a9a0'),project=project)
        cumulative=0
        for a,ux,uy,length in segments(path):
            # Fixed world station controls pier spacing across short arc pieces.
            for tick in range(math.ceil(min(a[0],a[0]+ux*length)/42),math.ceil(max(a[0],a[0]+ux*length)/42)):
                if abs(ux)<.1: continue
                s=(42*tick-a[0])/ux
                if 0<=s<=length:
                    u,v=project((a[0]+ux*s,a[1]+uy*s))
                    if shift:
                        column=shift(u,v,ux,uy)
                        if column is None:continue
                        u,v=column
                    piers.rectangle((u-1,v-2,u+1,v+2),fill=255)
            cumulative+=length
    box=deck.getbbox()
    if not box: return
    for top in range(box[1]//96*96,box[3],96):
        for left in range(box[0]//96*96,box[2],96):
            area=(left,top,min(left+96,size[0]),min(top+96,size[1]))
            tile=deck.crop(area)
            sub=tile.getbbox()
            if not sub:continue
            if extended:
                area=(left+sub[0],top+sub[1],left+sub[2],top+sub[3])
                tile=tile.crop(sub)
            top_art=np.asarray(tile)
            floor,rail,leg=[np.asarray(i.crop(area))>0 for i in layers]
            h,w=top_art.shape[:2];v=np.zeros((11,h,w,4),np.uint8)
            v[:7,leg]=color('747574');v[7,floor]=color('686e72');v[8,:,:]=top_art
            v[9,rail]=color('a1a1a0')
            yield (f'Gardiner deck {left}:{top}',left_world+area[0]+w/2,top_world+area[1]+h/2,0,1.,v)


def _occupied():
    mask=Image.new('L',(WIDTH,HEIGHT))
    p=ImageDraw.Draw(mask)
    for feat in read('buildings')['features']:
        geo=feat['geometry']; parts=geo['coordinates'] if geo['type']=='MultiPolygon' else [geo['coordinates']]
        for rings in parts:
            vertices=pixelpath([local(z) for z in rings[0]])
            p.polygon(vertices,fill=255)
            p.line(vertices,fill=255,width=6,joint='curve')
    for k,feature in read('landmarks').items():
        if k=='park': continue
        vertices=pixelpath([local(z) for z in feature['lonlat']]);p.polygon(vertices,fill=255)
        p.line(vertices,fill=255,width=6,joint='curve')
    data=read('ground_detail')
    for path in data['rails']: p.line(pixelpath(path),fill=255,width=6)
    for _,width,_,_,path in road_data():p.line(pixelpath(path),fill=255,width=max(3,width+2))
    return np.array(mask)


@lru_cache(2)
def props(extended=False):
    """Static instances: (name, east, south, yaw_degrees, metres/voxel, z/y/x RGBA)."""
    if extended:
        return [o for o in props() if not o[0].startswith('Gardiner deck ')]+list(_gardiner(True))
    result=list(_bridges())
    data=read('ground_detail'); blocked=_occupied();placed=[]
    try:
        from district_blocks import building_at
    except ImportError:   # The ground can also be rebuilt as a standalone asset.
        building_at=lambda x,y:False
    rng=random.Random(2704)
    # Keep source locations. Greater spacing in distant blocks keeps focusing
    # the model budget on the plaza, public parks and tree-lined approaches.
    for kind in ('tree','lamp','bench'):
        candidates=list(data[kind])
        rng.shuffle(candidates)
        candidates.sort(key=lambda p:round(math.hypot(p[0]-60,p[1]-35)/50))
        counts=0
        for x,y in candidates:
            if not inside((x,y)): continue
            px,py=at((x,y))
            if blocked[py,px] or building_at(x,y):continue
            proximity=6.5 if kind=='tree' else 4.0
            if any((x-qx)**2+(y-qy)**2<max(proximity,qr)**2 for qx,qy,qr in placed):continue
            if kind=='tree':
                model=rng.randrange(4);step=rng.choice((.57,.64,.71,.77))
                result.append((f'street canopy {model}',x,y,rng.choice((0,90,180,270)),step,_tree(model)))
                placed.append((x,y,10. if math.hypot(x,y)>260 else 6.8))
            else:
                result.append((kind,x,y,rng.choice((0,90,180,270)),.5,_street_prop(kind)))
                placed.append((x,y,18 if kind=='bench' else 25))
            counts+=1
            if counts>={'tree':145,'lamp':43,'bench':24}[kind]:break
    wp=np.array(data['water-tower'][0][:-1]); wx,wy=(wp.max(0)+wp.min(0))/2
    result.append(('Roundhouse water tower',wx,wy,0,.48,_street_prop('water tower')))
    # The centreline of the long display siding runs from the turntable toward
    # Bremner. Place the engine near the northern exhibit board, clear of the pit.
    path=next(w['lonlat'] for w in read('rail_detail') if w['osm_way']==183438651)
    a,b=[local(p) for p in (path[0],path[-1])]
    x,y=a[0]+.26*(b[0]-a[0]),a[1]+.26*(b[1]-a[1])
    yaw=math.degrees(math.atan2(b[0]-a[0],a[1]-b[1]))
    result.append(('CNR 6213 display engine',x,y,yaw,.39,_street_prop('steam')))
    return result


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--refresh',action='store_true',help='download and resample the OSM extract')
    args=parser.parse_args()
    if args.refresh: refresh_surface()
    else:
        image,x,y,m=ground()
        print(f'{image.size}, origin ({x}, {y}), {m} m/px, {len(props())} static props')

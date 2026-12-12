"""World-space Toronto Harbour terrain and waterfront lights for the full-frame orbit."""
from functools import lru_cache
import math
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from district_ground import LEFT as CORE_LEFT, TOP as CORE_TOP, read

WEST, NORTH, EAST, SOUTH = -2550, -2400, 2750, 2450
SIZE = (EAST - WEST, SOUTH - NORTH)
ROAD_WIDTH = {'Expressway':13,'Expressway Ramp':6,'Major Arterial':17,'Minor Arterial':13,
              'Major Arterial Ramp':6,'Collector':11,'Local':8,'Laneway':4,'Other':5}


def px(p):
    return p[0]-WEST,p[1]-NORTH


def path_px(path):
    return [px(p) for p in path]


def ink_polygons(draw, records, fill):
    for _,rings in records:
        draw.polygon(path_px(rings[0]), fill=fill)


@lru_cache(1)
def water_mask():
    """Union surveyed water polygons while preserving island and peninsula holes."""
    water=Image.new('L',SIZE)
    for name,rings in read('waterfront')['water']:
        own=Image.new('L',SIZE)
        pen=ImageDraw.Draw(own)
        for i,ring in enumerate(rings):
            pen.polygon(path_px(ring),fill=255 if i==0 else 0)
        water=ImageChops.lighter(water,own)
    return water


@lru_cache(1)
def marine():
    return read('waterfront')['marine']


def road_marks(pen, points, color):
    dist=0
    for a,b in zip(points,points[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
        if length<1:continue
        u,v=dx/length,dy/length
        for start in range(-round(dist%19), math.ceil(length),19):
            left=max(0,start);right=min(start+6,length)
            if right>left:pen.line((a[0]+u*left,a[1]+v*left,a[0]+u*right,a[1]+v*right),fill=color)
        dist+=length


def wide_ground():
    data=read('waterfront')
    canvas=Image.new('RGB',SIZE,'#44474c')
    pen=ImageDraw.Draw(canvas)
    ink_polygons(pen,data['parks'],'#405a47')
    ink_polygons(pen,data['woods'],'#354a3c')
    for _,typ,path in data['roads']:
        if typ in ('Walkway','Trail'):
            pen.line(path_px(path),fill='#67736d',width=2,joint='curve')
    roads=[(ROAD_WIDTH[typ],typ,path_px(path)) for name,typ,path in data['roads'] if typ in ROAD_WIDTH]
    for w,_,p in roads:
        pen.line(p,fill='#797d82',width=w+5,joint='curve')
    for w,typ,p in roads:
        pen.line(p,fill='#4c555e' if typ!='Expressway' else '#565e67',width=w,joint='curve')
        if w>=11:road_marks(pen,p,'#97957d')
    for _,_,path in data['rail']:
        p=path_px(path);pen.line(p,fill='#4e4a4b',width=9)
        for delta in (-2,2):
            pen.line([(x,y+delta) for x,y in p],fill='#85837c',width=1)
    return canvas


def draw_airfield(canvas):
    pen=ImageDraw.Draw(canvas)
    for kind,ref,coords in sorted(marine(),key=lambda w: w[0]!='aerodrome'):
        p=path_px(coords)
        if kind=='aerodrome' and p[0]==p[-1]:pen.polygon(p,fill='#435345')
        if kind=='apron' and p[0]==p[-1]:pen.polygon(p,fill='#64696b')
        if kind=='taxiway':
            if p[0]==p[-1]:pen.polygon(p,fill='#55595a')
            else:pen.line(p,fill='#55595a',width=14,joint='curve');pen.line(p,fill='#938461',width=1)
        if kind=='runway':
            if p[0]==p[-1]:pen.polygon(p,fill='#4e5256')
            else:pen.line(p,fill='#4e5256',width=44);road_marks(pen,p,'#a5a49a')
    return canvas


def piers_mask():
    docks=Image.new('L',SIZE)
    pen=ImageDraw.Draw(docks)
    for kind,_,coords in marine():
        if kind not in ('pier','groyne','breakwater'):continue
        p=path_px(coords)
        if p[0]==p[-1] and len(p)>3:pen.polygon(p,fill=255)
        else:pen.line(p,fill=255,width=2 if kind=='pier' else 4)
    return docks


@lru_cache(1)
def boats():
    # Moor small watercraft beside some surveyed finger piers. Both hull and
    # cabin are mask-checked, so they stay off the quays and solid ground.
    sea=water_mask()
    rng=random.Random(6213); used=[]; rows=[]
    for kind,_,pts in marine():
        if kind!='pier' or pts[0]==pts[-1]:continue
        x0,y0=pts[0];x1,y1=pts[-1];d=math.hypot(x1-x0,y1-y0)
        if d<5 or d>230:continue
        dx,dy=(x1-x0)/d,(y1-y0)/d
        for q in np.arange(5.,d-2,12.):
            if rng.random()>.36:continue
            sign=rng.choice((-1,1))
            x,y=x0+q*dx-sign*dy*3.1,y0+q*dy+sign*dx*3.1
            ux,uy=px((x,y))
            if not(6<ux<SIZE[0]-6 and 6<uy<SIZE[1]-6): continue
            if not all(sea.getpixel((round(ux+a),round(uy+b))) for a,b in ((0,0),(4*dx,4*dy),(-4*dx,-4*dy))):continue
            if any((x-a)**2+(y-b)**2<62 for a,b in used):continue
            used.append((x,y))
            rows.append((ux,uy,dx,dy,rng.uniform(6,10),rng.randrange(3)))
    return rows


def paint_docks(canvas):
    pen=ImageDraw.Draw(canvas)
    for kind,_,path in marine():
        if kind not in ('pier','breakwater','groyne'):continue
        pts=path_px(path); col='#8a8678' if kind=='pier' else '#6b7377'
        if len(path)>3 and path[0]==path[-1]:pen.polygon(pts,fill=col,outline='#777b7e')
        else:pen.line(pts,fill=col,width=2 if kind=='pier' else 4,joint='curve')
    for x,y,dx,dy,length,paint in boats():
        # Short stern, pointed bow and a darker cockpit amidships.
        local=lambda a,b:(x+dx*a-dy*b, y+dy*a+dx*b)
        hull=[local(-length*.48,-1.25),local(length*.19,-1.35),
              local(length*.52,0),local(length*.19,1.35),local(-length*.48,1.25)]
        pen.polygon(hull,fill=('#b8bcbb','#92a4ac','#bcad98')[paint])
        pen.line([local(-length*.20,0),local(length*.15,0)],fill='#4e6874',width=1)


def waterfront_ground(core):
    canvas=wide_ground()
    # Fade the legacy one-metre art into identically registered City geometry.
    # Water is surveyed across both areas below, with no rectangle at the join.
    w,h=core.size
    xx=np.minimum(np.arange(w),np.arange(w)[::-1])[None,:]
    yy=np.minimum(np.arange(h),np.arange(h)[::-1])[:,None]
    blend=np.minimum(255,np.minimum(xx,yy)*255//115).astype(np.uint8)
    canvas.paste(core,px((CORE_LEFT,CORE_TOP)),Image.fromarray(blend))
    draw_airfield(canvas)
    canvas.paste((37,68,81),(0,0,*SIZE),water_mask())
    paint_docks(canvas)
    return canvas,WEST,NORTH,1.


def _wet_surface():
    wet=ImageChops.subtract(water_mask(),piers_mask())
    pen=ImageDraw.Draw(wet)
    for x,y,dx,dy,length,_ in boats():
        pen.line((x-dx*length*.54,y-dy*length*.54,x+dx*length*.55,y+dy*length*.55),fill=0,width=4)
    return wet


def _shore_lights(wet):
    """Place ribbons at real wharf edges; use mapped shoreside lamp nodes first."""
    source=read('ground_detail'); seeds=[]
    for x,y in source['lamp']:
        if not -1740<x<1880 or y<-130:continue
        sx,sy=px((x,y))
        if wet.getpixel((sx,sy)):continue
        for dy in range(2,32,3):
            if wet.getpixel((sx,sy+dy)):
                seeds.append((x,y+dy));break
    # Public activity is concentrated at the marina mouths and on the wharves.
    # Each approximate landmark column is snapped to its actual wet boundary.
    for x in (-1470,-1220,-1120,-875,-747,-652,-578,-476,-412,-342,-225,-106,-47,48,
              117,165,222,313,387,459,542,611,708,783,897,984,1108,1286,1481,1623,1775,1933):
        sx=x-WEST
        for y in range(-375,1370,2):
            sy=y-NORTH
            if wet.getpixel((sx,sy)) and wet.getpixel((sx,sy+13)) and wet.getpixel((sx,sy+27)):
                seeds.append((x,y));break
    filtered=[]
    for x,y in sorted(seeds):
        if not any((x-a)**2+(y-b)**2<19**2 for a,b in filtered):filtered.append((x,y))
    return filtered


def light_waterfront(image,west,north,step):
    """Apply the authored nocturnal surface to the already graded one-metre atlas."""
    if (west,north,step)!=(WEST,NORTH,1.):
        raise ValueError('Water lighting requires the extended metre atlas')
    arr=np.asarray(image) if isinstance(image,np.ndarray) else np.array(image.convert('RGB'))
    if not arr.flags.writeable:arr=arr.copy()
    wet=_wet_surface();mask=np.asarray(wet)
    # Distance to the nearest surveyed bank varies the dark blue-green edge.
    coarse=wet.resize((SIZE[0]//8,SIZE[1]//8),Image.Resampling.BOX)
    halo=ImageChops.invert(coarse).filter(ImageFilter.GaussianBlur(3.3)).resize(SIZE,Image.Resampling.BILINEAR)
    bank=np.asarray(halo)
    rng=np.random.default_rng(2677)
    ink=np.array([11,26,40],dtype=np.float32)
    for y0 in range(0,SIZE[1],100):
        rows=mask[y0:y0+100]>0
        if not np.any(rows):continue
        y,x=np.ogrid[y0+NORTH:y0+NORTH+len(rows),WEST:EAST]
        x=x.astype(np.float32); y=y.astype(np.float32)
        waves=np.sin(y*.34+x*.023+1.3*np.sin(x*.040)+.55*np.sin(y*.045))
        broad=np.sin(y*.045+x*.012+2*np.sin(x*.012-y*.008))
        pieces=(np.sin(x*.091-y*.032)+np.sin(y*.082+x*.059)>.13)
        streak=(waves>.77)*pieces*(3.+2*(broad>0))
        bank_amount=bank[y0:y0+len(rows)].astype(np.float32)/255.
        tones=(ink + (broad*.75+streak)[...,None]*[.48,.86,1.1] +
               bank_amount[...,None]*[13.,19.,23.])
        win=arr[y0:y0+len(rows)]
        win[rows]=tones[rows].astype(np.uint8)
    pal=[(125,83,39),(102,91,65),(47,93,112),(140,86,46),(95,66,67)]
    for x,y in _shore_lights(wet):
        cx,cy=px((x,y)); length=rng.uniform(34,115);width=rng.uniform(6.2,17.5)
        l=int(cx-width*2);r=int(cx+width*2)+1;t=int(cy);b=int(cy+length)+1
        yy,xx=np.ogrid[t:b,l:r];u=xx-cx;v=(yy-cy)/length
        offset=np.sin(v*15+cx)*v*2.8;width_at=width*(.30+.87*v)
        shape=np.exp(-((u-offset)/width_at)**2)*np.maximum(0,1-v)**1.65
        wave=(np.sin(yy*.88+.6*np.sin(xx*.25)+.11*u)+
              .68*np.sin(yy*.48-.19*u)+.37*np.cos(yy*.26+u*.14))
        broken=.38+.62*(np.sin(xx*.65+yy*.36)+.6*np.cos(xx*.27-yy*.56)>-.2)
        alpha=shape*(.09+.91*(wave>.26))*broken*(mask[t:b,l:r]>0)
        tint=pal[rng.integers(len(pal))]
        patch=arr[t:b,l:r]
        patch[:]=np.minimum(255,patch+alpha[...,None]*tint).astype(np.uint8)
        for off in (0,1):
            arr[cy-1,cx+off] = np.maximum(arr[cy-1,cx+off],np.minimum(255,np.array(tint)*1.45+29))
    return Image.fromarray(arr)

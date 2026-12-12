"""Locate street fixtures on the surveyed road network and paint their receiving surfaces."""
from collections import defaultdict
from dataclasses import dataclass, replace
from functools import lru_cache
import math
import zlib

import numpy as np
from PIL import Image, ImageDraw

from district_ground import read
from district_waterfront import WEST, NORTH, SIZE, ROAD_WIDTH, path_px, water_mask, piers_mask


@dataclass(frozen=True)
class Lamp:
    x: float                 # position of the light source, in local metres
    y: float
    height: float
    base_z: float
    led: bool
    kind: str
    road: str
    ux: float                # street tangent
    uy: float
    pool_x: float
    pool_y: float
    foot_x: float
    foot_y: float
    mapped: bool


def salt(key):
    return zlib.crc32(key.encode())


def cell(x,y,step=12):
    return math.floor(x/step),math.floor(y/step)


def nearby(grid,x,y,radius,step=12):
    a,b=cell(x-radius,y-radius,step);c,d=cell(x+radius,y+radius,step)
    for i in range(a,c+1):
        for j in range(b,d+1):
            yield from grid.get((i,j),())


def route_kind(name,typ):
    if typ=='Expressway' and 'Gardiner' in name:return 'gardiner'
    if 'lake shore' in name.lower() or 'lakeshore' in name.lower():return 'lake shore'
    if typ in ('Major Arterial','Minor Arterial','Collector','primary','secondary','tertiary','trunk'):return 'arterial'
    if typ in ('Trail','Walkway'):return 'path'
    return 'local'


def make_lamp(fx,fy,ux,uy,side,kind,road,mapped):
    height={'arterial':8.5,'local':6.5,'path':4.0,'gardiner':14.,'lake shore':12.}[kind]
    arm={'arterial':1.7,'local':1.1,'path':0.,'gardiner':2.6,'lake shore':2.1}[kind]
    inward_x=side*uy;inward_y=-side*ux
    x=fx+arm*inward_x;y=fy+arm*inward_y
    throw={'arterial':4.0,'local':2.4,'path':.8,'gardiner':4.2,'lake shore':4.5}[kind]
    return Lamp(x,y,height,9. if kind=='gardiner' else 0.,False,kind,road,ux,uy,
                fx+throw*inward_x,fy+throw*inward_y,fx,fy,mapped)


def sample_route(points,distances):
    points=np.asarray(points,float)
    starts=np.r_[True,np.any(np.diff(points,axis=0)!=0,axis=1)]
    points=points[starts]
    if len(points)<2:return
    delta=np.diff(points,axis=0);lengths=np.hypot(delta[:,0],delta[:,1])
    cumulative=np.r_[0.,np.cumsum(lengths)]
    for s in distances(cumulative[-1]):
        i=min(len(delta)-1,np.searchsorted(cumulative,s,side='right')-1)
        ux,uy=delta[i]/lengths[i];x,y=points[i]+(s-cumulative[i])*np.array((ux,uy))
        yield x,y,ux,uy


@lru_cache(1)
def lamps():
    data=read('waterfront'); detail=read('ground_detail')
    from district_blocks import building_at, _extension_grid, FAR_LEFT, FAR_TOP, FAR_UNIT
    outer, _ = _extension_grid()
    def in_building(x,y):
        if building_at(x,y):return True
        ix=math.floor((x-FAR_LEFT)/FAR_UNIT);iy=math.floor((y-FAR_TOP)/FAR_UNIT)
        return 0<=ix<outer.shape[1] and 0<=iy<outer.shape[0] and bool(outer[iy,ix])
    parks=Image.new('1',SIZE); pd=ImageDraw.Draw(parks)
    for _,rings in data['parks']:
        for i,ring in enumerate(rings):pd.polygon(path_px(ring),fill=int(i==0))
    for ring in detail['greens']:pd.polygon(path_px(ring),fill=1)
    sea=water_mask(); piers=piers_mask()
    def in_bounds(x,y):
        return 1<=x-WEST<SIZE[0]-1 and 1<=y-NORTH<SIZE[1]-1
    def at(x,y):return round(x-WEST),round(y-NORTH)
    # Build short centreline references so surveyed lamp nodes keep their true
    # position while inheriting the width and direction of the nearest street.
    route_grid=defaultdict(list);routes=[]
    def add(name,typ,width,points,extra=False):
        if len(points)<2:return
        name=name or '';kind=route_kind(name,typ)
        routes.append((name,kind,width,points,extra))
        if extra:return
        for x,y,ux,uy in sample_route(points,lambda ln:np.linspace(0,ln,math.ceil(ln/8)+1)):
            if in_bounds(x,y):route_grid[cell(x,y)].append((x,y,ux,uy,kind,width,name))
    for name,typ,points in data['roads']:
        if typ in ROAD_WIDTH or typ in ('Walkway','Trail','Access Road','Collector Ramp','Minor Arterial Ramp'):
            add(name,typ,ROAD_WIDTH.get(typ,3 if typ in ('Walkway','Trail') else 6),points)
    for typ,name,width,_,points in detail['streets']:
        if typ not in ('motorway','motorway_link'):add(name,typ,width,points,True)
    for width,points in detail['paths']:add('','Walkway',width,points,True)

    result=[];occupants=defaultdict(list)
    def put(lamp):
        result.append(lamp);occupants[cell(lamp.x,lamp.y)].append(lamp)
    for x,y in detail['lamp']:
        # A ground-level observation has precedence where the highway overlaps a
        # surface street. The overhead carriageway receives its own elevated fixtures.
        near=[p for p in nearby(route_grid,x,y,22) if p[4]!='gardiner']
        best=min(near,key=lambda p:(p[0]-x)**2+(p[1]-y)**2,default=None)
        if best is not None and math.hypot(best[0]-x,best[1]-y)<20:
            cx,cy,ux,uy,kind,width,name=best
            side=1 if (x-cx)*(-uy)+(y-cy)*ux>=0 else -1
        else:ux,uy,kind,name,side=1.,0.,'path','',1
        put(make_lamp(x,y,ux,uy,side,kind,name,True))

    for name,kind,width,points,extra in routes:
        spacing={'gardiner':45.,'lake shore':45.,'arterial':30.,'local':40.,'path':35.}[kind]
        sides=(1,-1) if kind in ('arterial','lake shore') else (1,)
        for side in sides:
            def distances(length):
                # Centrelines are cut into street blocks at intersections. Fit
                # whole intervals so adjoining segments avoid duplicate end lamps.
                n=max(1,round(length/spacing))
                if length<8:return ()
                phase=.25 if len(sides)==2 and side==1 else (.75 if len(sides)==2 else .5)
                return (np.arange(n)+phase)*length/n
            for x,y,ux,uy in sample_route(points,distances):
                if not in_bounds(x,y):continue
                if kind=='path' and not parks.getpixel(at(x,y)):continue
                if extra:
                    candidates=nearby(route_grid,x,y,10.)
                    if any((c[0]-x)**2+(c[1]-y)**2<59 and (c[4]=='path')==(kind=='path') for c in candidates):continue
                offset=(width*.5+.45) if kind!='gardiner' else width*.40
                fx=x-side*uy*offset;fy=y+side*ux*offset
                if not in_bounds(fx,fy):continue
                address=at(fx,fy)
                if sea.getpixel(address) and not piers.getpixel(address):continue
                lamp=make_lamp(fx,fy,ux,uy,side,kind,name,False)
                if not lamp.base_z and (in_building(fx,fy) or in_building(lamp.x,lamp.y)):
                    # A narrow sidewalk can fall inside a coarsely surveyed
                    # footprint. Slide the arm closer to the street or use its
                    # opposite curb for a local road. Skip enclosed passages.
                    alternative=None
                    for inward in (.62, -.86):
                        if inward<0 and len(sides)>1:continue
                        test_side=side if inward>=0 else -side
                        candidate=make_lamp(x-side*uy*offset*inward,y+side*ux*offset*inward,
                                            ux,uy,test_side,kind,name,False)
                        if not in_building(candidate.foot_x,candidate.foot_y) and not in_building(candidate.x,candidate.y):
                            alternative=candidate;break
                    if alternative is None:continue
                    lamp=alternative
                # Keep both rows on arterials; avoid near-collisions with mapped
                # lamps, short junction fragments and shared path segments.
                limit=7. if kind=='arterial' else (6. if kind=='lake shore' else 11.)
                if any(q.base_z==lamp.base_z and (q.x-lamp.x)**2+(q.y-lamp.y)**2<limit**2
                       for q in nearby(occupants,lamp.x,lamp.y,limit)):continue
                put(lamp)
    # Conversion is clustered by named street section rather than assigning
    # two unrelated colours to adjacent poles on the same block.
    groups=defaultdict(list)
    for i,q in enumerate(result):
        group=(q.road or q.kind,*cell(q.x,q.y,280))
        groups[group].append(i)
    goal=round(.10*len(result))
    for key,indices in sorted(groups.items(),key=lambda kv:salt(str(kv[0]))):
        if len(indices)>goal:continue
        for i in indices:result[i]=replace(result[i],led=True)
        goal-=len(indices)
        if not goal:break
    return tuple(result)


def fixture_array(sources):
    return np.asarray([(q.x,q.y,q.foot_x,q.foot_y,q.base_z,q.height,
                        float(q.led),{'path':1.,'local':2.}.get(q.kind,0.)) for q in sources],np.float64)


def pool_gain(kind):
    return {'local':.60, 'path':.32}.get(kind, 1.)


def paint_pools(rgb,west,north,sources,surface=None):
    """Apply light to a ground atlas or to the actual road-bearing voxel layer."""
    h,w=rgb.shape[:2]
    for q in sources:
        spread={'arterial':9.,'local':6.7,'path':4.8,'gardiner':11.,'lake shore':10.}[q.kind]
        reach=math.ceil(2.8*spread)
        cx=q.pool_x-west;cy=q.pool_y-north
        left=max(0,math.floor(cx-reach));right=min(w,math.ceil(cx+reach+1))
        top=max(0,math.floor(cy-reach));bottom=min(h,math.ceil(cy+reach+1))
        if left>=right or top>=bottom:continue
        yy,xx=np.ogrid[top:bottom,left:right];dx=xx+.5-cx;dy=yy+.5-cy
        u=(dx*q.ux+dy*q.uy)/spread;v=(-dx*q.uy+dy*q.ux)/(spread*.58)
        radius2=u*u+v*v
        # A bright focal lobe and a much broader weak shoulder keep the edge
        # of each arterial pool connected without washing the whole street.
        power=.22*np.exp(-.5*radius2)+.78*np.exp(-1.85*radius2)
        if surface is not None:power*=surface[top:bottom,left:right]
        # Broad soft asphalt illumination with a brighter centre. All intensities
        # are expressed in display levels after the night ground exposure.
        tint=(66.,66.,60.) if q.led else (89.,57.,28.)
        power*=pool_gain(q.kind)
        band=rgb[top:bottom,left:right]
        for j in range(3):
            channel=band[...,j]
            channel[:]=np.rint(channel+(255.-channel)*power*(tint[j]/255.)).astype(np.uint8)


def deck_pools(model,x,y,sources):
    h,d,w=model.shape[:3];west=x-w/2;north=y-d/2
    selected=[q for q in sources if q.base_z and west-32<q.pool_x<west+w+32 and north-32<q.pool_y<north+d+32]
    if selected:
        for z in (8,9):
            if z<h:paint_pools(model[z,:,:,:3],west,north,selected,model[z,:,:,3]!=0)

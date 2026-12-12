"""Register the approved exterior models and moving Gardiner traffic in district metres."""
from dataclasses import dataclass
from functools import lru_cache
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from landmark_proofs import SITES, data

ROOT=Path(__file__).resolve().parent
ORIGIN=np.array((-79.38712005,43.64256515))
METRES=np.array((111319.49*math.cos(math.radians(43.643)),-111102.))
# North-up, equal-sided cut through the downtown and the waterfront.
BOARD_SIDE = 1200.0
BOARD_CENTRE = np.array((212., -46.))
OUTLINE = BOARD_CENTRE + BOARD_SIDE / 2 * np.array(
    [(-1, -1), (1, -1), (1, 1), (-1, 1)], dtype=float
)

def metric(coords): return (np.asarray(coords)-ORIGIN)*METRES

def inside(x,y):
    """Positive signed distance to the nearest edge of the convex site cut."""
    d=np.roll(OUTLINE,-1,axis=0)-OUTLINE
    return min((dx*(y-py)-dy*(x-px))/math.hypot(dx,dy) for (px,py),(dx,dy) in zip(OUTLINE,d))

@dataclass
class Object:
    key:str
    x:float
    y:float
    yaw:float
    unit:float
    volume:np.ndarray
    role:str
    z:float=0.

def front_coords(u,v):
    a=math.radians(-16.02)
    return u*math.cos(a)-v*math.sin(a),u*math.sin(a)+v*math.cos(a)

def stretch_axis(vol,axis,length):
    old=vol.shape[axis]
    indexes=np.minimum(old-1,np.floor((np.arange(length)+.5)*old/length).astype(int))
    return np.take(vol,indexes,axis=axis)

def registered_station(volume, ring):
    # Keep the headhouse registered to measured Front Street corners. Extend the
    # two historic shed ends independently of the central glass atrium and portico.
    unit=1.36; u0,v0=584.,-95.5
    mid=174//2; wide=264
    out=np.zeros((volume.shape[0],volume.shape[1],wide,4),np.uint8)
    margin=(wide-volume.shape[2])//2
    out[:,:,margin:margin+volume.shape[2]]=volume
    for x in range(wide):
        if margin<=x<wide-margin: continue
        sx=6+(x-margin-6)%48 if x<margin else 116+(x-margin-116)%48
        out[:,46:,x]=volume[:,46:,sx]
    # Replace the proof's compressed track bed with the real city track bed.
    out[:6,46:]=0
    # Clip the canopy to Union's outlet footprint where the corridor fans out.
    a=math.radians(-16.02); c,s=math.cos(a),math.sin(a)
    px=(c*ring[:,0]+s*ring[:,1]-u0)/unit + wide/2
    py=(-s*ring[:,0]+c*ring[:,1]-v0)/unit + volume.shape[1]/2
    m=Image.new('L',(wide,volume.shape[1]))
    ImageDraw.Draw(m).polygon(list(zip(px,py)),fill=255)
    mask=np.asarray(m)==0
    mask[:46]=False
    out[:,mask]=0
    return out,front_coords(u0,v0),unit

def landmarks():
    survey=json.loads((ROOT/'survey/landmarks.json').read_text())
    units={'tower':553.33/320,'stadium':1.5,'aquarium':1/1.15,'roundhouse':1/.82,
        'hotel':1.07,'mtcc_north':1.55,'mtcc_south':1.,'cbc':1/1.24,'concert':1/1.24}
    result=[]
    for s in SITES:
        vol,_=data(s)
        pts=metric(survey[s.key]['lonlat']); x,y=(pts.min(0)+pts.max(0))/2
        if s.key=='station':
            vol,(x,y),unit=registered_station(vol,pts)
        else:
            unit=units[s.key]
        if s.key=='tower':
            # Undo the width exaggeration used in the isolated approval sheet.
            vol=stretch_axis(stretch_axis(vol,1,43),2,43)
        if s.key=='hotel':
            vol=stretch_axis(vol,0,round(124/unit))
        if s.key=='roundhouse':
            pivot=metric((-79.38593755,43.6410692))
            x,y=pivot+(-13.415,25.0)
        result.append(Object(s.key,x,y,s.yaw,unit,vol,'landmark'))
    return result

@lru_cache(None)
def motorway():
    roads=json.loads((ROOT/'survey/streets.json').read_text())['features']
    paths={}
    for sign,end in ((1,' E'),(-1,' W')):
        parts=[metric(f['geometry']['coordinates']) for f in roads
             if f['properties']['FEATURE_CODE_DESC']=='Expressway'
             and f['properties']['LINEAR_NAME_FULL'].endswith(end)]
        parts.sort(key=lambda p:p[0,0])
        path=np.concatenate([parts[0]]+[p[1:] for p in parts[1:]])
        if sign<0: path=path[::-1]
        lens=np.hypot(*np.diff(path,axis=0).T)
        keep=np.r_[True,lens>.01]; path=path[keep]
        chain=np.r_[0,np.cumsum(np.hypot(*np.diff(path,axis=0).T))]
        paths[sign]=path,chain
    return paths

@lru_cache(None)
def vehicles():
    from vehicles import CARS,vehicle_model
    from grand_trucks import truck_volume
    cars={k:vehicle_model(k) for k in CARS}
    for k in ('moving-truck','tipper','mixer','farm-truck'): cars[k]=truck_volume(k)
    return cars

def road_traffic(seconds):
    names=('ivory','teal','moving-truck','coupe','wagon','mixer','taxi','delivery',
           'ivory','tipper','teal','farm-truck','coupe')
    for sign,(path,chain) in motorway().items():
        for lane,cycles in enumerate((1,1,1)):
            n=(18,14,11)[lane]
            for i in range(n):
                idx=(i*3+lane*7+(sign+1)*2)%len(names)
                name=names[idx]
                # Each route closes off the board; fixed per-car offsets preserve gaps.
                offset=((i+.18*math.sin(i*1.79+lane))/n+.13*lane+.071*sign)%1
                m=((offset+seconds*cycles/60)%1)*chain[-1]
                j=np.clip(np.searchsorted(chain,m,side='right')-1,0,len(path)-2)
                a,b=path[j:j+2]; direction=(b-a)/(chain[j+1]-chain[j])
                pos=a+direction*(m-chain[j])+np.array((-direction[1],direction[0]))*(lane-1)*3.25
                heading=math.degrees(math.atan2(-direction[0],direction[1]))
                yield name,*pos,heading,.128,9.15

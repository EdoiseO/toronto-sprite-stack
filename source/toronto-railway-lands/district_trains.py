"""Three Toronto passenger consists in native voxel art and OSM railway coordinates.

The railway movements are an illustrative 60-second repeating service pattern;
the public timetables and real dispatch operations are independent of this art.
Moving vehicles use nose +Y. In the district, east is +X and south is +Y.

The connected track ways are from the project's attributed survey/rail_detail.json
(© OpenStreetMap contributors). At the UP terminal the three cars berth beside
OSM platform 333175197 and stop_position 1141699707.

Fleet references:
 https://www.metrolinx.com/en/discover/the-differences-between-trains-light-rail-vehicles-and-subways
 https://assets.metrolinx.com/image/upload/v1663237290/Documents/Metrolinx/EPRChapter2_FINAL.pdf
 https://corpo.viarail.ca/en/projects-infrastructure/train-fleet/corridor-fleet
 https://corpo.viarail.ca/index.php/en/news/2021/new-fleet
"""
from dataclasses import dataclass
from functools import lru_cache
import json
import math
from pathlib import Path

import numpy as np

M_PER_VOXEL = .32
PERIOD = 60.0
ORIGIN = (-79.38712005,43.64256515)
LON_M = 111319.49 * math.cos(math.radians(43.643))
LAT_M = 111102.
SOURCES = (
    'https://www.metrolinx.com/en/discover/the-differences-between-trains-light-rail-vehicles-and-subways',
    'https://corpo.viarail.ca/en/projects-infrastructure/train-fleet/corridor-fleet',
)
DARK='25353d'; BOGIE='344550'; STEEL='748992'; ROOF='aab8b7'
IVORY='dce4d0'; LIME='8bbc57'; GREEN='447b55'; PINE='285d4e'
GOLD='f1bf49'; CHARCOAL='505d60'; GLASS='283f4f'; PALE='a0b8bc'
CAB_LIGHT='ffeba6'; MARKER='e06458'; WINDOW='f4d590'; DIM='bda575'
EMITTERS=tuple(tuple(bytes.fromhex(c)) for c in (CAB_LIGHT,MARKER,WINDOW))

def col(tone):
    return tuple(bytes.fromhex(tone))+(255,)

def box(v,x0,y0,z0,x1,y1,z1,tone):
    v[z0:z1,y0:y1,x0:x1] = col(tone)

def sides(v,y0,y1,z0,z1,tone,x=0):
    w=v.shape[2]
    for u in (x,w-x-1):
        box(v,u,y0,z0,u+1,y1,z1,tone)

def chassis(v):
    _,length,width,_=v.shape
    box(v,2,0,2,width-2,length,3,BOGIE)
    box(v,2,3,3,width-2,length-3,5,DARK)
    for cy in (12,length-13):
        box(v,1,cy-5,1,width-1,cy+5,3,BOGIE)
        for yy in (cy-3,cy+2):
            for x in (1,width-2):
                box(v,x,yy,0,x+1,yy+3,3,DARK)
                box(v,x,yy+1,1,x+1,yy+2,2,STEEL)

def roof_pack(v,ystart,yend,z):
    w=v.shape[2]
    box(v,2,ystart,z,w-2,yend,z+1,STEEL)
    for y in range(ystart+1,yend-1,3):
        box(v,3,y,z,w-3,y+1,z+1,CHARCOAL)

def cab(v,y,z,front,light):
    w=v.shape[2]
    for x in (1,w-3):
        box(v,x,y,z,x+2,y+1,z+1,light)
    if front:
        box(v,w//2-1,y,z+3,w//2+1,y+1,z+4,light)

def go_coach(cab_end=False):
    n,w,h=78,10,17
    v=np.zeros((h,n,w,4),np.uint8);chassis(v)
    box(v,1,1,3,w-1,n-1,15,IVORY)
    box(v,0,2,4,w,n-2,13,IVORY)
    box(v,2,2,15,w-2,n-2,16,ROOF)
    # The depressed centre well carries the accessible doors and the lower deck.
    for end in (2,n-13):
        box(v,0,end,4,w,end+11,13,GREEN)
        box(v,1,end,13,w-1,end+11,15,LIME)
    sides(v,12,n-12,4,6,GREEN)
    sides(v,12,n-12,10,11,LIME)
    for i,y in enumerate(range(14,n-16,6)):
        for z in (7,11):
            sides(v,y,y+4,z,z+2,GLASS)
            sides(v,y+1,y+4,z+1,z+2,WINDOW if (i+z)%4 else PALE)
    for y in (10,n-13):
        sides(v,y,y+4,4,10,PINE)
        sides(v,y+1,y+3,7,9,WINDOW)
    for end in (1,n-2):
        box(v,3,end,4,w-3,end+1,11,BOGIE)
    if cab_end:
        for z in range(7,16):
            inset=max(0,(z-6)//3)
            v[z,n-1-inset:]=0
            box(v,1,n-2-inset,z,w-1,n-1-inset,z+1,LIME if z<10 else PINE)
            if z in (10,11,12):
                box(v,2,n-2-inset,z,w-2,n-1-inset,z+1,GLASS)
                box(v,4,n-2-inset,z,5,n-1-inset,z+1,PALE)
        cab(v,n-2,6,False,CAB_LIGHT)
    return v

def go_loco():
    n,w,h=70,10,17
    v=np.zeros((h,n,w,4),np.uint8);chassis(v)
    box(v,1,2,4,w-1,n-1,13,GREEN)
    box(v,0,2,4,w,n-3,6,STEEL)
    box(v,1,3,9,w-1,n-9,14,IVORY)
    sides(v,5,n-12,6,9,LIME,1)
    for y in range(6,n-20,5):
        sides(v,y,y+3,10,13,BOGIE,1)
        sides(v,y,y+3,12,13,STEEL,1)
    box(v,2,2,14,w-2,n-10,15,ROOF)
    for y in (7,20,38):
        roof_pack(v,y,y+9,15)
    for z in range(6,16):
        front=n-1-max(0,(z-7)//2)
        box(v,0,n-18,z,w,front,z+1,LIME if z>=10 else GREEN)
        if 10<=z<=12:
            box(v,1,front-1,z,w-1,front,z+1,GLASS)
            sides(v,n-15,front-2,z,z+1,GLASS)
            box(v,4,front-1,z,5,front,z+1,STEEL)
    box(v,1,n-18,15,w-1,n-9,16,IVORY)
    cab(v,n-2,6,False,MARKER)
    return v

def passenger(kind,cab_end=None):
    up=kind=='up'; loco=kind=='via-locomotive'
    body,band,trim=(ROOF,'365e55','c7ad6b') if up else (CHARCOAL,'354147',GOLD)
    n=78 if up or not loco else 67
    w,h=10,15
    v=np.zeros((h,n,w,4),np.uint8);chassis(v)
    # Leave a real gangway break and draw the end coupling at the common pivot.
    box(v,0,2,4,w,n-2,11,body)
    box(v,1,1,11,w-1,n-1,13,body)
    box(v,2,2,13,w-2,n-2,14,ROOF if up else STEEL)
    for y in (1,n-2):
        box(v,3,y,5,w-3,y+1,11,DARK)
    sides(v,2,n-2,5,6,trim)
    sides(v,2,n-2,8,11,band)
    if loco:
        for y in range(5,n-18,4):
            sides(v,y,y+2,8,12,DARK)
        for y in (8,23): roof_pack(v,y,y+11,14)
        sides(v,4,n-18,5,7,GOLD)
    else:
        for i,y in enumerate(range(8,n-8,6)):
            sides(v,y,y+4,8,10,GLASS)
            sides(v,y,y+3,9,10,DIM if i%4==0 else WINDOW)
        for y in (4,n-8):
            sides(v,y,y+4,4,12,STEEL)
            sides(v,y+1,y+3,8,10,GLASS)
        for y in (12,n-21): roof_pack(v,y,y+8,14)
    if cab_end:
        paint='6d8765' if up else GOLD
        for z in range(4,14):
            inset=max(0,(z-6)//2)
            front=n-1-inset; v[z,front:]=0
            box(v,1,n-12,z,w-1,front,z+1,paint)
            if 9<=z<=11:
                box(v,1,front-1,z,w-1,front,z+1,GLASS)
                box(v,4,front-1,z,5,front,z+1,STEEL)
            if z<8:
                sides(v,n-13,front-1,z,z+1,paint)
        cab(v,n-2,6,False,CAB_LIGHT if cab_end=='lit' else MARKER)
    return v

@lru_cache(None)
def train_models():
    models={'go-locomotive':go_loco(),'go-coach':go_coach(),'go-cab':go_coach(True),
            'up-lit':passenger('up','lit'),'up-marker':passenger('up','marker'),
            'up-centre':passenger('up'),'via-locomotive':passenger('via-locomotive','lit'),
            'via-coach':passenger('via'),'via-cab':passenger('via','marker')}
    for v in models.values(): v.flags.writeable=False
    return models


# Ordered ways were joined at shared surveyed nodes; no lane changes are
# interpolated between nearby parallel track centre lines.
UP_IN=(317289829,765238171,116031099,765238172,40536219,1134960196,1232841062,1470426586,
       1232841058,765238165,765238151,98681593,660356047,765238150,27751045)
UP_OUT=(1550385008,35444393,1232841066,1233223080,1134960191,1134960182,765238159,
        98681584,127700762,765238148,98681603,98681582,765238145,127701042,98681767,765238150,27751045)
VIA=(1550385008,35444393,1232841066,1233223080,1134960191,1134960182,765238159,
     98681584,127700762,765238133,98681760,98681761,98681586,32022789,1294811989,1294811986,1134931394)
GO=(40536216,1232841055,1232841068,1233219036,1134960189,1134960184,765238161,
    98681602,98681587,98681585,98681594,98681608,27751069,32022791,765238137,
    1134931388,98681759,1294811993,1134931397)

@lru_cache(None)
def survey():
    path=Path(__file__).resolve().parent/'survey/rail_detail.json'
    out={}
    for feature in json.loads(path.read_text()):
        if feature['kind']!='track': continue
        pts=[((a-ORIGIN[0])*LON_M,-(b-ORIGIN[1])*LAT_M) for a,b in feature['lonlat']]
        out[feature['osm_way']]=pts if pts[0][0]<pts[-1][0] else list(reversed(pts))
    return out

@dataclass
class Track:
    s: np.ndarray
    pts: np.ndarray

    def at(self, distance):
        j=int(np.searchsorted(self.s,distance).clip(1,len(self.s)-1))
        span=(distance-self.s[j-1])/(self.s[j]-self.s[j-1])
        return self.pts[j-1]+span*(self.pts[j]-self.pts[j-1])

    def station(self,east):
        return float(np.interp(east,self.pts[:,0],self.s))

@lru_cache(None)
def track(ids):
    ways=survey()
    pts=list(ways[ids[0]])
    for way in ids[1:]:
        following=ways[way]
        shared=set(pts).intersection(following)
        if not shared: raise ValueError(f'Gap before OSM rail way {way}')
        j=max(shared,key=lambda p:p[0])
        pts=pts[:pts.index(j)+1]+following[following.index(j)+1:]
    points=np.array(pts)
    lengths=np.linalg.norm(np.diff(points,axis=0),axis=1)
    return Track(np.r_[0.,np.cumsum(lengths)], points)

def out_from_stop(elapsed, speed=16., ramp=9.):
    """Travel from a standing start, then run at cruise speed."""
    return speed*elapsed**2/(2*ramp) if elapsed<ramp else speed*(elapsed-ramp/2)

def through_offset(elapsed,dwell,speed):
    if elapsed<0: return -out_from_stop(-elapsed,speed)
    if elapsed<=dwell: return 0.
    return out_from_stop(elapsed-dwell,speed)

def car_poses(route,middle,cars):
    """Bodies span the axle chord, so their overhangs follow curves independently."""
    lengths=[train_models()[k].shape[1]*M_PER_VOXEL for k,sign in cars]
    gap=.42
    pos=middle-(sum(lengths)+gap*(len(cars)-1))/2
    for (key,sign),length in zip(cars,lengths):
        s=pos+length/2; half_bogie_spacing=length*.33
        back=route.at(s-half_bogie_spacing); front=route.at(s+half_bogie_spacing)
        x,y=(back+front)/2
        if -1220 < x < 1320:
            d=(front-back)*sign
            angle=math.degrees(math.atan2(-d[0],d[1]))%360
            yield (key,float(x),float(y),angle,M_PER_VOXEL)
        pos+=length+gap

# Car order is always west to east. The GO driving cab leads eastward while
# the west locomotive pushes. The westbound VIA uses its Charger at the front.
GO_CARS=(('go-locomotive',-1),*(('go-coach',1),)*5,('go-cab',1))
VIA_CARS=(('via-locomotive',-1),*(('via-coach',1),)*4,('via-cab',1))
UP_DWELL=8.
GO_ARRIVE=37.
VIA_ARRIVE=36.
UP_ARRIVE=18.

def train_poses(seconds):
    """Yield visible-area (key,east_m,south_m,yaw,metres_per_voxel), railhead z=0."""
    t=seconds%PERIOD
    go=track(GO);via=track(VIA)
    for k in range(-3,4):
        cycle=t+k*PERIOD
        # Project rail movements from the station outward; identical consists on
        # the previous/next path make t=60 continuous without a visible reset.
        for route,station_x,elapsed,wdir,dwell,speed,consist in (
            (go,553.,cycle-GO_ARRIVE,1,8.,16.,GO_CARS),
            (via,531.,cycle-VIA_ARRIVE,-1,6.,17.,VIA_CARS)):
            mid=route.station(station_x)+wdir*through_offset(elapsed,dwell,speed)
            if -1370<route.at(mid)[0]<1490: yield from car_poses(route,mid,consist)
        age=cycle-UP_ARRIVE
        departing=age>UP_DWELL
        route=track(UP_OUT if departing else UP_IN)
        time_to_platform=-age if age<0 else max(0.,age-UP_DWELL)
        middle=route.station(302.)-out_from_stop(time_to_platform,18.,11.)
        if route.at(middle)[0]>-1290:
            west_lamp='up-lit' if age>=UP_DWELL/2 else 'up-marker'
            east_lamp='up-marker' if west_lamp=='up-lit' else 'up-lit'
            yield from car_poses(route,middle,((west_lamp,-1),('up-centre',1),(east_lamp,1)))

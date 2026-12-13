"""Night street and expressway traffic on surveyed, directed Toronto roads.

The eight street circuits were traced through OSM's motorcar-connected road
ways, checking one-way tags and mapped node turn restrictions. Way identifiers
and mapped signals are preserved in survey/night_drives.json. The Gardiner uses
the City roadway centreline from the same survey as the elevated road deck.
Traffic volume and timing are arranged for a continuously repeating minute.
"""
from functools import lru_cache
import json
import math
from pathlib import Path

import numpy as np

SURVEY = Path(__file__).resolve().parent / 'survey'

# A lap lasts an integer number of minutes. Repeated groups have the same
# vehicle types, so no visible car or its lights teleport at the edit point.
STREETS = (
    ('West quay', 180, 2, ('taxi','teal','delivery','ivory','coupe')),
    ('East quay', 120, 19, ('teal','wagon','taxi','delivery','ivory')),
    ('Fort York', 120, 31, ('wagon','coupe','teal','delivery')),
    ('Ballpark west', 60, 12, ('moving-truck','taxi','teal','ivory','coupe')),
    ('Front Street west', 120, 43, ('ivory','taxi','coupe','delivery','teal')),
    ('Financial District', 180, 26, ('taxi','ivory','wagon','teal','delivery')),
    ('St Lawrence', 120, 8, ('delivery','teal','taxi','coupe')),
    ('Music Garden waterfront', 180, 49, ('teal','ivory','wagon','taxi')),
)

# Cars behind each existing lead. Leave the shorter gaps in each circuit
# open so that the tail of one queue clears the next group on tight turns.
FOLLOWERS = {
    'West quay': (1,0,1,1,0), 'East quay': (1,1,0,1,0),
    'Fort York': (0,1,0,1), 'Ballpark west': (1,2,0,2,2),
    'Front Street west': (0,1,0,1,1), 'Financial District': (1,0,0,1,0),
    'St Lawrence': (1,0,1,1), 'Music Garden waterfront': (1,2,0,1),
}
CARS = ('ivory','coupe','taxi','teal','wagon')


def _road_sample(raw):
    # Each fillet sits inside its intersection. Preserve the right-hand lane
    # on two-way streets, and the mapped carriageway axis on divided roads.
    pts=[]; offsets=[]; signals=[]
    for i,p in enumerate(raw):
        previous=raw[i-1]; following=raw[(i+1)%len(raw)]
        a=p[:2]-previous[:2];b=following[:2]-p[:2]
        la,lb=np.linalg.norm(a),np.linalg.norm(b)
        if min(la,lb)<.05: continue
        a/=la;b/=lb
        angle=math.acos(np.clip(a@b,-1,1))
        cut=min(9.*math.tan(angle/2),.45*la,.45*lb)
        if p[3]: signals.append(p[:2])
        if cut>.22:
            start=p[:2]-a*cut;end=p[:2]+b*cut
            for t in np.linspace(0,1,11):
                pts.append(start*(1-t)**2+2*p[:2]*t*(1-t)+end*t*t)
                offsets.append(previous[2]*(1-t)+p[2]*t)
        else:
            pts.append(p[:2]);offsets.append(p[2])
    pts=np.array(pts+[pts[0]]);offsets=np.r_[offsets,offsets[0]]
    chain=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    count=math.ceil(chain[-1]/.7)
    stations=np.arange(count)*chain[-1]/count
    centre=np.stack([np.interp(stations,chain,pts[:,axis]) for axis in (0,1)],axis=1)
    # Neighbouring survey nodes can be closer together than the lane
    # offset. A pointwise normal then doubles back inside a tight turn.
    # Average the two approaches over a wheelbase on each side and fair
    # the resulting lane, wrapping both operations through the lap seam.
    stride=chain[-1]/count
    span=max(1,round(9./stride))
    tan=np.roll(centre,-span,axis=0)-np.roll(centre,span,axis=0)
    tan/=np.linalg.norm(tan,axis=1)[:,None]
    centre+=np.stack((-tan[:,1],tan[:,0]),axis=1)*np.interp(stations,chain,offsets)[:,None]
    span=math.ceil(12./stride)
    weights=np.exp(-.5*(np.arange(-span,span+1)*stride/4.)**2)
    lane=np.column_stack([np.convolve(np.pad(axis,span,mode='wrap'),weights/weights.sum(),'valid')
                          for axis in centre.T])
    return lane,np.asarray(signals)


def _travel_cost(pts, speed, gaps):
    """Driving distance weighted by the tightest bend under the group.

    A trailing car reaches the bend after the leader. Limit the speed for
    both so nobody whips around the corner as the leader pulls away.
    """
    segment=np.roll(pts,-1,axis=0)-pts
    step=np.linalg.norm(segment,axis=1)
    station=np.r_[0.,np.cumsum(step[:-1])]
    direction=segment/step[:,None]
    last=np.roll(direction,1,axis=0)
    bend=np.arccos(np.clip((last*direction).sum(axis=1),-1,1))
    curvature=bend/((step+np.roll(step,1))*.5)
    limit=np.maximum.reduce([np.interp(station-gap,station,curvature,period=step.sum())
                             for gap in gaps])
    return step*(1.+speed*.92*limit)


def _driving_clock(raw, lap, gaps):
    pts,signals=_road_sample(raw)
    cost=_travel_cost(pts,7.,gaps)
    # Two short timed holds, located ahead of surveyed signals where present.
    stops=[]
    if len(signals):
        candidates=np.array([np.argmin(np.linalg.norm(pts-p,axis=1)) for p in signals])
        stops=[(candidates[0]-12)%len(pts)]
        if len(candidates)>1:
            mid=(candidates[0]+len(pts)//2)%len(pts)
            distance=np.abs((candidates-mid+len(pts)//2)%len(pts)-len(pts)//2)
            nxt=(candidates[np.argmin(distance)]-12)%len(pts)
            if min((nxt-stops[0])%len(pts),(stops[0]-nxt)%len(pts))>75:stops.append(nxt)
    for stop in stops:
        gap=np.minimum((np.arange(len(pts))-stop)%len(pts),(stop-np.arange(len(pts)))%len(pts))
        cost*=1+3.1*np.exp(-gap/9.)
    cost*= (lap-2.8*len(stops))/cost.sum()
    tick=[0.];index=[0]
    for i,c in enumerate(cost):
        if i in stops:
            tick.append(tick[-1]+2.8);index.append(i)
        tick.append(tick[-1]+c);index.append((i+1)%len(pts))
    # Sample the tyre chord so the heading remains defined during a signal hold.
    direction=np.roll(pts,-2,axis=0)-np.roll(pts,2,axis=0)
    tangent=direction/np.linalg.norm(direction,axis=1)[:,None]
    return np.asarray(tick),pts[index],tangent[index]


@lru_cache(maxsize=1)
def _circuits():
    routes=json.loads((SURVEY/'night_drives.json').read_text())['drives'];out=[]
    for name,lap,phase,keys in STREETS:
        number=len(keys);gaps=np.arange(number)*60/number
        gaps+=1.05*np.sin(np.arange(number)*2.3+phase)
        # A short reaction delay stretches groups as the lead accelerates.
        # Use distance along the lane for stopped spacing, even around bends.
        times=[]; spacing=[]; fleet=[]
        for i,(key,count) in enumerate(zip(keys,FOLLOWERS[name])):
            for j in range(count+1):
                times.append(phase+gaps[i]-.95*j)
                spacing.append(7.6*j + (2 if j and key=='moving-truck' else 0))
                fleet.append(key if not j else CARS[(phase+2*i+j)%len(CARS)])
        clock,p,tan=_driving_clock(np.asarray(routes[name]['points']),lap,sorted(set(spacing)))
        offsets=(np.arange(lap//60)[:,None]*60+times).ravel()
        chain=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        out.append((clock,p,tan,lap,offsets,fleet*(lap//60),chain,np.tile(spacing,lap//60)))
    return out


def night_traffic(seconds, *, brakes=False):
    """Surface cars, optionally including each driver's stop lamp state."""
    for clock,pts,directions,lap,offset,keys,chain,gaps in _circuits():
        time=(seconds%60+offset)%lap
        current=np.interp(time,clock,chain)
        station=(current-gaps)%chain[-1]
        future=np.interp((time+.4)%lap,clock,chain)
        stopped=(future-current)%chain[-1] < 1.15
        pos=np.stack([np.interp(station,chain,pts[:,i]) for i in (0,1)],axis=1)
        dx=np.interp(station,chain,directions[:,0]);dy=np.interp(station,chain,directions[:,1])
        yaw=np.degrees(np.arctan2(-dx,dy))%360
        for k,(x,y),angle,stop in zip(keys,pos,yaw,stopped):
            car=(k,x,y,angle,.128,.08)
            yield car+(stop,) if brakes else car


@lru_cache(maxsize=1)
def _expressway():
    roads=json.loads((SURVEY/'waterfront.json').read_text())['roads']
    result=[]
    for suffix in ('E','W'):
        segments=[np.array(points,float) for name,kind,points in roads
                  if kind=='Expressway' and name=='F G Gardiner Xy '+suffix]
        for i,part in enumerate(segments):
            if part[0,0]>part[-1,0]:segments[i]=part[::-1]
        segments.sort(key=lambda q:q[0,0]);points=[segments[0]]
        for part in segments[1:]:
            if np.linalg.norm(points[-1][-1]-part[0])>4:
                raise ValueError('Discontinuity in the Gardiner carriageway survey')
            points.append(part[1:])
        path=np.concatenate(points)
        if suffix=='W':path=path[::-1]
        distance=np.linalg.norm(np.diff(path,axis=0),axis=1);path=path[np.r_[True,distance>.01]]
        chain=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))];result.append((path,chain))
    return result


HW_TYPES=('ivory','teal','moving-truck','coupe','wagon','mixer','taxi','delivery',
          'ivory','tipper','teal','farm-truck','coupe')


def _eastbound(age, speed, lane):
    """Eastbound stop-and-go wave beside Rogers Centre, in surveyed metres."""
    # Cars enter a little before x=-260. Their release travels backwards
    # through the queue because each driver's cycle exceeds the headway.
    # Different gaps, hold lengths and merge positions offset the lanes.
    # Each line advances about two car lengths, then stops again.
    start,step,count,cycle,hold=(
        (2902.,10.65,17,4.10,.90),
        (2915.,11.40,16,4.44,1.05),
        (2922.,10.25,18,4.55,1.20),
    )[lane]
    ramp=7.
    duration=count*cycle
    steps=np.floor(age/cycle)
    phase=(age-steps*cycle)/(cycle-hold)
    a=np.clip(phase,0.,1.)
    queue=start+step*(steps+a*a*(3.-2.*a))
    # Distance from a standstill with constant acceleration up to cruise.
    def run(t):
        return speed*(np.minimum(t,ramp)**2/(2*ramp)+np.maximum(t-ramp,0.))
    station=np.where(age<0,start-run(-age),
                     np.where(age>=duration,start+count*step+run(age-duration),queue))
    stop=((age<0)&(age>=-ramp)) | ((age>=0)&(age<duration)&(phase>=.5))
    return station, stop


def night_motorway(seconds, *, brakes=False, slots=False):
    """Three lanes in each direction. Westbound traffic remains free-flowing."""
    for side,(path,chain) in enumerate(_expressway()):
        lanes=((1160,16),(1190,15),(1280,14)) if side==0 else ((1160,26),(1190,21),(1280,17))
        for lane,(period,stride) in enumerate(lanes):
            speed=period/60.
            groups=math.ceil(chain[-1]/period)+1
            number=np.arange(-groups*stride,groups*stride)
            slot=number%stride
            if side==0:
                age=seconds%60+number*(60./stride)+lane*1.4
                station,stop=_eastbound(age,speed,lane)
                fleet=CARS
            else:
                station=((number+.19*np.sin(slot*1.81+lane))/stride)*period
                station+=(seconds%60)*speed+period*(lane*.137+side*.064)
                stop=np.zeros(len(station),bool)
                # Keep the wider trucks in one lane on the free-flowing side.
                fleet=HW_TYPES if lane==1 else CARS
            keep=(station>0)&(station<chain[-1])
            station=station[keep];slot=slot[keep];stop=stop[keep]
            # Sample a chord across surveyed bends to keep lane offsets and
            # headlights continuous as each vehicle crosses a survey node.
            def centre(s):
                return np.column_stack([np.interp(s,chain,p) for p in path.T])
            tangent=centre(station+12)-centre(station-12)
            tangent/=np.linalg.norm(tangent,axis=1)[:,None]
            pos=centre(station)
            pos+=np.stack((-tangent[:,1],tangent[:,0]),axis=1)*(lane-1)*3.24
            yaw=np.degrees(np.arctan2(-tangent[:,0],tangent[:,1]))%360
            for i,(x,y),angle,light in zip(slot,pos,yaw,stop):
                key=fleet[(i*3+lane*7+side*4)%len(fleet)]
                car=(key,x,y,angle,.128,9.15)
                if slots:
                    # Stable identity even as vehicles enter / leave the camera.
                    yield car+(light,side,lane,int(i),stride)
                else:
                    yield car+(light,) if brakes else car

"""Surface traffic in the Toronto diorama, on a closed four-street circuit.

The fronts of the cars face the direction of travel. Signal holds represent an
art-directed evening cycle; street geometry is the City's actual road survey.
"""
from functools import lru_cache
import heapq
import json
import math
from pathlib import Path
import numpy as np

from district_sites import metric


def _leg(graph,start,finish):
    queue=[(0.,start,())]
    seen=set()
    while queue:
        travelled,node,prior=heapq.heappop(queue)
        if node in seen: continue
        seen.add(node)
        if node==finish: return [*prior,node]
        for nxt in graph[node]:
            if nxt not in seen:
                heapq.heappush(queue,(travelled+math.dist(node,nxt),nxt,prior+(node,)))
    raise ValueError('Road data no longer connects the selected intersections')

def _network():
    streets=('Simcoe St','Front St W','Bay St','Wellington St W')
    graph={name:{} for name in (*streets,'York St')}
    data=Path(__file__).resolve().parent/'survey/streets.json'
    for f in json.loads(data.read_text())['features']:
        name=f['properties']['LINEAR_NAME_FULL']
        if name not in graph: continue
        pts=np.round(metric(f['geometry']['coordinates']),3)
        for a,b in zip(pts,pts[1:]):
            a,b=tuple(a),tuple(b)
            if a==b: continue
            graph[name].setdefault(a,set()).add(b)
            graph[name].setdefault(b,set()).add(a)
    def intersection(a,b):
        nodes=set(graph[a])&set(graph[b])
        if len(nodes)!=1: raise ValueError(f'Ambiguous crossing of {a} and {b}')
        return next(iter(nodes))
    corners=[intersection(streets[i-1],n) for i,n in enumerate(streets)]
    centre=[]
    for i,name in enumerate(streets):
        centre.extend(_leg(graph[name],corners[i],corners[(i+1)%4])[:-1])
    # At York, taxis approach the hotel and station on Front Street West.
    return np.asarray(centre),[corners[1],intersection('Front St W','York St'),corners[3],corners[0]]

@lru_cache(None)
def _road():
    raw,intersections=_network()
    # Tangent-continuous quadratic fillets about actual intersection centres.
    # On long near-straight segments the surveyed polyline remains untouched.
    turn=[]
    for i,p in enumerate(raw):
        a=p-raw[i-1]; b=raw[(i+1)%len(raw)]-p
        la,lb=np.linalg.norm(a),np.linalg.norm(b)
        a=a/la;b=b/lb
        angle=math.acos(np.clip(np.dot(a,b),-1,1))
        if angle<.22:
            turn.append(p);continue
        cut=min(12*math.tan(angle/2),la*.43,lb*.43)
        start=p-a*cut; end=p+b*cut
        for t in np.linspace(0,1,15):
            turn.append(start*(1-t)**2+p*2*(1-t)*t+end*t*t)
    turn=np.asarray(turn+[turn[0]])
    distances=np.r_[0,np.cumsum(np.linalg.norm(np.diff(turn,axis=0),axis=1))]
    samples=np.linspace(0,distances[-1],math.ceil(distances[-1]/.6),endpoint=False)
    centre=np.column_stack([np.interp(samples,distances,turn[:,axis]) for axis in (0,1)])
    tangents=np.roll(centre,-1,axis=0)-np.roll(centre,1,axis=0)
    tangents/=np.linalg.norm(tangents,axis=1)[:,None]
    # A right-hand near-centre travel lane in east/south coordinates.
    lane=centre+np.column_stack((-tangents[:,1],tangents[:,0]))*2.05
    pts=np.vstack([lane,lane[0]])
    chain=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    L=chain[-1]
    stops=sorted((chain[np.argmin(np.linalg.norm(centre-p,axis=1))]-11)%L for p in intersections)
    return pts,chain,np.array(stops)

LAP=180.
DWELL=6.
RAMP=3.5

@lru_cache(None)
def _timing():
    _,chain,stops=_road()
    L=chain[-1]
    next_s=np.r_[stops[1:],stops[0]+L]
    lengths=next_s-stops
    speed=L/(LAP-len(stops)*(DWELL+RAMP))
    durations=DWELL+lengths/speed+RAMP
    return stops,lengths,speed,np.r_[0,np.cumsum(durations)]

def _position(time):
    stops,lengths,speed,clock=_timing()
    tick=time%LAP
    i=min(len(stops)-1,max(0,np.searchsorted(clock,tick,side='right')-1))
    active=tick-clock[i]-DWELL
    if active<=0: return stops[i]
    rolling=clock[i+1]-clock[i]-DWELL
    if active<RAMP:
        dist=.5*speed*active**2/RAMP
    elif active>rolling-RAMP:
        dist=lengths[i]-.5*speed*(rolling-active)**2/RAMP
    else:
        dist=speed*(active-.5*RAMP)
    return stops[i]+dist

def _point(s):
    pts,chain,_=_road()
    s%=chain[-1]
    i=min(len(pts)-2,np.searchsorted(chain,s,side='right')-1)
    along=(s-chain[i])/(chain[i+1]-chain[i])
    return pts[i]+(pts[i+1]-pts[i])*along

def street_poses(seconds):
    """Yield (vehicle key, east, south, clockwise map yaw, m/voxel, base z)."""
    # Three staggered groups travel a full three-minute lap. The scene at
    # 60 seconds is exactly the opening state without a visible road portal.
    for platoon in range(3):
        t=(seconds%60)+platoon*60+21
        for key,lag,queue_gap in (('taxi',0.,0.),('ivory',1.5,7.1),
                                  ('delivery',3.0,14.7),('teal',4.9,23.1)):
            s=_position(t-lag)-queue_gap
            position=_point(s)
            tangent=_point(s+1.1)-_point(s-1.1)
            heading=math.degrees(math.atan2(-tangent[0],tangent[1]))%360
            yield key,*map(float,position),heading,.128,.05

if __name__=='__main__':
    _,chain,stations=_road()
    print(f'{chain[-1]:.0f} m, four stops, {len(list(street_poses(0)))} vehicles')

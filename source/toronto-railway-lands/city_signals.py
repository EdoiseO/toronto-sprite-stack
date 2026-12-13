"""Downtown avenue traffic and synchronized, depth-tested signal lamps.

The local City of Toronto centrelines in survey/waterfront.json supply the
curves and junctions. Lanes, signal timings and car counts are illustrative.
"""
from functools import lru_cache
import json
import math
from pathlib import Path
import numpy as np

from district_streets import _leg
from night_traffic import _road_sample, _travel_cost

UNIV = 'University Ave'
BEV = 'Beverley St'
DUNDAS = 'Dundas St W'
ARMOURY = 'Armoury St'
QUEEN = 'Queen St W'
COLLEGE = 'College St'
# Pairs of crossing streets. The first street gets green at this second
# and again 30 seconds later; its cross street follows half a cycle later.
LIGHTS = (
    (BEV, DUNDAS, 8.),
    (UNIV, DUNDAS, 11.),
    (UNIV, ARMOURY, 19.),
    (UNIV, QUEEN, 14.),
    ('McCaul St', DUNDAS, 2.),
    ('Spadina Ave', DUNDAS, 5.),
    ('Chestnut St', DUNDAS, 7.),
)
ROUTES = (
    ((UNIV, QUEEN, BEV, COLLEGE), 3.0, 4),
    (('Spadina Ave', DUNDAS, 'Bay St', COLLEGE), 5.45, 4),
    ((ARMOURY, 'Chestnut St', DUNDAS, UNIV), 2.05, 2),
)
# Stagger the shared approaches on College, Dundas and University.
# Each pair is the lead driver's delay after green in the two directions.
RELEASE = ((0., .5), (0., 4.75), (4.75, 4.25))
FLEET = ('ivory', 'taxi', 'teal', 'coupe', 'wagon', 'ivory', 'delivery')


@lru_cache(maxsize=1)
def _streets():
    paths = json.loads((Path(__file__).parent/'survey/waterfront.json').read_text())['roads']
    graph = {n: {} for route,_,_ in ROUTES for n in route}
    graph['McCaul St'] = {}
    for name, kind, path in paths:
        if name not in graph or kind not in ('Major Arterial','Minor Arterial','Collector'):
            continue
        for a,b in zip(path,path[1:]):
            a,b = tuple(a),tuple(b)
            if a == b: continue
            graph[name].setdefault(a,set()).add(b)
            graph[name].setdefault(b,set()).add(a)
    def junction(a,b):
        hit = set(graph[a]).intersection(graph[b])
        if len(hit)!=1:
            raise ValueError(f'Missing or ambiguous junction at {a} and {b}')
        return next(iter(hit))

    lamps, stops = [], {}
    for a,b,phase in LIGHTS:
        node = junction(a,b)
        for axis, street in enumerate((a,b)):
            start = (phase+axis*15)%30
            stops[street,node] = start
            # The signal housing hangs across the carriageway opposite
            # each approach. T junctions get only one lantern on the stem.
            for neighbour in sorted(graph[street][node]):
                d = np.subtract(node,neighbour)
                dx,dy = d/np.linalg.norm(d)
                x,y = node
                lamps.append((x+dx*8-dy*4,y+dy*8+dx*4,start,dx,dy))

    routes = []
    for index,(roads,spacing,count) in enumerate(ROUTES):
        for reverse in (False,True):
            names = roads[::-1] if reverse else roads
            corners = [junction(n,names[i-1]) for i,n in enumerate(names)]
            path, holds = [], []
            for i, name in enumerate(names):
                part = _leg(graph[name],corners[i],corners[(i+1)%len(names)])
                offset = 5.15 if index == 0 and name == UNIV else spacing
                # The lane offset belongs to the outgoing segment. Signals
                # belong to the approach at the other end of that segment.
                for origin,p in zip(part,part[1:]):
                    path.append((*origin,offset,0))
                    if (name,p) in stops:
                        holds.append((p,stops[name,p]))
            centre,_ = _road_sample(np.asarray(path,float))
            points = np.vstack((centre,centre[0]))
            chain = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
            length = chain[-1]
            # Keep the lead car a few metres short of each crosswalk.
            signals = sorted(((chain[np.argmin(np.linalg.norm(centre-p,axis=1))]-13.)%length,
                              phase) for p,phase in holds)
            legs = []
            elapsed = 0.
            for i,(position,phase) in enumerate(signals):
                nxt,then = signals[(i+1)%len(signals)]
                distance = (nxt-position)%length
                duration = (then-phase)%30
                while duration < distance/15.5 + 4.5: duration+=30
                # Three seconds of acceleration and three of braking.
                rolling = max(duration-12.,min(duration-1.5,distance/11.+3.))
                legs.append((elapsed,position,distance,rolling))
                elapsed += duration
            # Each wave runs for an integer number of signal cycles.
            # A small reaction lag stretches moving traffic, closing the
            # gap while waiting for green without overlapping bumpers.
            waves = np.arange(0,elapsed,30)
            slots = np.arange(count)
            phase = signals[0][1]
            schedule = (waves[:,None]-phase-.58*slots-RELEASE[index][reverse]).ravel()
            follow = np.tile(7.8*slots,len(waves))
            cars = [FLEET[(j*3+index+int(reverse)*2)%len(FLEET)] for j in slots]*len(waves)
            cost=np.r_[0.,np.cumsum(_travel_cost(centre,13.,7.8*slots))]
            # Convert leg ends to a clock that accounts for bends. Include
            # a full lap at the wrap, then return to physical metres for gaps.
            for i,(start,base,dist,duration) in enumerate(legs):
                at=np.interp(base,chain,cost)
                end=np.interp((base+dist)%length,chain,cost)
                legs[i]=(start,at,(end-at)%cost[-1],duration)
            routes.append((points,chain,cost,np.array(legs).T,elapsed,schedule,follow,cars))
    return routes,np.array(lamps)


def _moving(scene,t):
    ident = 31000
    for pts,chain,cost,legs,period,offset,gap,cars in _streets()[0]:
        time = (t%60+offset)%period
        ii = np.searchsorted(legs[0],time,side='right')-1
        start,base,length,moving = legs[:,ii]
        u = np.minimum(time-start,moving)
        ramp = 3.
        travel = np.where(u<ramp,.5*u*u/ramp,
                          np.where(u>moving-ramp,moving-ramp-.5*(moving-u)**2/ramp,u-ramp/2))
        distance = (base+travel*length/(moving-ramp))%cost[-1]
        station = np.interp(distance,cost,chain)-gap
        def at(s):
            return np.column_stack([np.interp(s%chain[-1],chain,axis) for axis in pts.T])
        tangent = at(station+1.5)-at(station-1.5)
        yaw = np.degrees(np.arctan2(-tangent[:,0],tangent[:,1]))%360
        for key,(x,y),a,braking in zip(cars,at(station),yaw,u>moving-ramp):
            if braking:scene.braking.add(ident)
            yield key,x,y,a,.128,scene.keys[key],'road',.08,ident
            ident += 1


def install(scene):
    """Extend the existing road and rail actors, preserving the shared clock."""
    if getattr(scene,'downtown_signals',False):return
    scene.downtown_signals = True
    original = scene.actors
    def actors(t):
        yield from original(t)
        yield from _moving(scene,t)
    scene.actors = actors


def draw(scene,cam,rgb,glow,depth,t):
    """Tiny green, amber and ruby lenses plus their light on the road."""
    h,w = depth.shape
    for x,y,start,dx,dy in _streets()[1]:
        elapsed = (t-start)%30.
        colour = (66,255,182) if elapsed<11.7 else ((255,177,42) if elapsed<14. else (255,50,35))
        z = 5.8 if elapsed<11.7 else (6.4 if elapsed<14. else 7.)
        sx,sy = cam.at(x,y,z)
        if not (-5<sx<w+5 and -8<sy<h+5):continue
        ink = np.array(colour)
        radius = np.clip(cam.zoom*1.30,1.,2.35)
        for i in range(max(0,int(sy-radius)),min(h,int(sy+radius)+1)):
            for j in range(max(0,int(sx-radius)),min(w,int(sx+radius)+1)):
                if depth[i,j]>z*cam.zoom+.1:continue
                cover = min(1.,radius+.55-math.hypot(j+.5-sx,i+.5-sy))
                if cover<=0:continue
                rgb[i,j] = rgb[i,j]*(1-cover)+ink*cover
                glow[i,j] = np.maximum(glow[i,j],ink*cover)
        # A dim elongated reflection at the stop line, clipped by cars,
        # façades and the shared depth buffer.
        px,py = cam.at(x-16*dx,y-16*dy)
        r = min(11,math.ceil(4*cam.zoom))
        if not (r<px<w-r and r<py<h-r):continue
        j,i = int(px),int(py)
        region = (slice(i-r,i+r+1),slice(j-r,j+r+1))
        yy,xx = np.ogrid[i-r:i+r+1,j-r:j+r+1]
        a,b = cam.c*dx-cam.s*dy,cam.s*dx+cam.c*dy
        ax,ay = (xx+.5-px)/cam.zoom,(yy+.5-py)/(cam.zoom*cam.squash)
        light = .24*np.exp(-((ax*a+ay*b)/2.9)**2-((ay*a-ax*b)/1.5)**2)
        light[depth[region]>.12] = 0.
        rgb[region] = np.minimum(255,rgb[region]+ink*light[...,None])

"""North-of-Front Street window bays for the midnight district.

The district uses the same two-metre survey grid on both sides of Front.
Older four-metre bakes can still be inspected with subdivided window bays.
Only the exposed walls of the two-metre grid receive new windows.
"""
import zlib
import numpy as np
from midnight_lighting import _hash


# Tenancy, glazing tint and roofline. The offsets are tied to the buildings,
# so the different towers retain their identity from every angle.
CROWNS = {
    'City tower 458232': (135, 194, 223),
    'City tower 458236': (252, 185, 117),
    'City tower 458176': (192, 222, 236),
    'City tower 461002': (167, 222, 225),
    'City tower 461583': (242, 180, 118),
    'City tower 458169': (255, 216, 168),
    'City tower 458190': (125, 190, 214),
    'City tower 460936': (160, 209, 214),
}


def _relight(old, name, unit):
    seed = zlib.crc32(name.encode())
    tower = name.startswith('City tower') or len(old)*unit >= 60
    vol = old.copy() if unit == 2 else old.repeat(2, 0).repeat(2, 1).repeat(2, 2)
    h = len(vol)
    solid = vol[..., 3] > 0
    height = np.where(solid.any(axis=0), h-np.argmax(solid[::-1], axis=0), 0)
    floor = np.arange(h)[:, None, None]
    p = np.pad(height, 1)
    west,east = p[1:-1,:-2],p[1:-1,2:]
    north,south = p[:-2,1:-1],p[2:,1:-1]
    low = np.minimum.reduce((west,east,north,south))
    z,y,x = np.where(solid & (floor >= np.minimum(low, height-1)))
    if not len(z):
        return vol
    roof = z == height[y,x]-1
    top = height[y,x]
    rim = roof & (z>low[y,x])
    corner = (np.minimum(west,east)[y,x]<=z)&(np.minimum(south,north)[y,x]<=z)
    prev = vol[z,y,x]
    lit = prev[:,3]==254
    # Individual parcels catch more or less sky. A light-facing parapet and
    # a narrow cap along the far side preserve the shapes of short terraces.
    sun = (east[y,x]<z)|(north[y,x]<z)
    bright = np.where(sun,1.,.45)
    shift = ((top//2+seed)%5)/4.
    color = prev[:,:3].astype(float)
    color[lit] = (23,35,54)
    # Steel, concrete and glass reflect different amounts of moonlight.
    skylight = ((9,12,15),(6,11,15),(11,10,12),(7,10,14))
    roof_tone = np.array(skylight[seed%4])*(.2+shift[:,None])
    color[roof] += roof_tone[roof]*.52
    color[rim] += np.array([6,9,12])*bright[rim,None]
    # Air intakes sit just inside the parapet. Their raised northern edge
    # catches sky and the opposing edge leaves one row of dark slots.
    u = (x+seed%11)%17
    v = (y+seed%7)%16
    vent = roof & ~rim & (top>=6) & (u<5) & (v<4)
    color[vent] *= .75
    color[vent & (u>0) & (v<3)] += (8,13,15)
    color[vent & (u>0) & (v==0)] += (14,17,22)
    color[vent & (u==2) & (v<3)] -= (6,10,12)
    wall = ~roof
    face = np.where((east[y,x]<=z)|(north[y,x]<=z),1.,.3)
    color[wall] += face[wall,None]*np.array([3,5,7])
    # Windows are separated by a spandrel course and a narrow metal pier.
    along = np.where((east[y,x]<=z)|(west[y,x]<=z),y,x)
    span = (2,3,3,4,3,2,4)[seed%7] if tower else 3
    slot = (along+seed)%span
    window = wall & ~corner & (z%2==1) & (slot!=0)
    floor_index = z//2
    group = x//5 + 179*(y//5)
    source = _hash(group,floor_index,seed)
    tint = _hash(group, floor_index//2,seed^72841)
    suite = _hash(floor_index,x//24+137*(y//26),seed^12825)
    is_office = tower and seed%3!=0
    if is_office:
        chance = (.08+.012*(seed%5))+.54*(suite<.16)
    elif tower:
        chance = .18+.17*(suite<.21)
    else:
        chance = .14+.21*(suite<.17)
    chance = np.where(z<3,.31,chance)
    # Revive existing lit rooms at their original locations, with the finer
    # mullion pattern. Recessed unlit panes have a cooler reflection.
    occupied = window & ((source<chance)|lit)
    color[wall & ~window] *= .94
    color[window] += np.array([3,6,11])
    glass = np.array([[119,151,180],[145,189,200],[212,233,233],
                      [233,182,121],[255,221,164],[248,225,187]])
    cool = (tint < ((.25+.10*(seed%6)) if is_office else .24))
    t = _hash(group,floor_index,seed^177159)
    idx = ((t*2.999).astype(int)+3*(~cool))
    energy = (.63+.37*_hash(group,floor_index,seed^2017))*(.84 if not tower else 1.)
    energy[lit] = np.maximum(energy[lit],.91)
    if is_office:
        energy[suite<.16] = .99
    color[occupied] = (glass[idx]*energy[:,None])[occupied]
    alpha = np.where(occupied,254,255)
    # Distinct pin lights and restrained roof bands on the taller glass
    # towers. Keep these above occupied floors and away from mechanical wells.
    if name in CROWNS:
        cap = wall & (z==h-3) & (top==h) & ~corner & (along%(5+seed%4)!=0)
        color[cap] = np.array(CROWNS[name])*.88
        alpha[cap] = 254
    if h>=56:
        cy,cx=np.where(height==h)
        if len(cx):
            i = np.argmin((cy-cy.mean())**2+(cx-cx.mean())**2)
            beacon=roof&(x==cx[i])&(y==cy[i])
            color[beacon]=(251,60,52)
            alpha[beacon]=254
    vol[z,y,x,:3]=np.clip(np.rint(color),0,255)
    vol[z,y,x,3]=alpha
    # One dim row catches the glow under each window, never on a roof.
    a,b,c=z[occupied]-1,y[occupied],x[occupied]
    rgb=vol[a,b,c,:3].astype(float)+.14*color[occupied]
    vol[a,b,c,:3]=np.clip(rgb,0,255)
    return vol


def enhance(scene):
    """Refine the coarse northern neighbourhood once, preserving world bounds."""
    handles = []
    for obj in scene.objects:
        key,east,south,yaw,unit,index,role = obj[:7]
        if not (role=='block' and unit in (2,4) and -1600<south<-715 and abs(east)<1070):
            continue
        if not key.startswith(('City block ','City tower ')):
            continue
        scene.vol[index] = _relight(scene.vol[index], key, unit)
        obj[4] = 2.
        handles.append(index)
    return len(handles)

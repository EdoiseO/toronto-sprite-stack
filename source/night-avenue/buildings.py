"""Night-avenue architecture, built directly on an isotropic voxel grid.

building_model returns uint8 RGBA [z, y, x, 4]. Z rises from the ground.
The principal entrance faces increasing y. Colors are unshaded materials.
"""
import math
import random
from functools import lru_cache

import numpy as np


INK = "202338"
SHADE = "303449"
BRICK = "594d59"
STONE = "656270"
CAP = "77788a"
METAL = "5b6b7c"
GLASS = "e4a363"
DARK_GLASS = "405369"
WOOD = "795342"
TEAL = "367a7f"
TEAL_LIGHT = "578f90"
PLUM = "714b5c"
COPPER = "ae795d"
IVORY = "ffd594"

# RGB values unique to active lights and glowing glass.
BUILDING_EMITTERS = frozenset(tuple(bytes.fromhex(c)) for c in (
    GLASS, IVORY, "d0925e", "e7a76a", "f5c285", "bf916c", "c58a5c",
    "e7a256", "e3a36b", "ffcb7f", "ffc97b", "d49a62", "d8a675", "ab815d",
    "89d9cf", "ffe9af", "ffcf78", "fbb65f",
))


@lru_cache(maxsize=None)
def rgba(color):
    return tuple(bytes.fromhex(color)) + (255,)


class Blocks:
    def __init__(self, w, d, h, seed):
        self.volume = np.zeros((h, d, w, 4), dtype=np.uint8)
        self.rng = random.Random(seed)

    def box(self, x, y, z, w, d, h, color):
        if min(w, d, h) <= 0:
            return
        limits = self.volume.shape
        assert 0 <= z < z + h <= limits[0] and 0 <= y < y + d <= limits[1]
        assert 0 <= x < x + w <= limits[2]
        self.volume[z:z+h, y:y+d, x:x+w] = rgba(color)

    def beam(self, start, end, color):
        distance = max(abs(b-a) for a,b in zip(start,end))
        for i in range(distance+1):
            x,y,z = (round(a + (b-a)*i/max(1,distance)) for a,b in zip(start,end))
            self.box(x,y,z,2,2,2,color)

    def disk(self, cx, cy, z, radius, height, color):
        for y in range(-radius,radius+1):
            span = math.isqrt(radius*radius-y*y)
            self.box(cx-span,cy+y,z,span*2+1,1,height,color)


def roofdeck(m,x,y,z,w,d):
    """Flat roof with an interior patch and a raised coping all around."""
    m.box(x,y,z,w,d,2,CAP)
    m.box(x+2,y+2,z+1,w-4,d-4,1,"464b60")
    for xx,yy,ww,dd in ((x,y,w,1),(x,y+d-1,w,1),(x,y,1,d),(x+w-1,y,1,d)):
        m.box(xx,yy,z+2,ww,dd,1,"757787")


def vent(m,x,y,z,w=10):
    m.box(x,y,z,w,6,3,"596575")
    m.box(x+1,y+1,z+3,w-2,4,1,"2e3c50")
    for xx in range(x+2,x+w-2,2):
        m.box(xx,y+1,z+3,1,4,1,"82909a")


def front_window(m, x, y, z, w, h, on=True):
    """Project a sill, warm glass and sash out of a front-facing wall."""
    m.box(x,y,z,w,2,h,"34323e")
    glass = m.rng.choice(("d0925e","e7a76a","f5c285")) if on else DARK_GLASS
    m.box(x+1,y+1,z+1,w-2,1,h-2,glass)
    if w >= 8:
        m.box(x+w//2,y+1,z+1,1,1,h-2,"635451" if on else SHADE)
    m.box(x-1,y,z-1,w+2,3,1,STONE)


def side_windows(m,x,y,z,count,gap=9):
    for n in range(count):
        yy = y+n*gap
        m.box(x,yy,z,2,6,6,INK)
        m.box(x+1,yy+1,z+1,1,4,4,m.rng.choice((DARK_GLASS,"bf916c","c58a5c")))
        m.box(x+1,yy+3,z+1,1,1,4,"645765")


def west_window(m,x,y,z,w,h,glass):
    m.box(x-1,y,z,2,w,h,INK)
    m.box(x-1,y+1,z+1,1,w-2,h-2,glass)
    m.box(x-1,y+w//2,z+1,1,1,h-2,"65535b")
    m.box(x-2,y-1,z-1,3,w+2,1,CAP)


def gable(m,cx,half,y0,depth,base,rise,teal=True):
    """Convex ridge tiles and glazed courses on two pitched, solid roof slopes."""
    west,east,wl,el,shadow,ridge = (
        ("387f85","326a76","64a5a2","518995","254e5b","73aaa6") if teal
        else ("3c5271","31435f","607a9a","4a6384","26334c","7c8da3"))
    for dx in range(-half,half+1):
        t=abs(dx)/half
        z=base+round(rise*(1-t**(.70 if teal else 1.0)) + (4 if teal else 0)*t**9)
        x=cx+dx
        if abs(dx) < half-2:
            m.box(x,y0+2,base,1,depth-4,z-base+1,"85634c")
            if dx % 6 == 0:
                m.box(x,y0+depth-3,base,1,1,z-base+1,"583f38")
        body=west if dx<=0 else east
        glaze=wl if dx<=0 else el
        m.box(x,y0,z,1,depth,2,shadow)
        m.box(x,y0,z+1,1,depth,1,body)
        # Round tile cover strips run from the spine down to the eaves.
        for yy in range(y0+2,y0+depth-1,5):
            m.box(x,yy,z+2,1,2,1,glaze)
            if 2 < abs(dx) < half-1:
                m.box(x,yy+1,z+2,1,1,1,body)
            if (abs(dx)+1)%9==0:
                m.box(x,yy,z+2,1,2,1,shadow)
        if abs(dx)>=half-1:
            m.box(x,y0,z+2,1,depth,1,glaze)
        for yy in (y0,y0+depth-1):m.box(x,yy,z,1,1,1,glaze)
    m.box(cx-2,y0,base+rise+2,5,depth,1,shadow)
    m.box(cx-1,y0,base+rise+3,3,depth,1,ridge)
    for yy in (y0,y0+depth-2):
        m.box(cx-1,yy,base+rise+4,3,2,1,ridge)


def fanlight(m,cx,y,z,half,height):
    """A glazed triangular transom with radial mullions and a timber sill."""
    for dx in range(-half,half+1):
        pane=max(1,round(height*(1-abs(dx)/half)))
        m.box(cx+dx,y,z,1,1,pane,"ffcf78")
        m.box(cx+dx,y,z+pane-1,1,1,1,"92674a")
    for dx in (-half+3,-half//2,0,half//2,half-3):
        reach=max(1,round(height*(1-abs(dx)/half))-1)
        for zz in range(reach):
            xx=cx+round(dx*zz/reach)
            m.box(xx,y,z+zz,1,1,1,"73513f")
    m.box(cx-half,y,z-1,half*2+1,1,1,WOOD)


def bathhouse(seed):
    m=Blocks(73,51,44,seed)
    m.box(3,3,0,67,43,2,"68616a")
    m.box(5,5,2,63,35,18,"795745")
    for x in (6,20,27,45,52,65):
        m.box(x,38,2,2,3,18,"543f3a")
    for x in (8,20,46,58):
        front_window(m,x,39,5,8,10)
    side_windows(m,67,8,7,3)
    # A chimney actually rises behind the western eaves.
    m.box(8,4,17,5,5,16,"726567")
    m.box(7,3,32,7,7,2,"9b8175")
    m.box(9,5,33,3,3,1,INK)
    gable(m,36,35,3,39,19,18)
    # Glazed fan and timber transom project from the front gable under the eaves.
    fanlight(m,36,40,23,11,11)
    m.box(24,40,26,25,1,1,"855b42")
    # Small entry pavilion is a second roof with an open-sided porch.
    m.box(21,39,0,31,10,2,"847467")
    for x in (23,48):
        m.box(x,43,2,2,3,12,"90664a")
    gable(m,36,16,32,16,12,8)
    m.box(28,40,2,17,2,12,"d19157")
    for x in range(30,45,4): m.box(x,41,2,1,1,12,"765445")
    for x in (26,33,40):
        m.box(x,46,7,6,1,7,"2e5368")
    for x in (32,35,38):
        m.box(x,46,10,1,1,2,"d4b391")
        m.box(x+1,46,12,1,1,1,"d4b391")
    for x in (23,47):
        m.box(x,44,13,3,3,1,"553c37")
        m.box(x,44,8,3,3,5,"e7a256")
        m.box(x,44,7,3,3,1,"875e43")
    m.box(20,49,0,33,2,1,"9c8c7e")
    return m.volume


def theater(seed):
    m=Blocks(72,52,50,seed)
    m.box(3,3,0,65,43,2,STONE)
    m.box(5,5,2,61,35,25,"633847")
    side_windows(m,65,8,9,3)
    for yy in (7,18,29):
        m.box(4,yy,2,2,2,24,"834653")
        west_window(m,5,yy+3,9,7,10,"c58a5c" if yy==18 else DARK_GLASS)
    for zz in (5,21):
        m.box(4,5,zz,2,31,1,"95615b")
    roofdeck(m,4,4,26,63,36)
    vent(m,8,11,28)
    vent(m,48,7,28)
    # Stepped wings are full-depth setbacks around a projecting central blade.
    for x,w,z,y in ((5,10,25,35),(15,9,31,31),(24,9,36,27),
                    (39,9,36,27),(48,9,31,31),(57,9,25,35)):
        m.box(x,y,2,w,41-y,z-2,"854653")
        m.box(x,y,z,w,41-y,1,"96706f")
        m.box(x+1,40,8,2,1,z-8,"966460")
        if z >= 30:
            m.box(x+w-4,40,21,2,1,z-22,"e3a36b")
    m.box(31,25,2,10,17,40,"813f4e")
    m.box(33,27,42,6,13,5,"a25d59")
    m.box(35,29,47,2,10,2,COPPER)
    for x in (31,40): m.box(x,41,21,1,1,21,COPPER)
    for x,bottom,top in ((33,21,37),(34,21,39),(35,21,41),(36,21,41),(37,21,39),(38,21,37)):
        m.box(x,41,bottom,1,1,top-bottom,IVORY if x in (34,36,37) else COPPER)
    m.box(35,41,21,1,1,17,"885e48")
    # An illuminated blade in stepped sections reads above the broad marquee.
    m.box(32,41,23,8,3,17,"935e51")
    for zz,ww in ((24,6),(30,6),(36,4)):
        xx=36-ww//2
        m.box(xx,43,zz,ww,1,4,"fbb65f")
        m.box(xx,43,zz+1,ww,1,2,"ffe9af")
        m.box(xx+ww//2,43,zz,1,1,4,"af805f")
    for x in (10,21,33,45,56):
        front_window(m,x,40,3,8,9)
    # The lower lip sweeps past the upper one; the two lit fascias remain
    # separate even from the elevated camera, with bulbs on each leading edge.
    for x in range(6,66):
        t=(x-6)/59
        front=44+round(4*math.sin(math.pi*t)+1.5*math.sin(3*math.pi*t))
        bulb="ffe9af" if (x-6)%4<2 else "bb7652"
        m.box(x,38,12,1,front-35,3,"a6594c")
        m.box(x,front+2,12,1,1,2,bulb)
        m.box(x,front,14,1,3,1,"ffc97b")
        m.box(x,38,15,1,front-37,4,"663641")
        m.box(x,front,16,1,1,2,"ffcf78")
        m.box(x,38,19,1,front-36,3,"ad6751")
        m.box(x,front+1,20,1,1,2,bulb)
        m.box(x,front,21,1,1,1,"ffcf78")
    m.box(8,44,0,57,6,1,"997b6e")
    return m.volume


def apartments(seed):
    m=Blocks(73,48,44,seed)
    m.box(3,3,0,66,40,2,STONE)
    m.box(5,5,2,61,34,25,"5d525e")
    roofdeck(m,4,4,27,63,36)
    m.box(8,7,29,34,18,8,"69626d")
    roofdeck(m,7,6,37,36,20)
    vent(m,12,10,39,12)
    vent(m,47,11,29,13)
    m.box(50,20,29,2,11,2,METAL)
    m.box(41,29,29,11,2,2,METAL)
    m.box(28,10,39,5,4,2,"727486")
    m.box(29,11,41,3,2,2,DARK_GLASS)
    for x in (11,24):
        front_window(m,x,24,30,10,6)
    for z in (6,17):
        for x in (8,21,36,49):
            front_window(m,x,38,z,10,8,on=m.rng.random()>.26)
        for x,w in ((6,27),(35,27)):
            m.box(x,38,z-2,w,6,2,"85818a")
            m.box(x,43,z-1,w,1,1,"3d454f")
            for xx in range(x,x+w,4):m.box(xx,43,z,1,1,3,"6c6e78")
            m.box(x,43,z+3,w,1,1,"9c918b")
        m.box(5,6,z-2,61,33,1,"82727b")
        side_windows(m,65,8,z,3)
        for yy in (8,18,28):
            west_window(m,5,yy,z,7,7,DARK_GLASS if (yy,z) in ((8,6),(18,17)) else "bf916c")
    m.box(27,40,0,20,7,1,"857d78")
    m.box(61,26,1,10,15,10,BRICK)
    roofdeck(m,60,25,10,12,17)
    return m.volume


def rowhouse(seed):
    m=Blocks(65,54,42,seed)
    m.box(2,2,0,60,48,2,"665f67")
    # Two joined timber ranges step down and east toward the street. The taller
    # rear gable clears the front ridge so both glazed transoms catch the light.
    m.box(4,3,2,54,27,20,"61535a")
    m.box(17,25,2,44,23,12,"735a50")
    for yy in (6,16):
        west_window(m,4,yy,7,8,9,"bf916c")
    for x in (5,15,27,39,51):
        m.box(x,28,3,2,2,18,"493d45")
    gable(m,31,30,2,30,21,15,teal=False)
    fanlight(m,31,30,23,16,11)
    for x in (19,31,49):
        front_window(m,x,47,3,9,8,on=x!=49)
    m.box(41,47,2,6,2,10,WOOD)
    m.box(42,48,4,4,1,6,GLASS)
    gable(m,39,24,24,27,13,12,teal=False)
    fanlight(m,39,49,15,12,8)
    for yy in (31,40):
        west_window(m,17,yy,4,6,6,"bf916c")
    m.box(17,49,0,44,4,1,"83756f")
    return m.volume


def warehouse(seed):
    m=Blocks(71,50,32,seed)
    m.box(2,3,0,66,44,2,STONE)
    m.box(4,4,2,62,40,15,"4b5263")
    for yy in (7,19,32):
        m.box(65,yy,3,2,2,15,"656873")
    # Three separate sawtooth bays. Their vertical clerestories face the entrance.
    for bay in range(3):
        start=3+bay*14
        for j in range(14):
            yy=start+j
            h=4+j//2
            m.box(3,yy,16,64,1,h,"405168")
            m.box(2,yy,16+h,66,1,2,"415570")
            for xx in range(4,68,6):m.box(xx,yy,18+h,1,1,1,"62758b")
        front=start+13
        m.box(5,front,19,60,1,6,"253143")
        for xx in range(6,60,9):
            m.box(xx,front,20,7,1,4,m.rng.choice(("d49a62","d8a675","ab815d")))
        m.box(2,front,26,66,1,2,"65778b")
    for x in (9,34):
        m.box(x,43,2,16,2,13,INK)
        for z in range(3,14):m.box(x+1,44,z,14,1,1,"586574" if z%3 else "3b485d")
    front_window(m,54,43,6,9,7)
    m.box(8,46,0,53,2,2,"8b8586")
    return m.volume


def tankhouse(seed):
    m=Blocks(69,47,49,seed)
    m.box(3,3,0,61,38,2,STONE)
    m.box(5,5,2,57,34,16,"60515a")
    roofdeck(m,4,4,18,59,36)
    for x in (8,19,33,46):front_window(m,x,38,5,9,9,on=m.rng.random()>.25)
    side_windows(m,61,9,5,3)
    for x in (37,52):
        for y in (11,24):
            m.box(x,y,20,2,2,11,WOOD)
    for y in (11,24):
        m.beam((37,y,21),(52,y,29),"9b795c")
        m.beam((52,y,21),(37,y,29),"826950")
    m.disk(45,18,30,12,2,WOOD)
    m.disk(45,18,32,11,12,"966c4d")
    for z in (33,41):m.disk(45,18,z,11,1,"5b6066")
    for z,rad in ((44,12),(45,10),(46,7),(47,4),(48,2)):
        m.disk(45,18,z,rad,1,TEAL if rad>6 else TEAL_LIGHT)
    for x in (56,60):m.box(x,17,20,1,2,24,"767b82")
    for z in range(21,43,3):m.box(56,17,z,5,1,1,CAP)
    vent(m,11,9,20,12)
    m.box(15,23,20,3,10,3,"697a81")
    m.box(15,30,20,15,3,3,"697a81")
    m.box(26,29,20,4,5,5,"829098")
    return m.volume


def shop(seed):
    m=Blocks(68,47,32,seed)
    m.box(3,4,0,60,37,2,STONE)
    m.box(5,6,2,56,32,14,"866457")
    roofdeck(m,4,5,16,58,34)
    m.box(8,7,18,32,18,7,BRICK)
    roofdeck(m,7,6,25,34,20)
    for x in (11,21,31):
        for j in range(7):
            m.box(x,10+j,27,6,1,1+j//3,"608093")
        m.box(x,16,27,1,1,3,"94a0a1")
    vent(m,45,9,18,11)
    for x in (8,19,39,50):
        front_window(m,x,37,4,8,9)
    m.box(28,37,1,9,2,12,INK)
    m.box(30,38,2,5,1,9,GLASS)
    # Colored fabric panels project out from the wall, with a hanging valance.
    for i in range(11):
        x=5+i*5
        col="af7460" if i%2==0 else "d6b191"
        for j in range(7):
            m.box(x,37+j,14-j//2,5,1,2,col)
        m.box(x,43,9+(i%2),5,1,3,col)
    m.box(5,38,15,56,2,3,TEAL)
    # Double-sided enamel blade sign fixed to the east wall by two brackets.
    for z in (12,21):
        m.box(60,29,z,6,2,2,SHADE)
    m.box(62,29,10,5,3,15,INK)
    m.box(63,31,11,3,1,13,"35747b")
    m.box(63,31,12,1,1,5,"89d9cf")
    m.box(64,31,18,2,1,2,"89d9cf")
    m.box(65,31,21,1,1,2,"89d9cf")
    for x in (8,18,43,52):
        m.box(x,40,1,7,5,3,WOOD)
        m.box(x+1,41,4,5,3,1,m.rng.choice(("7a805b","ad714e","8b9066")))
    side_windows(m,60,10,5,2)
    return m.volume


_BUILDINGS = {"bathhouse": bathhouse, "theater": theater, "apartments": apartments,
              "warehouse": warehouse, "tankhouse": tankhouse, "shop": shop,
              "rowhouse": rowhouse}


def building_model(kind, seed=0):
    """Build and return one full-color physical model, ground slice first."""
    return _BUILDINGS[kind](seed)

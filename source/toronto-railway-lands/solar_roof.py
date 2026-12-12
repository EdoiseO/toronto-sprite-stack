"""Bake the three moving sections of Rogers Centre at the district voxel pitch.

Keep the legacy ballpark and its partly open pose intact. Each roof tile has
a membrane value, a light level for its edge and the actual height hit. A
second atlas stores a north-up footprint for dynamic cast shadows.
"""
import ctypes as ct
import math
from pathlib import Path
import numpy as np
import ballpark
from PIL import Image
from district_raster import library

TILE, COLS, COUNT = 336, 12, 96
LEFT, TOP = 24, 616
UNIT = 1.5


def ease(t):
    v = min(1,max(0,t))
    return v*v*(3-2*v)


def shell(closed):
    size = ballpark.SIZE
    yy,xx = np.indices((size,size),dtype=float)-(size-1)/2
    a = math.radians(ballpark.ORIENTATION)
    u = xx*math.cos(a)-yy*math.sin(a)
    d = xx*math.sin(a)+yy*math.cos(a)
    r = np.hypot(u/71,d/73.3)
    cap = 26 + 20.5*np.sqrt(np.maximum(0,1-r*r))
    vault = 28 + 20*np.sqrt(np.maximum(0,1-(u/71)**2))
    v = np.zeros((ballpark.HEIGHT,size,size,4),np.uint8)
    # From the parked position the southern leaf sweeps half a turn.
    # The two vaults telescope over its rim on separately timed rails.
    angle = np.pi*ease(closed/.93)
    sweep = -math.cos(angle)*d+math.sin(angle)*u
    side = math.cos(angle)*u+math.sin(angle)*d
    rear = ease((closed-.04)/.96)
    front = ease((closed-.12)/.88)
    def leaf(mask,z,material,lip,lamps):
        y,x = np.nonzero(mask & (r<=1))
        h = np.rint(z[y,x]).astype(int)
        for j in range(1,4):
            v[h-j,y,x] = [58,0,0,255]
        v[h,y,x,0] = material[y,x]
        v[h,y,x,3] = 255
        y,x = np.nonzero(mask & lip & (r<=1))
        h = np.rint(z[y,x]).astype(int)
        v[h,y,x,0] = 224
        v[h-1,y,x,1] = lamps[y,x]
    # The fixed north cap never rotates. Its seams sit below the south cap.
    for coord,span,level in ((-d,u,0),(sweep,side,1)):
        bearing = np.arctan2(span,coord)
        radial = (bearing*13.5)%1
        value = 144 + 16*level + 23*np.cos(bearing) - 17*(radial<.054)
        value -= 16*(r>.93) + 10*(np.abs(r-.81)<.011)
        leaf(coord>=21,cap+1.5*level,value,coord<22.4,np.zeros_like(u))
    for j, (lo,hi) in enumerate(((-46+22*rear,-17+19*rear),(-28+28*front,-7+31*front))):
        z = vault + (3*j-1.5) - 5*np.clip((-d-24)/29,0,1)**1.5
        panel = (d>=lo)&(d<hi)
        ribs = (u+2)%14
        value = 182+11*j-29*(np.abs(u)/71)**2-28*(ribs<1.15)+11*((ribs>=1.15)&(ribs<2.2))
        value -= 24*(d<lo+1.3) + 12*(np.abs(d-(lo+hi)*.5)<.55)
        bank = (np.abs((u+9)%18-9)<3)&(np.abs(u)<59)
        leaf(panel,z,value,d>hi-1.6,bank*(90+155*j))
        # Suspended truss with a lower chord, visible in front of the bowl.
        y,x = np.nonzero(panel & (d>hi-1.7) & (r<=1))
        h = np.rint(z[y,x]).astype(int)
        v[h-6,y,x] = [80,22,0,255]
        zigzag = np.abs((u[y,x]+63)%12-6)/6
        v[h-3-np.rint(zigzag*3).astype(int),y,x] = [94,18,0,255]
    return v


def build(root,out):
    from solar_bake import camera, Scene
    scene = Scene(root/'night',city_detail=False)
    cam = camera(scene)
    _,x,y,yaw,unit,*_ = next(o for o in scene.objects if o[0]=='stadium')
    assert yaw==0 and unit==UNIT
    sx,sy=cam.at(x,y)
    engine=library()
    cast = engine.avenue_cast
    P,I,D = ct.c_void_p,ct.c_int,ct.c_double
    cast.argtypes=[P,I,I,I]+[D]*6+[I,I,P,P,P]
    cast.restype=None
    tiles = np.zeros((TILE*(COUNT//COLS),TILE*COLS,3),np.uint8)
    canopy = np.zeros((128*(COUNT//COLS),128*COLS),np.uint8)
    sample = np.floor((np.arange(128)-63.5)*2/unit+ballpark.SIZE/2).astype(int)
    valid = (sample>=0)&(sample<ballpark.SIZE)
    for i in range(COUNT):
        v=shell(i/(COUNT-1))
        rgba=np.zeros((TILE,TILE,4),np.uint8)
        face=np.zeros((TILE,TILE),np.uint8)
        height=np.zeros((TILE,TILE),np.float32)
        cast(v.ctypes.data,*v.shape[:3][::-1],cam.c,cam.s,cam.squash,cam.zoom*unit,
             sx-LEFT,sy-TOP,TILE,TILE,rgba.ctypes.data,face.ctypes.data,height.ctypes.data)
        row,col=divmod(i,COLS)
        tile = tiles[row*TILE:(row+1)*TILE,col*TILE:(col+1)*TILE]
        tile[:,:,0] = rgba[:,:,0] * np.where(face==2,1.,.74)
        tile[:,:,1] = rgba[:,:,1]
        tile[:,:,2] = np.where(rgba[:,:,3],np.rint(height/cam.zoom),0)
        occ=v[:,:,:,3]>0
        peak=(len(v)-np.argmax(occ[::-1],axis=0))*occ.any(axis=0)
        block=canopy[row*128:(row+1)*128,col*128:(col+1)*128]
        block[np.ix_(valid,valid)]=np.rint(peak[np.ix_(sample[valid],sample[valid])]*unit)
    Image.fromarray(tiles).save(out/'dome.png')
    Image.fromarray(canopy).save(out/'dome-heights.png')


if __name__=='__main__':
    from solar_bake import OUT
    import sys
    build(Path(sys.argv[1]),OUT)

"""Material lighting and traffic lamps for the full-frame Toronto night edition."""
from functools import lru_cache
import math

import numpy as np

# The source sprites use daylight material colours. Convert only unlit surfaces.
EXPOSURE = {'block': (92, 111, 153), 'landmark': (123, 145, 185),
            'train': (147, 165, 193), 'road': (103, 122, 155),
            'prop': (102, 124, 158), 'ground': (86, 105, 144)}

@lru_cache(None)
def lut(role):
    x=np.arange(256, dtype=float)/255.
    return np.rint(np.array([3,5,9]) + x[:,None]**1.18 * EXPOSURE[role]).astype(np.uint8)

# Floodlit surfaces and fixtures have their own lighting circuits.
PALETTES={
    'tower': {'999cb1':'70446c','c3b8c7':'b56899','6a7d96':'413658',
              'db6d8b':'f3779c','dddedf':'a5abc2','d9a37d':'b87983'},
    'stadium': {'629658':'5a9d67','75a55f':'73b27b','60965c':'609867','ac7253':'9f7358',
                'c78b59':'be8f66','b78158':'b88c68','dbd9b0':'d0d2ae','f8eec9':'e6dbb8',
                '4874ac':'45699e','547fb4':'527bac','203e68':'203753', 'a4a9a4':'707f8a',
                '48799b':'508ca3','ffdda4':'ffdbab'},
}

# Narrow parapet lighting at selected towers varies the colour of the skyline.
# All coronas follow existing occupied roof voxels, including their setbacks.
CROWNS={'Royal Bank Plaza south / Royal Bank Plaza north':(201,145,81),
        'Simcoe Place / RBC Centre':(68,142,150), '16 York':(105,139,154),
        'Bremner Tower / PwC Tower / Delta Toronto':(79,121,142),
        'Ice East / Ice West':(98,130,145), 'TD Terrace':(100,131,119)}

def illuminate_model(volume,key,role):
    raw=volume[...,:3].copy(); emitted=volume[...,3]==254
    for j in range(3): volume[...,j]=lut(role)[raw[...,j],j]
    volume[...,:3][emitted]=raw[emitted]
    palette=PALETTES.get(key, {})
    for src,dst in palette.items():
        match=(raw==np.frombuffer(bytes.fromhex(src),np.uint8)).all(axis=-1)
        volume[...,:3][match]=np.frombuffer(bytes.fromhex(dst),np.uint8)
    if key in CROWNS:
        solid=volume[...,3]!=0
        heights=solid.shape[0]-np.argmax(solid[::-1],axis=0)
        heights[~np.any(solid,axis=0)]=0
        # An edge must have a drop of at least 12 m. This ignores roof vents.
        neighbours=np.pad(heights,1)
        lowest=np.minimum.reduce([neighbours[:-2,1:-1],neighbours[2:,1:-1],
                                  neighbours[1:-1,:-2],neighbours[1:-1,2:]])
        y,x=np.nonzero((heights>heights.max()*.73)&(heights-lowest>6))
        volume[heights[y,x]-1,y,x]=(*CROWNS[key],254)
    return volume


def grade_ground(atlas):
    for top in range(0,len(atlas),100):
        strip=atlas[top:top+100]
        for j in range(3): strip[...,j]=lut('ground')[strip[...,j],j]


def street_pools(atlas,origin,step,roads):
    """Alternate street lamps along arterial kerbs, with a warm centre and dim falloff."""
    h,w=atlas.shape[:2];seen=set()
    for name,width,motor,one,path in roads:
        if width<9 or motor or not name or len(path)<2: continue
        salt=sum(map(ord,name)); phase=(17+salt%25)
        for a,b in zip(path,path[1:]):
            vx,vy=b[0]-a[0],b[1]-a[1];length=math.hypot(vx,vy)
            if length<.05:continue
            ux,uy=vx/length,vy/length
            while phase<length:
                cx=a[0]+ux*phase;cy=a[1]+uy*phase
                side=1 if int((cx+2*cy)/42)%2==0 else -1
                cx+=-uy*side*(width*.5+1);cy+=ux*side*(width*.5+1)
                px=round((cx-origin[0])/step);py=round((cy-origin[1])/step)
                cell=(round(cx/13),round(cy/13));phase+=39+(salt%10)
                if cell in seen or px<11 or py<11 or px>=w-11 or py>=h-11:continue
                seen.add(cell)
                yy,xx=np.ogrid[-10:11,-10:11]; u=xx*ux+yy*uy;v=-xx*uy+yy*ux
                bulb=np.exp(-.5*((u/4.7)**2+(v/3.3)**2)); bulb+=.8*np.exp(-.5*(xx**2+yy**2)/.8**2)
                colour=(49,30,13) if (int(cx)+salt)%5 else (27,32,30)
                area=atlas[py-10:py+11,px-10:px+11]; area[:]=np.minimum(255,area+bulb[...,None]*colour)
            phase-=length


def traffic_lights(scene,cam,rgb,glow,depth,dynamic):
    # Ground occupies one art pixel per metre near the featured buildings. Let
    # subpixel headlights resolve as a pair of tiny, area-weighted bright points.
    # A shared elevation buffer occludes each sample behind walls and bridge decks.
    pts=[];colors=[];strengths=[];zs=[]
    for key,x,y,yaw,unit,model,role,z,ident,*_ in dynamic:
        if role!='road':continue
        along,across,high=scene.light_dims[key]
        a=math.radians(yaw);dx,dy=-math.sin(a),math.cos(a)
        if scene.source_lit and z>9:
            _deck_reflection(cam,rgb,depth,x,y,dx,dy,along,ident in scene.braking)
        for sign,color,intensity in ((1,(255,229,180),1.),(-1,(251,62,42),.84)):
            xx=x+dx*along*sign;yy=y+dy*along*sign
            # Braking brightens the tail pair and switches on the centre
            # stop lamp. They use the same depth test as the moving lights.
            braking=sign<0 and ident in scene.braking
            if braking:color,intensity=(255,42,24),1.4
            for side in ((-1.,0.,1.) if braking else (-1.,1.)):
                # The headlight lens protrudes slightly past the body panel.
                sx,sy=cam.at(xx-dy*across*side,yy+dx*across*side,z+high)
                if 1<=sx<cam.size[0]-2 and 1<=sy<cam.size[1]-2:
                    pts.append((sx-.5,sy-.5)); colors.append(color); strengths.append(intensity)
                    zs.append((z+high+.32)*cam.zoom)
    if not pts:return
    p=np.array(pts);ij=np.floor(p).astype(int);frac=p-ij;z=np.array(zs)
    ink=np.array(colors,np.float32);strength=np.array(strengths)
    for ox,oy in ((0,0),(0,1),(1,0),(1,1)):
        xx=ij[:,0]+ox;yy=ij[:,1]+oy
        k=(1-np.abs(frac[:,0]-ox))*(1-np.abs(frac[:,1]-oy))
        show=(depth[yy,xx]<=z)&(k>.022)
        if not show.any():continue
        xx=xx[show];yy=yy[show]
        weight=np.minimum(1,(k[show]**.68)*strength[show]*max(1., min(1.45,cam.zoom*1.22)))[:,None]
        val=rgb[yy,xx].astype(float)
        rgb[yy,xx]=(val+(ink[show]-val)*weight).astype(np.uint8)
        np.maximum.at(glow,(yy,xx),np.asarray(ink[show]*weight,dtype=np.uint8))


def _deck_reflection(cam,rgb,depth,x,y,dx,dy,half,braking):
    """Short headlight beams and stop-lamp reflections on the Gardiner."""
    z = 9.
    sx,sy = cam.at(x,y,z)
    r = (half+8)*cam.zoom
    h,w = depth.shape
    if sx < -r or sy < -r*cam.squash or sx >= w+r or sy >= h+r*cam.squash:
        return
    # Test the real deck elevation, so spill ends at a body panel or parapet.
    x0,x1 = max(0,int(sx-r)), min(w,int(sx+r)+1)
    y0,y1 = max(0,int(sy-r*cam.squash)), min(h,int(sy+r*cam.squash)+1)
    yy,xx = np.nonzero(abs(depth[y0:y1,x0:x1]-z*cam.zoom) < .01)
    if not len(xx):
        return
    yy += y0
    xx += x0
    du = (xx+.5-sx)/cam.zoom
    dv = (yy+.5-sy)/(cam.zoom*cam.squash)
    ux,uy = cam.c*dx-cam.s*dy, cam.s*dx+cam.c*dy
    s = du*ux+dv*uy
    v = abs(dv*ux-du*uy)
    ahead = np.maximum(0, s-half)
    beam = np.maximum(0, 1-ahead/7)**2 * (s>half)
    beam *= np.maximum(0, 1-abs(v-.62)/(.65+.18*ahead))
    tail = np.maximum(0, 1-abs(s+half)/3)**2 * (s < -half+.3)
    tail *= np.maximum(0, 1-abs(v-.65)/1.12) * (1 if braking else .13)
    spill = beam[:,None]*(63,52,33) + tail[:,None]*(105,13,6)
    rgb[yy,xx] = np.minimum(255, rgb[yy,xx]+spill).astype(np.uint8)

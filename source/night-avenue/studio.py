"""Pixel-scale sprite-stack proof renderer. Each ray returns the first occupied voxel."""
from dataclasses import dataclass
import math

import numpy as np
from PIL import Image, ImageFilter

SQUASH = .72
CREAM = (242, 236, 226)
MIDNIGHT = (16, 23, 41)
INK = (32, 27, 44)


@dataclass
class Render:
    sprite: Image.Image
    paper: Image.Image
    night: Image.Image
    pivot: tuple[int,int]
    elevation: Image.Image


def outline(raw):
    orig=raw[...,3]>0
    p=np.pad(orig,1)
    ring=(p[1:-1,:-2]|p[1:-1,2:]|p[:-2,1:-1]|p[2:,1:-1])&~orig
    raw=raw.copy()
    raw[ring]=(*INK,255)
    return Image.fromarray(raw)


def orthos(v):
    def cast(vol,axis):
        mask=vol[...,3]>0
        index=mask.argmax(axis)
        raw=np.take_along_axis(vol,np.expand_dims(index,axis)[...,None],axis=axis).squeeze(axis)
        raw[~mask.any(axis)]=0
        return raw
    # Front looks toward -Y. In the top view the building entrance points down.
    images=[cast(v[::-1],0),cast(v[:,:,::-1],2)[::-1,::-1],
            cast(v[:,::-1],1)[::-1],cast(v,1)[::-1,::-1]]
    return [outline(np.pad(im,((2,2),(2,2),(0,0)))) for im in images]


def cast_volume(v, deg, *, with_elevation=False):
    h,d,w=v.shape[:3]
    c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
    side=math.ceil(math.hypot(w,d)+h*.95)+20
    high=math.ceil(math.hypot(w,d)*SQUASH+h*1.8)+28
    sy,sx=np.indices((high,side),dtype=float)+.5
    u=sx-side/2
    origin_y=high/2+h*.33
    v_screen=sy-origin_y
    world_x=c*u+s*v_screen/SQUASH+w/2
    world_y=-s*u+c*v_screen/SQUASH+d/2
    # Cast toward the ground from a plane just over the highest slice. Walk
    # through each crossed voxel exactly once, including the sides of the slab.
    z0=h+1
    origin=np.stack((world_x+s*z0/SQUASH,world_y+c*z0/SQUASH,np.full_like(u,z0)),axis=-1).reshape(-1,3)
    vel=np.array([-s/SQUASH,-c/SQUASH,-1.])
    vel[np.abs(vel)<1e-10]=0
    dims=np.array([w,d,h])
    tmin=np.full_like(origin,-np.inf)
    tmax=np.full_like(origin,np.inf)
    for axis,speed in enumerate(vel):
        if speed:
            t1=-origin[:,axis]/speed
            t2=(dims[axis]-origin[:,axis])/speed
            tmin[:,axis]=np.minimum(t1,t2)
            tmax[:,axis]=np.maximum(t1,t2)
        else:
            invalid=(origin[:,axis]<0)|(origin[:,axis]>=dims[axis])
            tmax[invalid,axis]=-np.inf
    enter=tmin.max(1); leave=tmax.min(1)
    rays=np.flatnonzero(leave>enter+1e-8)
    xyz=np.floor(origin[rays]+(enter[rays,None]+1e-7)*vel).astype(int)
    xyz=np.clip(xyz,0,dims-1)
    step=np.sign(vel).astype(int)
    dt=np.divide(1,abs(vel),out=np.full(3,np.inf),where=vel!=0)
    tnext=np.full(xyz.shape,np.inf)
    for axis,speed in enumerate(vel):
        if speed:
            tnext[:,axis]=(xyz[:,axis]+(speed>0)-origin[rays,axis])/speed
    face=tmin[rays].argmax(1)
    output=np.zeros((high*side,4),dtype=np.uint8)
    side_id=np.full(high*side,2,dtype=np.uint8)
    if with_elevation:
        elevation=np.full(high*side,-1,dtype=np.float32)
        arrival=enter[rays]
    while len(rays):
        col=v[xyz[:,2],xyz[:,1],xyz[:,0]]
        solid=col[:,3]!=0
        output[rays[solid]]=col[solid]
        side_id[rays[solid]]=face[solid]
        if with_elevation:
            # Ray z = z0 - t. Two surfaces projected to one raster pixel
            # are ordered by the altitude of their actual ray intersections.
            elevation[rays[solid]]=np.clip(z0-arrival[solid],0,h)
        rays,xyz,tnext=rays[~solid],xyz[~solid],tnext[~solid]
        if not len(rays):break
        nearest=tnext.min(1)
        crossing=abs(tnext-nearest[:,None])<1e-8
        face=2-np.argmax(crossing[:,::-1],axis=1)
        xyz+=crossing*step
        for axis in np.flatnonzero(step):
            tnext[:,axis]+=crossing[:,axis]*dt[axis]
        within=(xyz>=0).all(1)&(xyz<dims).all(1)
        if with_elevation:
            arrival=nearest[within]
        rays,xyz,tnext,face=rays[within],xyz[within],tnext[within],face[within]
    result=(output.reshape(high,side,4),side_id.reshape(high,side),world_x,world_y,c,s)
    if with_elevation:
        return (*result,elevation.reshape(high,side))
    return result


def project(v,angle,emitters,car=False):
    raw,face,wx,wy,c,s,elevation=cast_volume(v,angle,with_elevation=True)
    h,d,w=v.shape[:3]
    lit=np.zeros(raw.shape[:2],bool)
    for color in emitters:
        if isinstance(color,str):color=tuple(bytes.fromhex(color.lstrip('#')))
        lit|=(raw[...,:3]==color).all(2)&(raw[...,3]>0)
    pigment=raw.copy()
    for axis,factor in [(0,.85 if s>0 else .94),(1,.96 if c>0 else .89)]:
        select=(face==axis)&~lit
        pigment[select,:3]=np.rint(pigment[select,:3]*factor).astype(np.uint8)
    sprite=outline(pigment)
    # The one-pixel outline belongs to the nearest adjacent solid face.
    padded=np.pad(elevation,1,constant_values=-1)
    ring=(raw[...,3]==0)&(np.asarray(sprite)[...,3]>0)
    neighbors=np.maximum.reduce((padded[:-2,1:-1],padded[2:,1:-1],
                                 padded[1:-1,:-2],padded[1:-1,2:]))
    elevation[ring]=neighbors[ring]
    # Project each occupied slice along a fixed light vector onto the ground.
    shadow=np.zeros(wx.shape,bool)
    for z,layer in enumerate(v):
        x=np.floor(wx+(z+.5)*.39).astype(int)
        y=np.floor(wy-(z+.5)*.24).astype(int)
        ok=(x>=0)&(x<w)&(y>=0)&(y<d)
        shadow[ok]|=layer[y[ok],x[ok],3]>0
    paper=np.full((*shadow.shape,3),CREAM,dtype=np.uint8)
    paper[shadow]=(218,210,199)
    paper=Image.fromarray(paper)
    paper.paste(sprite,(0,0),sprite)

    base=np.full((*shadow.shape,3),MIDNIGHT,dtype=float)
    base[shadow]=[12,18,32]
    spill=np.zeros_like(base)
    # Emitting materials keep their own colours; the surrounding glow is a display effect.
    colors=raw[...,:3].astype(float)
    masks=[(lit&(colors[...,0]>1.18*colors[...,1]),(255,153,63)),
           (lit&(colors[...,0]<=1.18*colors[...,1]),(113,222,227))]
    for emit,color in masks:
        if not emit.any():continue
        mask=Image.fromarray((emit*255).astype(np.uint8))
        core=np.asarray(mask.filter(ImageFilter.GaussianBlur(1.35)))/255.
        glow=np.asarray(mask.filter(ImageFilter.GaussianBlur(4.8)))/255.
        spill+=(core*.28+glow*.94)[...,None]*color
    # Sample actual luminous voxels as pools of light on the studio floor.
    floorlight=np.zeros_like(base)
    if car:
        # The first two lamp ramps in the vehicle palette are headlamps and stop lamps.
        for rear,group in enumerate((list(emitters)[:3],list(emitters)[3:6])):
            lights=np.zeros(v.shape[:3],bool)
            for color in group:lights|=(v[...,:3]==color).all(3)&(v[...,3]>0)
            zz,yy,xx=np.where(lights)
            for wheel_side in (xx<w/2,xx>=w/2):
                if not wheel_side.any():continue
                ex,ey=xx[wheel_side].mean(),yy[wheel_side].mean()
                along=(wy-ey)*(-1 if rear else 1)
                along_limit=13 if rear else 21
                spread=1.3+np.maximum(along,0)*.13
                intensity=np.maximum(0,1-np.maximum(along,0)/along_limit)**1.7
                intensity*=np.exp(-((wx-ex)/spread)**2)*(along>=0)
                floorlight+=intensity[...,None]*((112,29,37) if rear else (124,130,115))
    else:
        groundmask=np.zeros(v.shape[1:3],bool)
        for color in emitters:
            if isinstance(color,str):color=tuple(bytes.fromhex(color.lstrip('#')))
            groundmask|=((v[...,:3]==color).all(3)&(v[...,3]>0)).any(0)
        if groundmask.any():
            ix=np.floor(wx).astype(int);iy=np.floor(wy).astype(int)
            inside=(ix>=0)&(iy>=0)&(ix<w)&(iy<d)
            stamps=np.zeros(wx.shape,np.uint8)
            stamps[inside]=groundmask[iy[inside],ix[inside]]*255
            spread=np.asarray(Image.fromarray(stamps).filter(ImageFilter.GaussianBlur(3.9)))/255.
            lightcolor=colors[lit].mean(0) if lit.any() else np.array([180,150,100])
            floorlight+=spread[...,None]*lightcolor*1.25
    night=Image.fromarray(np.clip(base+floorlight+spill,0,255).astype(np.uint8))
    body=np.asarray(sprite).copy()
    moon=np.where((face==2)[...,None],np.array([.77,.84,.99]),np.array([.63,.72,.88]))
    moon=np.where(lit[...,None],1,moon)
    body[...,:3]=np.clip(body[...,:3]*moon+spill*.46,0,255)
    img=Image.fromarray(body)
    night.paste(img,(0,0),img)
    minbox=np.asarray(shadow|(np.asarray(sprite)[...,3]>0)|(floorlight.max(2)>4))
    iy,ix=np.where(minbox)
    box=(max(0,int(ix.min())-8),max(0,int(iy.min())-8),
         min(sprite.width,int(ix.max())+10),min(sprite.height,int(iy.max())+10))
    pivot=(round(raw.shape[1]/2)-box[0],round(raw.shape[0]/2+h*.33)-box[1])
    return Render(sprite.crop(box),paper.crop(box),night.crop(box),pivot,Image.fromarray(elevation).crop(box))

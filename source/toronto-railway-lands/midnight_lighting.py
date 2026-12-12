"""A late-night lighting pass for the registered Toronto waterfront models.

Input is the existing night bake, including material RGB and emissive voxels.
The room circuits below widen real window positions across neighbouring voxels
on the same outside face. The number of occupied floors falls off away from
Union. Emission and the silhouettes of the diffuse building are independent.
"""
import argparse
import json
import math
from pathlib import Path
import shutil
import zlib

import numpy as np


WINDOWS = np.asarray(((228,181,121),(241,206,160),(191,152,112),(165,209,202)),dtype=np.uint8)
RESIDENTIAL = ('estate','ice east','maple leaf square','apex','icon','harbour plaza','condo','condominium','residence','waterclub','waterpark place','ten york')
OFFICES = ('bank','commerce','td ','financial','rbc','telus','york','place','tower','centre','dominion')
ANCHORS = ('tower', 'stadium', 'station')


def _diffuse(raw, multiplier):
    """A soft knee preserves shadow colour separation down to the lowest ink."""
    levels=np.arange(256,dtype=np.float32)/255.
    table=np.rint((255*levels**1.025)[:,None]*np.asarray(multiplier)[None,:]).astype(np.uint8)
    return table[raw,np.arange(3)]


def grade_ground(atlas):
    """Grade a writable, night-lit RGB atlas in place, retaining warm lamp pools."""
    for i in range(0,len(atlas),112):
        strip=atlas[i:i+112]; original=strip.astype(np.float32)
        # Preserve the small warmer patches at lamps and docks; ambient park,
        # ballast and water remain well below the brightness of a lit interior.
        warm=np.clip((original[...,0]-original[...,2]+3)/40,0,1)[...,None]
        base=_diffuse(strip,(.67,.71,.79))
        strip[:]=np.minimum(255,base+warm*original*(.35,.27,.14)).astype(np.uint8)
    return atlas


def _hash(x,y,seed):
    # Integer mixing is stable across Python invocations and camera angles.
    value=np.asarray(x,dtype=np.uint32)*np.uint32(374761393)+np.asarray(y,dtype=np.uint32)*np.uint32(668265263)+np.uint32(seed)
    value=(value^(value>>13))*np.uint32(1274126177)
    return ((value^(value>>16))&np.uint32(65535)).astype(float)/65535.


def _windows(volume,raw,key,unit,east,south):
    source=volume[...,3]==254
    if not np.any(source): return
    # The footprint mesh contains air inside some large complexes. Exclude
    # roof and parapet pieces and test the four exterior directions separately.
    zz,yy,xx=np.nonzero(source); colour=raw[zz,yy,xx]
    room=np.zeros(len(zz),bool)
    for c in WINDOWS:room|=np.all(colour==c,axis=1)
    crown=~room
    if np.any(crown):
        z,y,x=zz[crown],yy[crown],xx[crown]
        volume[z,y,x,:3]=(46,51,60);volume[z,y,x,3]=255
    if not np.any(room):return
    z,y,x=zz[room],yy[room],xx[room]; colour=colour[room]
    # All candidate rooms go dark before the selected connected runs are lit.
    volume[z,y,x,:3]=(16,23,34);volume[z,y,x,3]=255
    seed=zlib.crc32(key.encode())
    reach=np.clip((math.hypot(east-120,south+55)-390)/1000,0,1)
    residential=any(n in key.lower() for n in RESIDENTIAL)
    if not any(n in key.lower() for n in OFFICES) and seed%5==0: residential=True
    if seed%13 in (0,7) and not residential and not key.startswith('Royal Bank Plaza'):return
    ux=(x+.5)*unit;vy=(y+.5)*unit
    # Local metre axes aligned to Front Street form suites across several bays.
    u=.9612*ux-.2756*vy;v=.2756*ux+.9612*vy
    level=np.floor(z*unit/3.8).astype(int)
    district_section=np.floor((u+7)/42).astype(int)+11*np.floor((v+4)/40).astype(int)
    floor=_hash(level,district_section,seed)
    suite=np.floor(u/12).astype(int)*19+np.floor(v/10).astype(int)
    occupied=_hash(suite,level,seed^1772199361)
    if residential:
        prob=.16+.19*(floor<.25)
    else:
        # Few commercial floors remain occupied, one or two light rows still
        # show whole suites working late behind dark floors above and below.
        prob=.055+.54*(floor<.13)
    prob=np.where(z*unit<5,.35,prob)*(1-.55*reach)
    live=occupied<prob

    z,y,x=z[live],y[live],x[live]; colour=colour[live]
    energy=(.61+.34*_hash(suite[live],level[live]//2,seed^152342227))*(1-.30*reach)
    warm=colour[:,0]>colour[:,2]
    rgb=colour.astype(float)*energy[:,None]*np.where(warm[:,None],np.array([[1.,.96,.88]]),np.array([[.81,.89,.97]]))
    rgb=np.rint(rgb).astype(np.uint8)
    volume[z,y,x,:3]=rgb;volume[z,y,x,3]=254
    solid=volume[...,3]>0
    # Only widen along the same exposed normal. Never wrap onto the adjoining
    # wall or paint over the roof of a lower podium.
    padded=np.pad(solid,1)
    above=padded[2:,1:-1,1:-1]
    walls=((~padded[1:-1,:-2,1:-1],1,0),(~padded[1:-1,2:,1:-1],1,0),
           (~padded[1:-1,1:-1,:-2],0,1),(~padded[1:-1,1:-1,2:],0,1))
    for wall,dx,dy in walls:
        side=solid & above & wall
        anchor=side[z,y,x]
        for n in ((-1,1) if unit<=2.5 else (1,)):
            yy=y+dy*n;xx=x+dx*n
            ok=anchor&(xx>=0)&(yy>=0)&(xx<solid.shape[2])&(yy<solid.shape[1]);idx=np.flatnonzero(ok)
            idx=idx[side[z[idx],yy[idx],xx[idx]]]
            volume[z[idx],yy[idx],xx[idx],:3]=rgb[idx];volume[z[idx],yy[idx],xx[idx],3]=254


def _office_floors(volume, raw, key, unit, east, south):
    """Light complete desk bays and floor bands on the actual exterior wall."""
    if unit>4.1 or volume.shape[0]*unit<28:return
    seed=zlib.crc32(key.encode());rbc=key.startswith('Royal Bank Plaza')
    dist=math.hypot(east-230,south+225)
    residential=any(word in key.lower() for word in RESIDENTIAL)
    if residential or dist>1180:return
    if not (rbc or seed%5==1 or key in ('Commerce Court West', 'Scotia Plaza', 'Bay Adelaide West', 'Bay Adelaide East')):return
    solid=volume[...,3]>0
    padded=np.pad(solid,1)
    face_x=(~padded[1:-1,1:-1,:-2])|(~padded[1:-1,1:-1,2:])
    face_y=(~padded[1:-1,:-2,1:-1])|(~padded[1:-1,2:,1:-1])
    z,y,x=np.nonzero(solid&padded[2:,1:-1,1:-1]&(face_x|face_y))
    if not len(z):return
    ux=(x+.5)*unit;vy=(y+.5)*unit
    u=.9612*ux-.2756*vy;v=.2756*ux+.9612*vy
    wall_u=face_y[z,y,x];along=np.where(wall_u,u,v)
    floors=(z//max(1,round(3.9/unit))).astype(int)
    if rbc:
        # Gilded curtain wall panels remain visible on unoccupied storeys.
        # Derive specular bands in the glass instead of lighting the roof rim.
        material=raw[z,y,x].astype(float)
        profile=.5*material[:,0]+.35*material[:,1]+.15*material[:,2]
        spec=(np.cos((u+v*.23)*.16)>.45)*8
        wall=np.column_stack((28+.98*profile+spec,18+.71*profile+spec*.68,15+.35*profile+spec*.33))
        volume[z,y,x,:3]=np.minimum(255,wall).astype(np.uint8)
        volume[z,y,x,3]=255
    # Adjacent floors respond to the same tenant's light switch; larger
    # offices occupy either an entire floor or one continuous side of it.
    active=_hash(floors//2,0,seed^37816503)<(.43 if rbc else .37)
    single=_hash(floors,7,seed)<(.11 if rbc else .10)
    half=_hash(floors//2,14,seed)>.52
    position=np.where(wall_u,(u-u.min())/max(1.,np.ptp(u)),(v-v.min())/max(1.,np.ptp(v)))
    choice=_hash(floors//2,27,seed)>.5
    section=(~half)|(position>=.40)&choice|(position<=.60)&~choice
    # A secondary vertical bank of offices, typically two or three lit bays.
    bank=((along+seed%67)%97)<13
    stack=(np.mod(floors+seed%7,13)<5)&bank
    glazing=(np.mod(along+seed%9,9.8)<7.6)&(z%max(1,round(3.9/unit))==max(1,round(3.9/unit))-1)
    if unit>3:
        # Distant roof groups are sampled at four metres. Preserve a dark
        # spandrel between bright rows to keep the big windows distinct.
        glazing&=(z+seed%3)%2==1
    light=glazing & ((active|single)&section|stack) & (z*unit>=7)
    if not np.any(light):return
    energy=.79+.19*_hash(floors[light],0,seed^5617809)
    tint=(219,167,91) if rbc else ((211,189,148) if seed%3==0 else (176,190,185) if seed%3==1 else (238,190,135))
    volume[z[light],y[light],x[light],:3]=np.rint(energy[:,None]*np.array(tint)).astype(np.uint8)
    volume[z[light],y[light],x[light],3]=254


def _tower_wash(volume, raw, unit):
    # Ground-mounted fixtures light the projecting concrete faces strongly at
    # the feet. The shaded flank on each rib retains a cooler rose into the pod.
    solid=volume[...,3]!=0
    z,y,x=np.where(solid & (np.arange(len(volume))[:,None,None]*unit<342))
    c=raw[z,y,x];rose=(c[:,0]>48)&(c[:,0]>c[:,1]*1.1)&(c[:,2]>c[:,1])
    # Include the shaded concrete in the wash; its first-pass blue is a
    # separate material from the magenta edge and the elevator glazing.
    shade=np.all(c==[65,54,88],axis=1)
    take=(rose|shade)&(volume[z,y,x,3]!=254);z,y,x=z[take],y[take],x[take]
    if not len(z):return
    xx=x-(volume.shape[2]-1)/2; yy=y-(volume.shape[1]-1)/2
    theta=np.arctan2(yy,xx); side=.43+.57*np.clip((np.cos(theta+.9)+1)/2,0,1)
    elevation=z*unit/342
    strength=(1.-.40*elevation)*side
    rgb=np.column_stack((64+128*strength,26+49*strength,53+76*strength))
    volume[z,y,x,:3]=np.rint(rgb).astype(np.uint8)
    return volume


def grade_volume(volume,key,role,unit=1.,x=0.,y=0.):
    """Modify one writable ground-first RGBA voxel volume from the night bake."""
    raw=volume[...,:3].copy();emit=volume[...,3]==254
    if role=='block':
        far=np.clip((math.hypot(x-120,y+55)-390)/1000,0,1)
        gain=np.array((.89,.93,.99))*(1-far*np.array((.27,.24,.16)))
    elif role=='landmark':
        gain=(.95,.98,1.) if key in ANCHORS else (.79,.82,.87)
    elif role=='train': gain=(.81,.81,.83)
    elif role=='road':gain=(.65,.68,.73)
    else:gain=(.64,.69,.76)
    volume[...,:3]=_diffuse(raw,gain)
    if role=='block':
        # The soft downtown glow is tied to the city, not screen position.
        core=math.exp(-((x-290)/620)**2/2-((y+255)/540)**2/2)
        colour=volume[...,:3]
        colour[:]=np.minimum(255,colour.astype(np.int16)+np.rint(np.array((7,4,1))*core).astype(int)).astype(np.uint8)
        # Lift deep reflected glass into a legible middle value while leaving
        # the existing roof and lamp highlights at their own exposures.
        luma=.24*colour[...,0]+.66*colour[...,1]+.10*colour[...,2]
        shoulder=(12.-2.*far)*np.exp(-((luma-43.)/29.)**2)
        colour[:]=np.minimum(255,colour+shoulder[...,None]*(1.03,.96,.89)).astype(np.uint8)
        solid=volume[...,3]>0; roof=solid.copy();roof[:-1]&=~solid[1:]
        colour[roof]=np.minimum(255,colour[roof].astype(np.int16)+(4,8,14)).astype(np.uint8)
        _windows(volume,raw,key,unit,x,y)
        _office_floors(volume,raw,key,unit,x,y)
        return volume
    if np.any(emit):
        if key=='tower': factor=(1.,1.,1.)
        elif key=='station':factor=(1.,1.,.97)
        elif role in ('road','train'):factor=(.96,.95,.93)
        else:factor=(.76,.70,.66)
        volume[...,:3][emit]=(raw[emit]*factor).astype(np.uint8)
    if key=='hotel':
        z,y,x=np.nonzero(emit);col=raw[z,y,x]
        # Leave the rooftop lettering lit. Within the occupied hotel rooms a
        # whole window unit goes dark, including its lintel and sill lights.
        off=(z*unit>13)&(z*unit<108)&(col[:,0]<255)&(_hash((x//5)*13+y//5,z//5,67218033)>.47)
        volume[z[off],y[off],x[off]]=(15,24,33,255)
    if key=='tower':_tower_wash(volume,raw,unit)
    return volume


def transform_bake(source,destination):
    """Create a new bake with identical geometry and traffic registration."""
    source=Path(source);destination=Path(destination)
    if source.resolve()==destination.resolve():raise ValueError('Use a new destination to preserve the source bake')
    meta=json.loads((source/'district.json').read_text())
    if meta.get('edition')!='waterfront-night' or meta.get('lighting')=='midnight':
        raise ValueError('Input must be a first-pass waterfront night bake')
    destination.mkdir(parents=True,exist_ok=True)
    models={}
    for key,x,y,yaw,unit,ident,role,*_ in meta['objects']:
        models.setdefault(ident,(key,role,unit,x,y))
    for key,ident in meta['vehicles'].items():
        role='train' if key.startswith(('via-','up-','go-')) else 'road'
        models.setdefault(ident,(key,role,.32 if role=='train' else .128,0.,0.))
    for ident,args in models.items():
        vol=np.load(source/(ident+'.npy'))
        np.save(destination/(ident+'.npy'),grade_volume(vol,*args))
    np.save(destination/'atlas.npy',grade_ground(np.load(source/'atlas.npy')))
    shutil.copyfile(source/'cut.npy',destination/'cut.npy')
    meta['lighting']='midnight';meta['review_round']=3
    (destination/'district.json').write_text(json.dumps(meta))
    return destination


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('source',type=Path);args.add_argument('destination',type=Path)
    a=args.parse_args();print(transform_bake(a.source,a.destination))

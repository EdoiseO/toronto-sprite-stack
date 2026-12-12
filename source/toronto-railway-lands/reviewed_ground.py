"""Street, park and harbour art shared by the reviewed daylight and midnight editions."""
from functools import lru_cache
from pathlib import Path
import json
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from district_ground import read, _tree
from district_waterfront import (SIZE, WEST, NORTH, water_mask, _wet_surface,
                                boats, px, path_px, ROAD_WIDTH)
from district_blocks import building_at

@lru_cache(maxsize=1)
def planting_mask():
    mask=Image.new('L',SIZE); d=ImageDraw.Draw(mask)
    for _,rings in read('waterfront')['parks']:
        for i,ring in enumerate(rings):d.polygon(path_px(ring),fill=255 if i==0 else 0)
    for ring in read('ground_detail')['greens']:d.polygon(path_px(ring),fill=255)
    for width,points in read('ground_detail')['paths']:
        d.line(path_px(points),fill=0,width=max(5,width+4),joint='curve')
    for _,typ,points in read('waterfront')['roads']:
        if typ in ROAD_WIDTH:d.line(path_px(points),fill=0,width=ROAD_WIDTH[typ]+10,joint='curve')
    for points in read('ground_detail')['rails']:d.line(path_px(points),fill=0,width=9)
    return mask


def park_trees(existing):
    # Reuse actual tree survey positions in coherent plantings within mapped parks.
    occ=[(o[1],o[2]) for o in existing if o[0].startswith('street canopy')]
    rng=random.Random(3920); candidates=list(read('ground_detail')['tree']);rng.shuffle(candidates)
    mask=planting_mask();water=water_mask();result=[]
    for x,y in candidates:
        if not (-1170<x<1250 and -1070<y<1010):continue
        at=px((x,y))
        if not mask.getpixel(at) or water.getpixel(at) or building_at(x,y):continue
        if any((x-u)**2+(y-v)**2<43 for u,v in occ):continue
        occ.append((x,y));i=rng.randrange(4)
        result.append((f'street canopy {i}',x,y,rng.choice((0,90,180,270)),rng.choice((.68,.75,.82)),_tree(i)))
        if len(result)==200:break
    return result


def prepare_ground(arr):
    # Replace outlines and pale path strokes with ground materials. The rail
    # bed, stone plazas and road markings keep their original surveyed shape.
    parks=np.asarray(planting_mask());water=np.asarray(water_mask())
    for top in range(0,len(arr),90):
        band=arr[top:top+90];r,g,b=band.transpose(2,0,1).astype(np.int16)
        y,x=np.ogrid[top:top+len(band),:arr.shape[1]]
        daylight=(water[top:top+len(band)]==0)
        green=((g>r+6)&(g>b+5))&daylight
        carpet=(parks[top:top+len(band)]>0)&green
        patches=np.floor(2.5*np.sin(x*.075+2*np.sin(y*.047))+2*np.cos(y*.08+x*.012))
        rough=((x//4*17+y//3*7)%9==0)*2
        for j,c in enumerate((43,71,52)):
            band[...,j][carpet]=(c+patches+rough)[carpet].astype('uint8')
        # Keep the physical width of paths, kerbs and pavements but suppress
        # the earlier cartographic one-metre outline in the core texture.
        for src,dst in (((74,99,79),(46,73,53)),((160,158,150),(102,106,105)),
                        ((138,137,134),(102,103,98)),((103,115,109),(87,99,88)),
                        ((120,125,130),(96,100,103)),((133,134,138),(113,114,111)),
                        ((163,151,116),(136,128,102)),((62,72,83),(54,61,70))):
            pixel=(r==src[0])&(g==src[1])&(b==src[2])&daylight
            band[pixel]=dst


def finish_harbour(path):
    """Register reflected light with physical windows and boat cabins in the edited bake."""
    path=Path(path);meta=json.loads((path/'district.json').read_text());wet=np.asarray(_wet_surface())
    atlas=np.load(path/'atlas.npy',mmap_mode='r+')
    cut=np.load(path/'cut.npy',mmap_mode='r+');cut[wet>0]=128;cut.flush()
    lights=[]; rng=random.Random(811);shore=water_mask()
    # First find the emitting windows on facades close to the waterfront.
    for key,x,y,yaw,unit,vol,role,z,ident,*_ in meta['objects']:
        if role not in ('block','landmark') or not (-1500<x<1650 and 180<y<940):continue
        a=math.radians(yaw);c,s=math.cos(a),math.sin(a)
        v=np.load(path/(vol+'.npy'),mmap_mode='r');h,d,w=v.shape[:3]
        zz,yy,xx=np.where(v[:max(2,min(h,round(82/unit))),:,:,3]==254)
        if not zz.size:continue
        ix=np.argsort(zz)[::-1][::max(1,len(zz)//90)];chosen=[]
        for k in ix:
            rx=(xx[k]+.5-w/2)*unit;ry=(yy[k]+.5-d/2)*unit
            wx=x+c*rx-s*ry; wy=y+s*rx+c*ry; qx,qy=map(round,px((wx,wy)))
            if qx<110 or qy<110 or qx+110>=SIZE[0] or qy+110>=SIZE[1]:continue
            if not np.any(wet[qy-60:qy+100:6,qx-70:qx+70:6]):continue
            if any((wx-ax)**2+(wy-ay)**2<11**2 for ax,ay in chosen):continue
            col=v[zz[k],yy[k],xx[k],:3].astype(float); z=(zz[k]+.5)*unit
            lights.append([wx,wy,z,*col,0,rng.random()]);chosen.append((wx,wy))
            if len(chosen)>=4:break
    # Emitters on a subset of actual hulls, and on mapped shoreside lamp posts.
    for i,(x,y,ux,uy,length,tint) in enumerate(boats()):
        if i%5:continue
        wx,wy=x+WEST,y+NORTH; col=(245,182,109) if i%3 else (156,201,200)
        ix,iy=round(x),round(y); atlas[iy,ix]=col
        lights.append([wx,wy,1.8,*col,1,rng.random()])
    for x,y in read('ground_detail')['lamp']:
        ix,iy=map(round,px((x,y)))
        if not (-1400<x<1600 and 190<y<940) or shore.getpixel((ix,iy)):continue
        if not np.any(wet[iy-13:iy+15:2,ix-13:ix+15:2]):continue
        if any((x-r[0])**2+(y-r[1])**2<13**2 for r in lights):continue
        col=(216,150,85);atlas[iy,ix]=col;lights.append([x,y,5.5,*col,2,rng.random()])
    atlas.flush();meta['reflections']=lights;(path/'district.json').write_text(json.dumps(meta))
    return len(lights)


def harbour_water(path, night):
    """Paint open water around the actual wharves and modelled hulls in the reviewed edition."""
    path=Path(path)
    surface=_wet_surface()
    wet=np.asarray(surface)
    coast=np.asarray(surface.resize((SIZE[0]//8,SIZE[1]//8),Image.Resampling.BOX)
                     .filter(ImageFilter.GaussianBlur(2.6)).resize(SIZE,Image.Resampling.BILINEAR))
    atlas=np.load(path/'atlas.npy',mmap_mode='r+')
    for top in range(0,SIZE[1],80):
        band=atlas[top:top+80]; mask=wet[top:top+80]>0
        if not mask.any():continue
        y,x=np.ogrid[top:top+len(band),:SIZE[0]]
        shoal=(255.-coast[top:top+len(band)])/255.
        crest=np.sin(y*.30+x*.024+.79*np.sin(x*.11)+.8*np.sin(y*.07))
        break_up=np.cos(x*.174-y*.21)+np.sin(x*.054+y*.081)
        wave=(crest>.78)&(break_up>.75)
        cap=(crest>.962)&(break_up>1.69)
        swell=np.sin(y*.045+x*.016+1.2*np.sin(x*.024))
        deep,bank=((8,20,34),(25,39,48)) if night else ((43,74,90),(65,67,64))
        for k in range(3):
            value=deep[k]+shoal*bank[k]+swell*(1.5 if night else 3.)+wave*(2.+k if night else 7.+2*k)
            if not night:value=value+cap*(29+4*k)
            band[...,k][mask]=np.clip(value[mask],0,255).astype('uint8')
    atlas.flush()

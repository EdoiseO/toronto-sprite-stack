"""Render the Toronto sprite studies and export lossless, ground-first voxel atlases."""
import argparse
from dataclasses import dataclass
from functools import lru_cache
from importlib import import_module
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from graphics import ROOT, OUT, PAPER, MUTED, INK, LINE, font

sys.path.insert(0,str(ROOT.parent/'night-avenue'))
from avenue_raycast import cast

@dataclass(frozen=True)
class Site:
    key: str
    title: str
    module: str
    factory: str
    yaw: float = 0

SITES=(
    Site('tower','CN Tower','tower','model'),
    Site('stadium','Rogers Centre','ballpark','model'),
    Site('station','Union Station','station','model',-16.02),
    Site('aquarium','Ripley’s Aquarium','neighbours','aquarium'),
    Site('roundhouse','John Street Roundhouse','neighbours','roundhouse'),
    Site('hotel','Fairmont Royal York','station','royal_york',-16.02),
    Site('mtcc_north','Convention Centre North','convention','north'),
    Site('mtcc_south','Convention Centre South','convention','south'),
    Site('cbc','Canadian Broadcasting Centre','culture','cbc'),
    Site('concert','Roy Thomson Hall','culture','hall'),
)
ANGLES=(45,135,225,315)
DIRECTIONS=('Southeast','Northeast','Northwest','Southwest')
NEAREST=Image.Resampling.NEAREST
BACK='#192a38'
TEXT='#f6efdf'
SUB='#b9cad0'
HAIR='#405461'
COPPER='#efbe88'
SQUASH=.62

@lru_cache(None)
def data(site):
    m=import_module(site.module)
    v=getattr(m,site.factory)()
    if v.dtype!=np.uint8 or v.ndim!=4 or v.shape[3]!=4: raise ValueError(site.key)
    return v,tuple(getattr(m,'EMITTERS',()))

def sprite(site,yaw):
    v,lights=data(site)
    a=yaw+site.yaw
    raw,face,_,pivot=cast(v,a,squash=SQUASH)
    mask=raw[...,3]!=0
    xface=.94 if math.sin(math.radians(a))<0 else .78
    yface=.97 if math.cos(math.radians(a))<0 else .86
    ramps=np.array(((xface*.98,xface,xface*1.04),(yface*.99,yface,yface*1.02),(.99,1.,1.015)),np.float32)
    base=raw[...,:3]
    rgb=np.minimum(255,(base*ramps[face])).astype('uint8')
    # Flat three-face light keeps architectural forms crisp at the original grid.
    for c in lights:
        lit=mask&np.all(base==c,axis=-1)
        rgb[lit]=c
    alpha=Image.fromarray(mask.astype(np.uint8)*255)
    edge=np.array(alpha.filter(ImageFilter.MaxFilter(3)))>0
    rgb[edge&~mask]=(18,29,41)
    out=Image.fromarray(np.dstack((rgb,edge.astype('uint8')*255)))
    box=out.getbbox()
    if not box: raise ValueError(f'Empty model: {site.key}')
    return out.crop(box),(pivot[0]-box[0],pivot[1]-box[1])

def gradient(size,dark=(19,33,46),bright=(36,56,68)):
    w,h=size; yy,xx=np.ogrid[:h,:w]
    light=np.clip(.76-.30*((xx/w-.40)/.67)**2-.45*((yy/h-.40)/.72)**2,0,1)
    return Image.fromarray((np.array(dark)+light[...,None]*(np.array(bright)-dark)).astype(np.uint8))

def place(pic,site,yaw,rect,maximum,shadow=True):
    source,pivot=sprite(site,yaw)
    x,y,w,h=rect
    factor=min(maximum,w/source.width,h/source.height)
    iw,ih=round(source.width*factor),round(source.height*factor)
    l,t=x+(w-iw)//2,y+(h-ih)//2
    if shadow:
        vol,_=data(site)
        # Ground contact sampled from the actual footprint; detached roof edges get no blob.
        ground_y,ground_x=np.where((vol[:min(3,len(vol)),...,3]>0).any(axis=0))
        if len(ground_x):
            angle=math.radians(yaw+site.yaw); dx=ground_x+.5-vol.shape[2]/2;dy=ground_y+.5-vol.shape[1]/2
            gx=(np.cos(angle)*dx-np.sin(angle)*dy+pivot[0])*factor
            gy=(SQUASH*(np.sin(angle)*dx+np.cos(angle)*dy)+pivot[1])*factor
            mask=Image.new('L',(iw+32,ih+32)); pen=ImageDraw.Draw(mask)
            for i,j in zip(gx,gy): pen.rectangle((round(i)+16,round(j)+17,round(i+factor)+17,round(j+factor)+18),fill=135)
            mask=mask.filter(ImageFilter.GaussianBlur(max(1,factor*1.3)))
            pic.paste((6,17,26),(l-16,t-16,l+iw+16,t+ih+16),mask)
    sprite_im=source.resize((iw,ih),NEAREST)
    pic.paste(sprite_im,(l,t),sprite_im)

def hero():
    im=gradient((1450,1010)); d=ImageDraw.Draw(im)
    d.text((56,32),'TORONTO   /   RAILWAY LANDS',font=font(21,'bold'),fill=COPPER)
    d.text((52,67),'The tower, the dome and the station',font=font(64,'title'),fill=TEXT)
    d.line((56,161,1394,161),fill=HAIR,width=1)
    # Individual study scale preserves both the narrow antenna and the broad train shed.
    place(im,SITES[0],37,(55,191,455,677),2.0)
    place(im,SITES[1],22,(627,176,705,294),2.7)
    place(im,SITES[2],161,(583,566,765,291),3.1)
    for x,y,name,copy in [(64,879,'CN Tower','Three concrete supports lift the main pod.'),
                            (568,469,'Rogers Centre','The roof panels nest toward the north end.'),
                            (568,879,'Union Station','The Front Street colonnade screens the train shed.')]:
        d.text((x,y),name,font=font(39,'title'),fill=TEXT)
        d.text((x,y+54),copy,font=font(18),fill=SUB)
    d.line((543,190,543,955),fill=HAIR,width=1); d.line((568,555,1394,555),fill=HAIR,width=1)
    im.save(OUT/'Toronto landmarks.png',optimize=True)

def angle_sheet(sites,name):
    width,row=1500,273; header=170
    page=Image.new('RGB',(width,header+row*len(sites)+50),PAPER)
    pen=ImageDraw.Draw(page)
    pen.text((37,22),'TORONTO   /   SPRITE STUDIES',font=font(18,'bold'),fill=MUTED)
    pen.text((35,49),name,font=font(53,'title'),fill=INK)
    grid_left=329; cell=(width-38-grid_left)//4
    for c,view in enumerate(DIRECTIONS):
        pen.text((grid_left+cell*(c+.5),131),view,font=font(20,'bold'),fill=MUTED,anchor='ma')
    for r,site in enumerate(sites):
        y=header+r*row; pen.line((38,y,width-38,y),fill=LINE,width=1)
        words=site.title.split(); lines=[]; line=''
        for word in words:
            attempt=(line+' '+word).strip()
            if pen.textlength(attempt,font=font(32,'title'))>262 and line:
                lines.append(line); line=word
            else: line=attempt
        lines.append(line)
        pen.multiline_text((38,y+row/2), '\n'.join(lines),fill=INK,font=font(32,'title'),anchor='lm',spacing=1)
        field=gradient((4*cell,row-16))
        # Identical zoom for all views of one building.
        views=[sprite(site,a)[0].size for a in ANGLES]
        scale=min(3.1,(cell-15)/max(w for w,h in views),(row-38)/max(h for w,h in views))
        for c,angle in enumerate(ANGLES): place(field,site,angle,(c*cell,8,cell,row-32),scale)
        page.paste(field,(grid_left,y+8))
    page.save(OUT/(name+'.png'),optimize=True)

def elevations(v):
    def image(a,axis):
        mask=a[...,3]>0
        idx=mask.argmax(axis)
        out=np.take_along_axis(a,np.expand_dims(idx,axis)[...,None],axis=axis).squeeze(axis)
        return Image.fromarray(out)
    return {'top':image(v[::-1],0),'north':image(v,1).transpose(Image.Transpose.FLIP_TOP_BOTTOM).transpose(Image.Transpose.FLIP_LEFT_RIGHT),
            'south':image(v[:,::-1],1).transpose(Image.Transpose.FLIP_TOP_BOTTOM),
            'west':image(v,2).transpose(Image.Transpose.FLIP_TOP_BOTTOM),
            'east':image(v[:,:,::-1],2).transpose(Image.Transpose.FLIP_TOP_BOTTOM).transpose(Image.Transpose.FLIP_LEFT_RIGHT)}

def export_sprites():
    with TemporaryDirectory() as tmp:
        dest=Path(tmp); manifest={}
        for s in SITES:
            path=dest/s.key; path.mkdir()
            v,_=data(s); h,d,w=v.shape[:3]
            cols=math.ceil(math.sqrt(h*d/w)); rows=math.ceil(h/cols)
            tiles=np.zeros((cols*rows,d,w,4),np.uint8); tiles[:h]=v
            atlas=tiles.reshape(rows,cols,d,w,4).transpose(0,2,1,3,4).reshape(rows*d,cols*w,4)
            Image.fromarray(atlas).save(path/'stack.png',optimize=True)
            angles={}
            for a,label in zip(ANGLES,DIRECTIONS):
                img,p=sprite(s,a); img.save(path/(label.lower()+'.png'))
                angles[label.lower()]={'groundPivot':list(p),'size':list(img.size)}
            for label,img in elevations(v).items(): img.save(path/('local-'+label+'.png'))
            manifest[s.key]={'name':s.title,'voxelSizeXYZ':[w,d,h],'columns':cols,'rows':rows,
                   'modelYawDegrees':s.yaw,'groundFirst':True,'views':angles}
        (dest/'sprites.json').write_text(json.dumps(manifest,indent=2))
        (dest/'RESEARCH.md').write_bytes((ROOT/'RESEARCH.md').read_bytes())
        # Include the attributed OSM material used directly to shape the exterior sprites.
        (dest/'landmark-footprints.json').write_bytes((ROOT/'survey/landmarks.json').read_bytes())
        (dest/'README.txt').write_text('RGBA PNG voxel stacks. Slice z occupies column z % columns and row z // columns. Each slice is exactly width × depth as listed in sprites.json. z increases upwards. X increases toward local east, Y toward local south. modelYawDegrees rotates the local frame into the map. Local cardinal elevations use those unrotated model axes. Each oblique PNG has a groundPivot given from image top-left. Art sheets use individual scales.\n')
        with ZipFile(OUT/'Toronto sprite stacks.zip','w',ZIP_DEFLATED) as z:
            for p in sorted(dest.rglob('*')):
                if p.is_file(): z.write(p,p.relative_to(dest))

def turntables():
    import subprocess
    size=(1008,524)
    positions=((150,370,1.0),(478,330,1.95),(815,340,1.58))
    background=gradient(size)
    d=ImageDraw.Draw(background)
    for s,(x,_,_) in zip(SITES[:3],positions):
        d.text((x,471),s.title,font=font(30,'title'),fill=TEXT,anchor='ma')
    with TemporaryDirectory() as tmp:
        directory=Path(tmp)
        for i in range(96):
            image=background.copy()
            for s,(x,y,m) in zip(SITES[:3],positions):
                asset,pivot=sprite(s,22+360*i/96)
                scaled=asset.resize((round(asset.width*m),round(asset.height*m)),NEAREST)
                image.paste(scaled,(round(x-pivot[0]*m),round(y-pivot[1]*m)),scaled)
            image.save(directory/f'{i:03}.png',compress_level=1)
        out=OUT/'Landmark turntables.gif'
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate','12',
                        '-i',str(directory/'%03d.png'),'-filter_complex',
                        'split[a][b];[a]palettegen=max_colors=256[p];[b][p]paletteuse=dither=none',
                        '-loop','0',str(out)],check=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--turntables-only',action='store_true')
    args=parser.parse_args()
    OUT.mkdir(exist_ok=True)
    if not args.turntables_only:
        hero()
        angle_sheet(SITES[:5],'Tower and railway landmarks')
        angle_sheet(SITES[5:],'Front Street neighbours')
        export_sprites()
    turntables()

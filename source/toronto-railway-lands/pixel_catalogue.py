"""Publish a review sheet and a registered visual index of the Toronto voxel models."""
import argparse
import csv
from dataclasses import dataclass, field
import io
import json
import math
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image, ImageDraw

from graphics import ROOT, font
from landmark_proofs import SITES, cast
from district_trains import GO_CARS, VIA_CARS
from district_scene import Scene, tracking_camera

PAPER='#202e39'
PLATE='#2a3b49'
TYPE='#eee8dc'
SECONDARY='#b1c2cc'
RULE='#536673'
GOLD='#d5ad79'
DIVIDER='#344551'
LANDMARKS={s.key:s.title for s in SITES}
ROAD={'ivory':'Ivory sedan','teal':'Teal hatchback','taxi':'Taxi','coupe':'Coupe','wagon':'Station wagon',
      'delivery':'Delivery van','moving-truck':'Moving truck','tipper':'Dump truck','mixer':'Concrete mixer','farm-truck':'Farm truck'}
RAIL={'go-locomotive':'GO locomotive','go-coach':'GO bilevel coach','go-cab':'GO cab car','up-lit':'UP driving car · headlight',
      'up-marker':'UP driving car · marker','up-centre':'UP centre car','via-locomotive':'VIA Charger','via-coach':'VIA Venture coach','via-cab':'VIA cab car'}
PROPS={'lamp':'Street lamp','bench':'Bench','CNR 6213 display engine':'CNR 6213','Roundhouse water tower':'Water tower'}
GROUPS=('Landmarks','Passenger rail','Road vehicles','Streets and parks','Gardiner deck','Downtown buildings','Outer district')
ANGLES={'tower':32,'stadium':28,'station':155,'hotel':19,'roundhouse':-24,'concert':-27,'cbc':-24,
        'Royal Bank Plaza south / Royal Bank Plaza north':-42}

@dataclass
class Entry:
    key: str
    label: str
    role: str
    group: str
    model: str
    yaw: float = 0.
    locations: list = field(default_factory=list)
    source_keys: list = field(default_factory=list)
    code: str = ''

class NightSpriteStudio(Scene):
    """Use the film compositor for an isolated night sprite and its self-emission."""
    def __init__(self, bake):
        super().__init__(bake)
        self.street_lamps = None

    def base(self, camera):
        w, h = camera.size
        return np.zeros((h, w, 3), np.uint8)

    def actors(self, time):
        return ()

    def sprite(self, entry, volume, angle, slope):
        h, d, w = volume.shape[:3]
        radius = math.hypot(w, d)
        width = math.ceil(radius + h * .95) + 20
        height = math.ceil(radius * slope + h * 1.8) + 28
        baseline = height / 2 + h * .33
        east, south = entry.locations[0][:2] if entry.locations else (0., 0.)
        cam = tracking_camera(east,south,angle-entry.yaw,1.,slope,(width,height),baseline/height)
        self.vol['subject'] = volume
        self.objects = [(entry.key,east,south,entry.yaw,1.,'subject',entry.role,0.,1,radius/2,False)]
        image, owners, _ = self.frame(0.,cam,diagnostic=True)
        image.putalpha(Image.fromarray((owners==1).astype(np.uint8)*255))
        bounds = image.getbbox()
        if bounds is None:
            raise ValueError(f'Empty night projection of {entry.key}')
        return image.crop(bounds),(round(width/2)-bounds[0],round(baseline)-bounds[1])

class Catalogue:
    def __init__(self,bake):
        self.path=bake
        self.meta=json.loads((bake/'district.json').read_text())
        self.night_studio=(NightSpriteStudio(bake) if self.meta.get('lighting')=='midnight'
                           and self.meta.get('review_round',0)>=3 else None)
        self.ground=np.load(bake/'atlas.npy',mmap_mode='r')
        self.entries=[]; self.by_key={}; by_model={}
        for o in self.meta['objects']:
            key,east,south,yaw,unit,model,role,z,*_=o
            if role=='landmark': group='Landmarks'
            elif role=='block': group='Downtown buildings' if unit<3 else 'Outer district'
            elif key.startswith('Gardiner deck'):group='Gardiner deck'
            else:group='Streets and parks'
            label=LANDMARKS.get(key,PROPS.get(key,key))
            if key.startswith('street canopy '):label='Tree canopy '+str(1+int(key.rsplit(' ',1)[1]))
            if model not in by_model:
                by_model[model]=Entry(key,label,role,group,model,yaw)
                self.entries.append(by_model[model])
            entry=by_model[model]; entry.locations.append((east,south,yaw,unit,z));entry.source_keys.append(key)
            self.by_key[key]=entry
        for key,model in self.meta['vehicles'].items():
            rail=key.startswith(('go-','up-','via-'))
            entry=Entry(key,(RAIL if rail else ROAD).get(key,key),'train' if rail else 'road',
                        'Passenger rail' if rail else 'Road vehicles',model,source_keys=[key])
            if model in by_model: raise ValueError(f'Overlapping static and moving model {model}')
            self.entries.append(entry);self.by_key[key]=by_model[model]=entry
        self.entries.sort(key=lambda e:(GROUPS.index(e.group),int(e.model)))
        for i,entry in enumerate(self.entries,1):entry.code=f'{i:04d}'
        actual={p.stem for p in bake.glob('*.npy') if p.stem.isdigit()}
        if set(by_model)!=actual:raise ValueError('The visual index and baked model files do not match')

    def volume(self,e):return np.load(self.path/(e.model+'.npy'),mmap_mode='r')

    def view(self,key,angle=None):
        e=self.by_key[key]
        return self.projection(e,self.volume(e),camera_angle(e) if angle is None else angle,view_slope(e))[0]

    def projection(self,entry,volume,angle,slope):
        if self.night_studio:
            return self.night_studio.sprite(entry,volume,angle,slope)
        return projection(volume,angle,slope)

    def terrain(self,east,south,width,height):
        west,north,step=self.meta['ground'];x=round((east-west)/step);y=round((south-north)/step)
        l=x-width//2;t=y-height//2
        return Image.fromarray(self.ground[t:t+height,l:l+width])


def camera_angle(e):
    if e.role in ('train','road'):return -66.
    if e.group=='Streets and parks':return -46.
    return ANGLES.get(e.key,29)+e.yaw

def view_slope(e):return .49 if e.role in ('train','road') else .59

def projection(v,angle,slope):
    rgba,face,_,pivot=cast(v,angle,squash=slope)
    mask=rgba[...,3]!=0
    if not mask.any():raise ValueError('Empty projection')
    src=rgba[...,:3]
    gain=np.array((.82,.94,1.0))[face]
    gain[rgba[...,3]==254]=1
    rgb=np.rint(src*gain[...,None]).astype('uint8')
    im=Image.fromarray(np.dstack((rgb,255*mask.astype('uint8'))))
    bounds=im.getbbox()
    return im.crop(bounds),(pivot[0]-bounds[0],pivot[1]-bounds[1])

def fit(canvas,im,rect,maximum=10.):
    l,t,r,b=map(int,rect)
    k=min((r-l)/im.width,(b-t)/im.height,maximum)
    size=(max(1,round(k*im.width)),max(1,round(k*im.height)))
    tile=im.resize(size,Image.Resampling.NEAREST if k>=1 else Image.Resampling.LANCZOS)
    xy=(l+(r-l-size[0])//2,t+(b-t-size[1])//2)
    canvas.paste(tile,xy,tile if tile.mode=='RGBA' else None)


def small_text(pen,pos,string,size=19,fill=None,style='body',anchor=None):
    pen.text(pos,string,font=font(size,style),fill=fill or SECONDARY,anchor=anchor)


def two_lines(pen,text,x,y,w,sz,style='bold',fill=None):
    f=font(sz,style)
    if f.getlength(text)<=w:lines=[text]
    else:
        lines=[];current=''
        for word in text.split():
            adding=f'{current} {word}'.strip()
            if current and f.getlength(adding)>w:
                lines.append(current);current=word
            else:current=adding
        if current:lines.append(current)
    for j,line in enumerate(lines[:2]):
        if j==1 and len(lines)>2:
            line=line+'…'
            while f.getlength(line)>w:line=line[:-2]+'…'
        pen.text((x,y+j*(sz+1)),line,font=f,fill=fill or TYPE)


def band(im,y,title):
    d=ImageDraw.Draw(im); small_text(d,(47,y),title,28,TYPE,'bold'); x=65+font(28,'bold').getlength(title)
    d.line((x,y+23,im.width-46,y+23),fill=RULE,width=1)


def grid_row(im,cat,keys,y,height,labels=None,sz=20,maximum=8.):
    pen=ImageDraw.Draw(im);w=(im.width-88)/len(keys)
    for i,key in enumerate(keys):
        l=round(44+i*w);r=round(44+(i+1)*w)
        if i:pen.line((l,y+10,l,y+height-8),fill=DIVIDER)
        fit(im,cat.view(key),(l+12,y+4,r-12,y+height-58),maximum)
        two_lines(pen,(labels or {}).get(key,cat.by_key[key].label),l+14,y+height-48,r-l-23,sz)


def coupled(cat,cars):
    vols=[]
    for key,sign in cars:
        v=cat.volume(cat.by_key[key]);vols.append(v if sign==1 else v[:,::-1,::-1,:])
    vol=np.zeros((max(v.shape[0] for v in vols),sum(v.shape[1] for v in vols)+len(vols)-1,
                  max(v.shape[2] for v in vols),4),dtype='uint8')
    y=0
    for v in vols:
        h,d,w=v.shape[:3];vol[:h,y:y+d,:w]=v;y+=d+1
    return vol


def overview(cat):
    width,height=1700,2280
    im=Image.new('RGB',(width,height),PAPER);d=ImageDraw.Draw(im)
    small_text(d,(47,33),'TORONTO RAILWAY LANDS',21,GOLD,'bold')
    title='Toronto in daylight' if cat.meta.get('lighting')=='daylight' else 'Toronto at midnight'
    small_text(d,(43,58),title,78,TYPE,'title')
    small_text(d,(width-48,58),'PIXEL ART CATALOGUE',22,TYPE,'bold','ra')
    small_text(d,(width-48,96),f'{len(cat.entries):,} voxel models in the complete index',21,SECONDARY,'body','ra')
    d.line((46,162,width-46,162),fill=RULE,width=2)
    # Three principal forms are studied at individual scales so the deck, diamond
    # and colonnade remain legible on the same sheet.
    for key,label,caption,l,r in [('tower','CN Tower','Observation decks and antenna',47,379),
                              ('stadium','Rogers Centre','Open retractable roof',400,993),
                              ('station','Union Station','Front Street colonnade and train shed',1012,1653)]:
        d.rectangle((l,183,r,618),fill=PLATE)
        fit(im,cat.view(key),(l+20,202,r-20,514))
        small_text(d,(l+17,524),label,37,TYPE,'title');small_text(d,(l+17,579),caption,18)
    grid_row(im,cat,['aquarium','roundhouse','hotel','mtcc_north','mtcc_south','cbc','concert'],643,221,sz=19)
    band(im,892,'Surrounding buildings')
    tower_list=['Royal Bank Plaza south / Royal Bank Plaza north','Scotia Plaza','First Canadian Place','16 York','Queens Quay Terminal','TELUS Harbour / Scotiabank Arena / Air Canada Centre east facade']
    grid_row(im,cat,tower_list,948,258,{'Royal Bank Plaza south / Royal Bank Plaza north':'Royal Bank Plaza',tower_list[-1]:'TELUS Harbour and Scotiabank Arena'},sz=20)
    band(im,1218,'Passenger trains')
    up=(('up-marker',-1),('up-centre',1),('up-lit',1))
    for i,(title,cars) in enumerate((('GO Transit',GO_CARS),('UP Express',up),('VIA Rail',VIA_CARS))):
        l=round(46+i*(width-92)/3);r=round(46+(i+1)*(width-92)/3)
        if i:d.line((l,1276,l,1450),fill=DIVIDER)
        engine=cat.by_key[cars[0][0]]
        fit(im,cat.projection(engine,coupled(cat,cars[:2]),-72,.43)[0],(l+12,1275,r-12,1372),4)
        fit(im,cat.projection(engine,coupled(cat,cars),-90,.25)[0],(l+13,1383,r-13,1413),2)
        small_text(d,(l+14,1428),title,23,TYPE,'bold')
    band(im,1484,'Road vehicles')
    grid_row(im,cat,list(ROAD),1540,158,sz=18,maximum=5)
    band(im,1715,'Street and park details')
    details=['Rod Robbie Bridge','SkyWalk span 1','CNR 6213 display engine','Roundhouse water tower','street canopy 0','lamp','bench']
    grid_row(im,cat,details,1766,193,{'SkyWalk span 1':'SkyWalk bridge span'},18,6)
    band(im,1970,'Ground and waterfront')
    swatches=[('Union rail corridor',110,-102,230,90),('Roundhouse Park',85,124,235,90),('Queens Quay slips',480,436,244,90),('Lake Ontario',190,720,224,90)]
    for i,(label,x,y,w,h) in enumerate(swatches):
        left=round(47+i*(width-92)/4);right=round(47+(i+1)*(width-92)/4)-12
        sw=cat.terrain(x,y,w,h).resize((right-left,120),Image.Resampling.NEAREST);im.paste(sw,(left,2024))
        small_text(d,(left,2158),label,20,TYPE,'bold')
    d.line((47,2213,width-46,2213),fill=RULE)
    small_text(d,(47,2229),'Individual models enlarged for inspection. Terrain excerpts are north-up.',20)
    return im



def _row_group(d,x,y,w,title,n):
    small_text(d,(x,y),title,31,TYPE,'bold')
    x0=round(x+font(31,'bold').getlength(title)+19)
    small_text(d,(x0,y+9),f'{n:,} models',19,GOLD)
    x0+=round(font(19).getlength(f'{n:,} models')+20)
    d.line((x0,y+24,w-38,y+24),fill=RULE)


def cell(canvas,sprite,e,rect,small):
    x,y,w,h=rect;pen=ImageDraw.Draw(canvas)
    caption=45 if small else 64
    pen.line((x+4,y+2,x+w-6,y+2),fill=DIVIDER)
    fit(canvas,sprite,(x+8,y+8,x+w-8,y+h-caption-5),6 if small else 9)
    small_text(pen,(x+6,y+h-caption),e.code,11 if small else 14,GOLD,'mono')
    caption_x=x+(41 if small else 57)
    two_lines(pen,e.label,caption_x,y+h-caption-2,w-(caption_x-x)-7,13 if small else 18,'body')


def orthographic(volume,view):
    # Ray order is near to far. Remaining axes become image rows and columns.
    if view=='Top': rays=volume[::-1]
    elif view=='+Y':rays=volume[::-1,::-1].transpose(1,0,2,3)
    elif view=='+X':rays=volume[::-1,::-1,::-1].transpose(2,0,1,3)
    else:rays=volume[::-1,:,::-1].transpose(1,0,2,3)
    seen=rays[...,3]!=0
    indices=seen.argmax(axis=0)
    first=np.take_along_axis(rays,indices[None,:,:,None],axis=0)[0].copy()
    first[...,3]=255*seen.any(axis=0)
    image=Image.fromarray(first);return image.crop(image.getbbox())


def elevations(cat):
    w,h=1700,2075;im=Image.new('RGB',(w,h),PAPER);pen=ImageDraw.Draw(im)
    small_text(pen,(46,28),'TORONTO RAILWAY LANDS',20,GOLD,'bold')
    small_text(pen,(42,57),'Landmark model views',61,TYPE,'title')
    small_text(pen,(46,142),'One scale per landmark. Elevations follow the local axes of the model.',22)
    labels=[('Top','Plan'),('+Y','Elevation  /  +Y'),('+X','Elevation  /  +X'),('-Y','Elevation  /  −Y')]
    left=337;cw=(w-48-left)/4
    for i,(_,label) in enumerate(labels):small_text(pen,(left+i*cw+cw/2,195),label,22,TYPE,'bold','ma')
    entries=[e for e in cat.entries if e.role=='landmark']
    for row,e in enumerate(entries):
        y=241+row*177;pen.line((47,y,w-47,y),fill=RULE)
        two_lines(pen,e.label,48,y+40,260,25,'bold')
        v=cat.volume(e);small_text(pen,(48,y+112),f'{v.shape[2]} × {v.shape[1]} × {v.shape[0]} voxels',17)
        poses=[orthographic(v,tag) for tag,_ in labels]
        factor=min((cw-20)/max(i.width for i in poses),145/max(i.height for i in poses),5.)
        for i,pic in enumerate(poses):fit(im,pic,(left+i*cw,y+11,left+(i+1)*cw,y+162),factor)
    d=ImageDraw.Draw(im);d.line((47,h-49,w-47,h-49),fill=RULE)
    small_text(d,(47,h-39),'Dimensions list X, Y and Z in source voxels. Union Station’s Front Street entrance faces −Y. The Royal York entrance faces +Y.',17)
    return im


def png_bytes(im):
    with io.BytesIO() as stream:
        im.save(stream,format='PNG',compress_level=4);return stream.getvalue()


def complete(cat,out):
    grouped={g:[e for e in cat.entries if e.group==g] for g in GROUPS}
    cols=24;cw,ch=192,145;left=40
    w=left*2+cols*cw; y=465
    height=y+sum(61+math.ceil(len(grouped[g])/cols)*ch+22 for g in GROUPS)+77
    master=Image.new('RGB',(w,height),PAPER);pen=ImageDraw.Draw(master)
    small_text(pen,(left,25),'TORONTO RAILWAY LANDS',26,GOLD,'bold')
    small_text(pen,(left-4,64),'The complete sprite sheet',72,TYPE,'title')
    small_text(pen,(left,173),f'{len(cat.entries):,} distinct voxel models and one continuous ground painting. Each sprite is enlarged independently.',27)
    ground_array=cat.ground;w0,n0,step=cat.meta['ground'];ground=Image.fromarray(ground_array)
    # Give the single map a place in the catalogue alongside its building solids.
    small_text(pen,(left,267),'Ground painting',30,TYPE,'bold')
    small_text(pen,(left,321),f'{ground_array.shape[1]:,} × {ground_array.shape[0]:,} pixels',21);small_text(pen,(left,355),'North-up  /  1 metre per pixel',21)
    full=ground.copy();full.thumbnail((375,210),Image.Resampling.BOX);master.paste(full,(left+330,232))
    patches=(('Rail corridor',110,-102,362,125),('Roundhouse Park',85,124,362,125),('Waterfront',480,440,360,125),('Lake Ontario',190,720,360,125))
    for i,(label,x,gy,wx,hy) in enumerate(patches):
        xx=left+640+i*602;master.paste(cat.terrain(x,gy,wx,hy).resize((536,161),Image.Resampling.NEAREST),(xx,237));small_text(pen,(xx,405),label,19)
    small_text(pen,(w-left,64),'VISUAL INDEX',30,GOLD,'bold','ra')
    small_text(pen,(w-left,114),'Numbers match the page and sprite inventory.',24,SECONDARY,'body','ra')
    # The multipage edition retains the same asset numbers and includes individual
    # alpha PNGs and ground pivots, so a reviewer can inspect any sprite directly.
    with tempfile.TemporaryDirectory(dir=out) as temp:
        work=Path(temp);zip_path=work/'Toronto sprite archive.zip'
        indices=io.StringIO(newline='');index=csv.writer(indices);index.writerow(('asset','category','label','source key','volume','width_x','depth_y','height_z','view_yaw_deg','ground_squash','anchor_x','anchor_y','static_instances','units_m_per_voxel','page','sprite'))
        locations=io.StringIO(newline='');loc=csv.writer(locations);loc.writerow(('asset','model key','east_m','south_m','yaw_deg','metres_per_voxel','base_height_m'))
        pages=0;seen=set();tile_w,tile_h=285,209;page_cols=7;page_rows=5;page_cap=page_cols*page_rows
        with ZipFile(zip_path,'w',compression=ZIP_DEFLATED,compresslevel=2) as z:
            z.writestr('Terrain/Toronto ground.png',png_bytes(ground));z.writestr('Toronto sprite studies.png', (out/'Toronto sprite studies.png').read_bytes())
            ortho=elevations(cat);ortho.save(out/'Landmark model views.png');z.writestr('Landmark model views.png',(out/'Landmark model views.png').read_bytes())
            for g,entries in grouped.items():
                _row_group(pen,left,y,w,g,len(entries));y+=61
                for k,e in enumerate(entries):
                    if k%page_cap==0:
                        pages+=1;page_name=f'Inspection pages/{pages:02d} - {g}.png'
                        page=Image.new('RGB',(tile_w*page_cols+80,tile_h*page_rows+210),PAPER);pp=ImageDraw.Draw(page)
                        small_text(pp,(39,20),'TORONTO RAILWAY LANDS',20,GOLD,'bold')
                        small_text(pp,(37,49),g,52,TYPE,'title')
                        small_text(pp,(page.width-41,40),f'{pages:02d}',32,TYPE,'mono','ra')
                        small_text(pp,(39,123),f'Assets {e.code}–{entries[min(len(entries)-1,k+page_cap-1)].code}  ·  Isolated views shown at individual scales',19)
                    v=cat.volume(e);slope=view_slope(e);angle=camera_angle(e)
                    image,pivot=cat.projection(e,v,angle,slope)
                    assert e.model not in seen and image.getbbox() is not None,e.model
                    seen.add(e.model);sprite_path=f'Sprites/{e.code}.png';z.writestr(sprite_path,png_bytes(image))
                    units=sorted({i[3] for i in e.locations}) if e.locations else ([.32] if e.role=='train' else [.128])
                    index.writerow((e.code,e.group,e.label,e.key,e.model,*v.shape[2::-1],round(angle,5),slope,*pivot,len(e.locations),' | '.join(f'{v:.5g}' for v in units),page_name,sprite_path))
                    for key,coordinates in zip(e.source_keys,e.locations):loc.writerow((e.code,key,*[round(f,5) for f in coordinates]))
                    cell(master,image,e,(left+k%cols*cw,y+k//cols*ch,cw,ch),True)
                    n=k%page_cap;cell(page,image,e,(40+n%page_cols*tile_w,162+(n//page_cols)*tile_h,tile_w,tile_h),False)
                    if n==page_cap-1 or k==len(entries)-1:
                        z.writestr(page_name,png_bytes(page))
                y+=math.ceil(len(entries)/cols)*ch+22
            assert len(seen)==len(cat.entries)
            z.writestr('Model inventory.csv',indices.getvalue());z.writestr('Static placements.csv',locations.getvalue())
            lighting=('Night edition. The isometric sprites use the film renderer with its directional shading and each model’s own emitted light. Moving headlight pools and lights from nearby objects appear in the scene.'
                      if cat.night_studio else 'Daylight edition. The isometric sprites use the baked daylight materials in a neutral studio light.')
            readme=f'''# Toronto Railway Lands pixel art\n\n{lighting}\n\n{len(seen):,} different baked voxel volumes appear once each in the numbered inspection pages and as transparent PNGs. The downtown and outer building models include compound volumes and groups of nearby footprints. Static placements lists each appearance of a repeated model. Vehicle counts in that table are zero because their positions change with time.\n\nModel inventory.csv pairs each number with its source name, dimensions and viewing direction. The transparent sprite ground anchor is measured from the upper left of the cropped PNG. It refers to the centre of the ground plane of the original voxel volume.\n\nThe ground painting contains parks, roads, rails, piers, boats and lake reflections in a single {ground_array.shape[1]:,} × {ground_array.shape[0]:,} north-up image at {step:g} metre per pixel. The top left is {abs(w0):g} m west and {abs(n0):g} m north of the CN Tower survey origin. All lighting and traffic timing in this Toronto art study are illustrative.\n\nContains information licensed under the Open Government Licence – Toronto. Additional geometry © OpenStreetMap contributors, ODbL. [Toronto licence](https://open.toronto.ca/open-data-licence/) · [OpenStreetMap licence](https://www.openstreetmap.org/copyright)\n'''
            z.writestr('Reading the catalogue.md',readme)
        pen.line((left,y+2,w-left,y+2),fill=RULE);small_text(pen,(left,y+17),'Map data © OpenStreetMap contributors and City of Toronto, Open Government Licence – Toronto.',19)
        master.save(work/'All Toronto sprites.png',compress_level=6,dpi=(220,220));(work/'All Toronto sprites.png').replace(out/'All Toronto sprites.png');zip_path.replace(out/zip_path.name)
    print(f'{len(seen)} distinct voxel sprites, {pages} inspection pages, 1 native-resolution terrain raster',flush=True)

def main():
    global PAPER,PLATE,TYPE,SECONDARY,RULE,GOLD,DIVIDER
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('bake',type=Path);p.add_argument('--output',type=Path,default=ROOT/'midnight-review');p.add_argument('--overview-only',action='store_true');args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True);cat=Catalogue(args.bake)
    if cat.meta.get('lighting')=='daylight':
        PAPER,PLATE,TYPE,SECONDARY='#e6e5de','#d1d6d3','#1c2d37','#465760'
        RULE,GOLD,DIVIDER='#93a09f','#81572e','#bcc5c2'
    overview(cat).save(args.output/'Toronto sprite studies.png',dpi=(200,200));print('Saved overview',flush=True)
    if not args.overview_only: complete(cat,args.output)

if __name__=='__main__':main()

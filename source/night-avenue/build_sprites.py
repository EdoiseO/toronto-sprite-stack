"""Build the standalone Night Avenue approval set. Requires NumPy and Pillow."""
import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from avenue_skyline import BUILDING_LABELS, NEW_BUILDINGS
from buildings import BUILDING_EMITTERS, building_model
from vehicles import VEHICLE_EMITTERS, vehicle_model
from props import PROP_EMITTERS, prop_model
from details import DETAILS, DETAIL_EMITTERS
from studio import CREAM, MIDNIGHT, orthos, project

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'sprites'
REV=ROOT/'review'
ANG=-22.5
ROWS=[
    [('bathhouse','Tile-roof bathhouse'),('theater','Deco theater'),('apartments','Balcony apartments')],
    [('warehouse','Sawtooth warehouse'),('rowhouse','Tiled rowhouse'),('tankhouse','Tank house'),('shop','Corner shop')],
    [('tree','Street tree'),('blossom','Flowering cherry'),('lantern','Streetlamp'),('pole','Utility pole'),
     ('vending','Vending machine'),('bike','City bicycle'),('crates','Delivery crates')],
    [('ivory','Ivory sedan'),('taxi','Taxi'),('coupe','Red coupe'),('wagon','Night-blue wagon'),
     ('delivery','Delivery van'),('teal','Teal hatchback')],
    [('cistern','Copper water tank'),('condenser','Roof condenser'),('skylight','Lit skylight'),
     ('vent','Steam vent'),('bath-sign','Bathhouse sign')],
    [('wire','Wire span'),('asphalt','Road marking'),('sidewalk','Curb and drain'),('courtyard','Garden stepping stones'),('balcony','Balcony railing')],
]
skyline = list(BUILDING_LABELS.items())
SKYLINE_ROWS = [skyline[:3], skyline[3:]]
ALL_ROWS = ROWS[:2]+SKYLINE_ROWS+ROWS[2:]
BUILD={k for row in ROWS[:2] for k,_ in row}
VEHICLES={k for k,_ in ROWS[3]}
LABELS=dict(v for row in ALL_ROWS for v in row)


def construct(k):
    if k in NEW_BUILDINGS:return NEW_BUILDINGS[k](), BUILDING_EMITTERS
    if k in BUILD:return building_model(k), BUILDING_EMITTERS
    if k in VEHICLES:return vehicle_model(k), VEHICLE_EMITTERS
    if k in DETAILS:return DETAILS[k](),DETAIL_EMITTERS
    return prop_model(k), PROP_EMITTERS


def font(size):
    return ImageFont.load_default(size=size)


def lineup(data,mode,rows=ALL_ROWS,width=1160,step=None):
    dark=mode=='night'
    bg=MIDNIGHT if dark else CREAM
    scales=[3,3,3,3,3,3]
    bands=[]
    for ind,row in enumerate(rows):
        scale=scales[min(ind,len(scales)-1)]
        pics=[]
        for k,name in row:
            # The rotation board keeps the pivot fixed by using a shared crop per asset.
            view=4 if dark and k in ('coupe','wagon','delivery') else 0
            r=data[k][view if step is None else step]
            pic=getattr(r,mode)
            trim=pic.getbbox()
            if trim and step is None:
                diff=np.max(abs(np.asarray(pic).astype(int)-np.array(bg)),axis=2)>3
                y,x=np.where(diff)
                pic=pic.crop((max(0,x.min()-2),max(0,y.min()-2),min(pic.width,x.max()+3),min(pic.height,y.max()+3)))
            pics.append((name,pic))
        col=(width-32)/len(row)
        scale=min(scale,max(1,int((col-12)//max(p.width for _,p in pics))))
        height=max(p.height for _,p in pics)*scale+50
        bands.append((pics,col,scale,height))
    canvas=Image.new('RGB',(width,24+sum(b[3] for b in bands)),bg)
    pen=ImageDraw.Draw(canvas);top=16
    for pics,col,scale,height in bands:
        for j,(name,pic) in enumerate(pics):
            x=int(16+(j+.5)*col)
            big=pic.resize((pic.width*scale,pic.height*scale),Image.Resampling.NEAREST)
            y=top+(height-38-big.height)//2
            canvas.paste(big,(x-big.width//2,y))
            pen.text((x,top+height-23),name,font=font(17),
                     fill=(181,192,210) if dark else (62,63,73),anchor='mm')
        top+=height
    return canvas


def sheet(rows,bg=CREAM):
    cols=len(rows[0])
    panels=[p for row in rows for _,p in row]
    scale=max(3,min(7,330//max(max(im.size) for im in panels)))
    w=max(p.width for p in panels)*scale+24
    h=max(p.height for p in panels)*scale+47
    out=Image.new('RGB',(cols*w,len(rows)*h),bg);draw=ImageDraw.Draw(out)
    for j,row in enumerate(rows):
        for i,(label,pic) in enumerate(row):
            im=pic.resize((pic.width*scale,pic.height*scale),Image.Resampling.NEAREST)
            xy=(i*w+(w-im.width)//2,j*h+(h-28-im.height)//2)
            out.paste(im,xy,im if 'A' in im.getbands() else None)
            draw.text((i*w+w//2,(j+1)*h-16),label,font=font(17),fill=(63,65,74),anchor='mm')
    return out


def skyline_sheet(data):
    """Architecture at a single voxel scale, with every ground pivot level within its row."""
    scale = 3
    margin = 25
    boards = [[(name,data[k][0]) for k,name in row] for row in SKYLINE_ROWS]
    radius = max(max(render.pivot[0],render.night.width-render.pivot[0])
                 for row in boards for _,render in row)
    cell_width = 2*radius*scale+14
    heights = []
    for row in boards:
        above = max(render.pivot[1] for _,render in row)
        below = max(render.night.height-render.pivot[1] for _,render in row)
        heights.append((above*scale,below*scale))
    label_space = 48
    gutter = 8
    width = margin*2+len(boards[0])*cell_width
    height = margin*2+sum(above+below+label_space for above,below in heights)+gutter
    canvas = Image.new('RGB',(width,height),MIDNIGHT)
    draw = ImageDraw.Draw(canvas)
    row_top = margin
    for row,(above,below) in zip(boards,heights):
        baseline = row_top+above
        for column,(label,render) in enumerate(row):
            center = margin+round((column+.5)*cell_width)
            x = center-render.pivot[0]*scale
            y = baseline-render.pivot[1]*scale
            art = render.night.resize((render.night.width*scale,render.night.height*scale),
                                      Image.Resampling.NEAREST)
            canvas.paste(art,(x,y))
            draw.text((center,baseline+below+12),label,font=font(23),
                      fill=(210,216,225),anchor='mt')
        row_top = baseline+below+label_space+gutter
    return canvas


def build(new_buildings_only=False):
    for p in (OUT/'stacks',OUT/'cutouts',REV/'four-views',REV/'eight-angles',REV/'groups',REV/'night-cutouts'):
        p.mkdir(parents=True,exist_ok=True)
    manifest_path=OUT/'manifest.json'
    if new_buildings_only:
        manifest=json.loads(manifest_path.read_text())
    else:
        manifest={'layout':'Ground slice first, increasing left to right. +Y is front.',
                  'previewYawDegrees':ANG,'groundSquash':.72,'pixelsPerHeightVoxel':1,'assets':{}}
    entries=manifest['assets']
    data={}
    labels=BUILDING_LABELS if new_buildings_only else LABELS
    for k,name in labels.items():
        vol,emit=construct(k)
        assert vol.dtype==np.uint8 and vol.ndim==4 and vol.shape[-1]==4 and vol[...,3].any()
        h,d,w=vol.shape[:3]
        side=max(w,d)
        padded=np.zeros((h,side,side,4),np.uint8)
        x,y=(side-w)//2,(side-d)//2
        padded[:,y:y+d,x:x+w]=vol
        Image.fromarray(np.concatenate(padded,axis=1)).save(OUT/'stacks'/f'{k}.png')
        entries[k]={'label':name,'modelSizeXYZ':[w,d,h],'slices':h,'width':side,'height':side,
                    'leftPadding':x,'topPadding':y}
        dimensions={key:entries[k][key] for key in ('slices','width','height')}
        (OUT/'stacks'/f'{k}.png.json').write_text(json.dumps(dimensions)+'\n')
        checks=orthos(vol)
        sheet([[('Top',checks[0]),('Side',checks[1])],[('Front',checks[2]),('Back',checks[3])]]).save(REV/'four-views'/f'{k}.png')
        data[k]=[project(vol,ANG+i*45,emit,k in VEHICLES) for i in range(8)]
        entries[k]['cutoutGroundPivotXY']=list(data[k][0].pivot)
        data[k][0].night.save(REV/'night-cutouts'/f'{k}.png')
        data[k][0].sprite.save(OUT/'cutouts'/f'{k}.png')
        angles=[(f'{(ANG+i*45)%360:g}°',r.paper) for i,r in enumerate(data[k])]
        sheet([angles[:4],angles[4:]]).save(REV/'eight-angles'/f'{k}.png')
    temporary=manifest_path.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(manifest,indent=2)+'\n')
    temporary.replace(manifest_path)
    city=ROOT/'city'
    city.mkdir(exist_ok=True)
    skyline_sheet(data).save(city/'night-avenue-buildings.png')
    if new_buildings_only:
        return
    lineup(data,'paper').save(REV/'sprite-lineup.png')
    lineup(data,'night').save(REV/'night-lighting.png')
    for group,rows in [('buildings',ROWS[:2]+SKYLINE_ROWS),('street',ROWS[2:3]),('cars',ROWS[3:4]),('details',ROWS[4:])]:
        lineup(data,'paper',rows).save(REV/'groups'/f'{group}.png')
    # All models rotate in isolation, with equal screen space across the eight frames.
    from dataclasses import replace
    for k,turns in data.items():
        left=max(v.pivot[0] for v in turns);above=max(v.pivot[1] for v in turns)
        right=max(v.paper.width-v.pivot[0] for v in turns)
        below=max(v.paper.height-v.pivot[1] for v in turns)
        for i,v in enumerate(turns):
            canvas=Image.new('RGB',(left+right,above+below),CREAM)
            canvas.paste(v.paper,(left-v.pivot[0],above-v.pivot[1]))
            turns[i]=replace(v,paper=canvas)
    frames=[lineup(data,'paper',step=i) for i in range(8)]
    frames[0].save(REV/'turn-check.gif',save_all=True,append_images=frames[1:],duration=700,loop=0,disposal=2)
    bundle()


def bundle():
    with ZipFile(ROOT/'night-avenue-sprites.zip','w',compression=ZIP_DEFLATED) as archive:
        for path in [*sorted(ROOT.glob('*.py')),ROOT/'concept.png',*sorted(OUT.rglob('*')),*sorted(REV.rglob('*'))]:
            if path.is_file():archive.write(path,path.relative_to(ROOT))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--new-buildings-only',action='store_true',
                        help='Add or refresh the six skyline assets and their review sheet.')
    build(parser.parse_args().new_buildings_only)

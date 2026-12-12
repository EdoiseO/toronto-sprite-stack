"""Export the truck approval sheet and standalone assets, independently of the city traffic."""
import json
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

from studio import CREAM, SQUASH, project
from vehicles import VEHICLE_EMITTERS, vehicle_model


ROOT = Path(__file__).resolve().parent
PAPER = tuple(CREAM)
INK = (46,43,49)
MUTED = (102,96,93)
RULE = (212,204,194)
# +Y is the nose; a negative yaw shows the far side extending behind the cab.
HERO = -58.0
VIEWS = ((HERO,'Front three-quarter'),(58.,'Other front side'),
         (122.,'Rear three-quarter'),(-122.,'Other rear side'))
LABELS = {
    'moving-truck':'Moving truck',
    'semi':'Tractor-trailer',
    'tipper':'Dump truck',
    'mixer':'Concrete mixer',
    'recovery':'Recovery truck',
    'farm-truck':'Farm truck',
}


def lettering(size, bold=False):
    try:
        return ImageFont.truetype('Avenir Next.ttc',size,index=2 if bold else 7)
    except OSError:
        return ImageFont.load_default(size=size)


@dataclass
class Proof:
    key: str
    label: str
    volume: np.ndarray
    turns: list


def paper_crop(render):
    """Trim proof paper around its shadow while retaining the ground origin."""
    background = Image.new('RGB',render.paper.size,PAPER)
    box = ImageChops.difference(render.paper,background).getbbox()
    x,y,_,_ = box
    return render.paper.crop(box), (render.pivot[0]-x,render.pivot[1]-y)


def paint_at(canvas, pic, pivot, center, baseline, scale):
    big = pic.resize((pic.width*scale,pic.height*scale),Image.Resampling.NEAREST)
    canvas.paste(big,(round(center-pivot[0]*scale),round(baseline-pivot[1]*scale)))


def hero_sheet(proofs,sedan):
    scale, margin = 4, 44
    groups = [proofs[i:i+2] for i in range(0,len(proofs),2)]
    pics = {proof.key:paper_crop(proof.turns[0]) for proof in proofs}
    radius = max(max(pivot[0],pic.width-pivot[0]) for pic,pivot in pics.values())
    col_width = max(468,2*scale*radius+44)
    width = 2*margin + 2*col_width
    car,pivot = paper_crop(sedan)
    header = car.height*scale+38
    sizes = []
    for row in groups:
        above = max(pics[p.key][1][1] for p in row)*scale
        below = max(pics[p.key][0].height-pics[p.key][1][1] for p in row)*scale
        sizes.append((above,below))
    height = header + sum(above+below+99 for above,below in sizes) + 16
    canvas = Image.new('RGB',(width,height),PAPER)
    d = ImageDraw.Draw(canvas)
    d.text((margin,header//2),'Night Avenue trucks',font=lettering(41,True),fill=INK,anchor='lm')
    car_right = width-margin-10
    car_x = car_right-scale*(car.width-pivot[0])
    paint_at(canvas,car,pivot,car_x,19+pivot[1]*scale,scale)
    d.text((car_x-scale*pivot[0]-22,header//2),'Sedan for scale',font=lettering(20),fill=MUTED,anchor='rm')
    d.line((margin,header-1,width-margin,header-1),fill=RULE,width=2)
    y = header
    for row_number,(row,(above,below)) in enumerate(zip(groups,sizes)):
        baseline = y+24+above
        for col,proof in enumerate(row):
            pic,pivot = pics[proof.key]
            center = margin+col_width*(col+.5)
            paint_at(canvas,pic,pivot,center,baseline,scale)
            d.text((center,baseline+below+14),proof.label,font=lettering(26,True),
                   fill=INK,anchor='mt')
        y += above+below+99
        if row_number+1<len(groups):
            d.line((margin,y,width-margin,y),fill=RULE)
    return canvas


def angles_sheet(proofs):
    scale = 2
    tile_width = max(paper_crop(r)[0].width for p in proofs for r in p.turns)*scale+40
    margin, label_width, header = 30, 164, 84
    width = margin*2+label_width+4*tile_width
    layout=[]
    for proof in proofs:
        pics=[paper_crop(r) for r in proof.turns]
        above=max(pivot[1] for pic,pivot in pics)*scale
        below=max(pic.height-pivot[1] for pic,pivot in pics)*scale
        layout.append((proof,pics,above,below))
    height = header+sum(above+below+28 for _,_,above,below in layout)+16
    canvas=Image.new('RGB',(width,height),PAPER)
    draw=ImageDraw.Draw(canvas)
    draw.text((margin,32),'Truck angles',font=lettering(26,True),fill=INK,anchor='lm')
    for i,(_,name) in enumerate(VIEWS):
        center=margin+label_width+tile_width*(i+.5)
        draw.text((center,54),name,font=lettering(18),fill=MUTED,anchor='mm')
    top=header
    for proof,pics,above,below in layout:
        draw.line((margin,top-1,width-margin,top-1),fill=RULE)
        baseline=top+13+above
        draw.text((margin,top+(above+below)/2+11),proof.label,
                  font=lettering(20,True),fill=INK,anchor='lm')
        for i,(pic,pivot) in enumerate(pics):
            center=margin+label_width+tile_width*(i+.5)
            paint_at(canvas,pic,pivot,center,baseline,scale)
        top += 28+above+below
    return canvas


def export_asset(proof,folder):
    """Ship four-direction frames aligned to one pivot and a native slice strip."""
    folder.mkdir(parents=True,exist_ok=True)
    volume=proof.volume
    h,d,w=volume.shape[:3]
    side=max(w,d)
    left,top=(side-w)//2,(side-d)//2
    padded=np.zeros((h,side,side,4),'uint8')
    padded[:,top:top+d,left:left+w,:]=volume
    stack=Image.fromarray(np.concatenate(padded,axis=1))
    stack.save(folder/'stack.png')

    crops=[r.sprite.getchannel('A').getbbox() for r in proof.turns]
    tiles=[r.sprite.crop(rect) for r,rect in zip(proof.turns,crops)]
    pivots=[(r.pivot[0]-rect[0],r.pivot[1]-rect[1]) for r,rect in zip(proof.turns,crops)]
    pad=2
    center_x=max(x for x,y in pivots)+pad
    center_y=max(y for x,y in pivots)+pad
    tw=center_x+max(im.width-px for im,(px,_) in zip(tiles,pivots))+pad
    th=center_y+max(im.height-py for im,(_,py) in zip(tiles,pivots))+pad
    atlas=Image.new('RGBA',(tw*4,th))
    frames=[]
    for i,(pic,(px,py),(angle,_)) in enumerate(zip(tiles,pivots,VIEWS)):
        atlas.paste(pic,(i*tw+center_x-px,center_y-py))
        frames.append({'yawDegrees':angle,'rectXYWH':[i*tw,0,tw,th]})
    atlas.save(folder/'four-angles.png')
    cutout=tiles[0]
    cutout.save(folder/'cutout.png')
    spec={
        'name':proof.label,'modelSizeXYZ':[w,d,h],
        'forwardAxis':'+Y','verticalAxis':'+Z','groundSquash':SQUASH,
        'slices':h,'width':side,'height':side,
        'stack':{'file':'stack.png','slices':h,'width':side,'height':side,
                 'leftPadding':left,'topPadding':top,'sliceOrder':'left-to-right; ground slice first'},
        'cutout':{'file':'cutout.png','yawDegrees':HERO,'groundPivotXY':list(pivots[0])},
        'fourAngles':{'file':'four-angles.png','cellGroundPivotXY':[center_x,center_y],
                      'frames':frames},
    }
    (folder/'stack.png.json').write_text(json.dumps(spec,indent=2)+'\n')
    return [folder/name for name in ('stack.png','stack.png.json','cutout.png','four-angles.png')]


def build():
    from truck_logistics import MODELS as logistics
    from truck_worksites import MODELS as worksites
    factories={**logistics,**worksites}
    trucks=ROOT/'trucks'
    city=ROOT/'city'
    city.mkdir(exist_ok=True)
    proofs=[]
    files=[]
    for key,label in LABELS.items():
        volume=factories[key]()
        assert volume.dtype==np.uint8 and volume.ndim==4 and volume.shape[-1]==4
        turns=[project(volume,angle,VEHICLE_EMITTERS,car=True) for angle,_ in VIEWS]
        proof=Proof(key,label,volume,turns)
        proofs.append(proof)
        files.extend(export_asset(proof,trucks/key))
    sedan=project(vehicle_model('ivory'),HERO,VEHICLE_EMITTERS,car=True)
    board=city/'night-avenue-trucks.png'
    hero_sheet(proofs,sedan).save(board)
    angles=trucks/'night-avenue-truck-angles.png'
    angles_sheet(proofs).save(angles)
    archive=trucks/'night-avenue-truck-sprites.zip'
    with ZipFile(archive.with_suffix('.tmp'), 'w',compression=ZIP_DEFLATED) as bundle:
        bundle.write(board,board.name)
        for path in [angles,*files]:
            bundle.write(path,path.relative_to(trucks))
    archive.with_suffix('.tmp').replace(archive)


if __name__=='__main__':
    build()

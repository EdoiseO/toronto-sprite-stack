"""Print proof of the exact three passenger consists in the district renderer."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image,ImageDraw,ImageFilter

from district_trains import train_models, GO_CARS, VIA_CARS, EMITTERS
from graphics import ROOT,PAPER,INK,MUTED,LINE,font

sys.path.insert(0,str(ROOT.parent/'night-avenue'))
from avenue_raycast import cast

AIRPORT=(('up-marker',-1),('up-centre',1),('up-lit',1))
SETS=(
    ('GO Transit','Regional • push–pull',
     ['The east-facing cab leads the train','into Union. Two rows of windows','mark each bilevel passenger car.'],
     'Locomotive + six bilevel cars', GO_CARS,(0,1),'#a9c880'),
    ('UP Express','Airport • diesel multiple unit',
     ['Three self-propelled cars stop west','of the main shed. The lit cab changes','ends before the return to Pearson.'],
     'Two driving ends + centre car', AIRPORT,(1,2),'#caba8b'),
    ('VIA Rail','Corridor • Siemens Venture',
     ['The west-facing Charger leads out','of Union. A yellow cab and a single','window band distinguish the set.'],
     'Locomotive + four coaches + cab car', VIA_CARS,(0,1),'#eabb55'),
)

def coupled(cars):
    models=train_models()
    units=[]
    for key,direction in cars:
        v=models[key]
        units.append(v if direction==1 else v[:,::-1,::-1,:])
    # One native air row matches the ~0.4 m coupler gap in the motion pass.
    volume=np.zeros((max(v.shape[0] for v in units),sum(v.shape[1] for v in units)+len(units)-1,10,4),np.uint8)
    y=0
    for v in units:
        h,d,w=v.shape[:3]
        volume[:h,y:y+d,:w]=v; y+=d+1
    return volume

def sprite(v,heading,squash):
    raw,face,_,_=cast(v,heading,squash=squash)
    solid=raw[...,3]!=0
    color=raw[...,:3]
    toned=(color*np.array([.86,.92,1.0])[face][...,None]).astype('uint8')
    for c in EMITTERS: toned[np.all(color==c,axis=2)]=c
    alpha=Image.fromarray(255*solid.astype('uint8')).filter(ImageFilter.MaxFilter(3))
    toned[(np.asarray(alpha)>0)&~solid]=(16,28,36)
    out=Image.fromarray(np.dstack((toned,np.asarray(alpha))))
    return out.crop(out.getbbox())

def fit(im,tile,cx,cy,scale):
    tile=tile.resize((round(tile.width*scale),round(tile.height*scale)),Image.Resampling.NEAREST)
    pos=(round(cx-tile.width/2),round(cy-tile.height/2))
    im.paste(tile,pos,tile)

def main():
    size=(1500,1190)
    page=Image.new('RGB',size,PAPER);d=ImageDraw.Draw(page)
    d.text((48,27),'TORONTO   /   RAILWAY LANDS',font=font(19,'bold'),fill=MUTED)
    d.text((45,57),'The trains at Union',font=font(65,'title'),fill=INK)
    for j,(title,label,desc,count,cars,detail,accent) in enumerate(SETS):
        top=166+j*317
        d.line((48,top,1452,top),fill=LINE,width=2)
        d.text((47,top+24),title,font=font(44,'title'),fill=INK)
        d.text((50,top+86),label,font=font(20,'bold'),fill=MUTED)
        d.multiline_text((50,top+138),'\n'.join(desc),font=font(20),spacing=6,fill=INK)
        d.text((50,top+259),count,font=font(18,'bold'),fill=MUTED)
        section=Image.new('RGB',(940,291),'#20323f')
        sp=ImageDraw.Draw(section)
        sp.text((19,15),'COUPLED PAIR',font=font(15,'bold'),fill=accent)
        hero=coupled(tuple(cars[i] for i in detail))
        # The passenger trainset is drawn from the same solids above and below.
        heading=-68 if j==1 else -110
        face=sprite(hero,heading,.57)
        fit(section,face,470,113,min(4.7,790/face.width,163/face.height))
        sp.line((20,211,920,211),fill='#41525c')
        sp.text((20,230),'FULL CONSIST',font=font(14,'bold'),fill=accent)
        elevation=sprite(coupled(cars),-90,.12)
        fit(section,elevation,528,256,min(2.75,761/elevation.width,40/elevation.height))
        page.paste(section,(512,top+12))
    d.line((48,1128,1452,1128),fill=LINE,width=2)
    d.text((48,1148),'Each profile shows the car order used in the film. The three rows are enlarged independently.',font=font(17),fill=MUTED)
    dest=ROOT/'district'/'Union train sprites.png';dest.parent.mkdir(exist_ok=True)
    page.save(dest,optimize=True)
    return dest

if __name__=='__main__': main()

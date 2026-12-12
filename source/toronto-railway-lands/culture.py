"""Mapped evening sprites of Toronto's Canadian Broadcasting Centre and Roy Thomson Hall.

Each model uses the lon/lat polygon in survey/landmarks.json. Output X is geographic
east, Y south, Z up. The design grid follows the local street grid (17 degrees
counterclockwise on a north-up map). Individual panes, rooftop service details
and illuminated rooms are hand-designed pixel-scale interpretations.

Roy Thomson Hall's square podium, oval auditorium and diamond/triangle glass:
https://www.toronto.ca/legdocs/bylaws/2001/law0689.pdf
Contemporary photographs and historical drawings:
https://torontosocietyofarchitects.ca/buildings/roy-thomson-hall/
CBC white and red grid, blank studio walls, canopies and silver glass cylinder:
https://www.stimpsonarchitects.com/projects/canadian-broadcasting-corporation
CBC 69 m total height and three rooftop studios:
https://www.toronto.ca/legdocs/mmis/2012/te/bgrd/backgroundfile-49402.pdf
Rooftop arrangement checked against Esri World Imagery, accessed 2026-11-20:
https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer
"""

from functools import lru_cache
from pathlib import Path
from math import cos, radians, sin

import json
import numpy as np
from PIL import Image, ImageDraw


EMITTERS = tuple(tuple(bytes.fromhex(c)) for c in ('d39d79','f3bf84','a3d6d3'))
PIXELS_PER_M = 1.24


@lru_cache(maxsize=None)
def pigment(hex_code):
    return np.array((*bytes.fromhex(hex_code),255),np.uint8)


def coordinates(key):
    """Create a roof grid measured in metres and clip it against the real parcel silhouette."""
    path=Path(__file__).resolve().parent/'survey'/'landmarks.json'
    outline=np.asarray(json.loads(path.read_text())[key]['lonlat'], dtype=float)
    lon,lat=outline.mean(axis=0)
    east=(outline[:,0]-lon)*111320*cos(radians(lat))
    south=(lat-outline[:,1])*111132
    left,top=east.min()-1,south.min()-1
    xx=(east-left)*PIXELS_PER_M
    yy=(south-top)*PIXELS_PER_M
    width,height=int(np.ceil(xx.max()))+2,int(np.ceil(yy.max()))+2
    raster=Image.new('1',(width,height))
    ImageDraw.Draw(raster).polygon(list(zip(xx,yy)),fill=1)
    gy,gx=np.mgrid[:height,:width]
    gx=left+gx/PIXELS_PER_M
    gy=top+gy/PIXELS_PER_M
    a=radians(-17)
    u_min=(east*cos(a)+south*sin(a)).min()
    v_min=(-east*sin(a)+south*cos(a)).min()
    u=gx*cos(a)+gy*sin(a)-u_min
    v=-gx*sin(a)+gy*cos(a)-v_min
    return u,v,np.asarray(raster)


def paint(slice_,mask,color):
    slice_[mask] = pigment(color)


@lru_cache(maxsize=1)
def hall():
    u,v,foot=coordinates('concert')
    depth,width=foot.shape
    art=np.zeros((40,depth,width,4),np.uint8)
    edge=np.minimum.reduce((u,75-u,v,74-v))
    # Glass rails above the concrete arcade separate the terrace from the skirt.
    for k,layer in enumerate(art):
        z=k/PIXELS_PER_M
        if z<7:
            paint(layer,foot,'737e89' if z<1.6 or z>5.9 else '596674')
            raceway=(z>=2.0)&(z<5.6)&(edge<1.8)
            bays=np.where((v<4)|(v>70),u,v)
            paint(layer,foot & raceway & ((bays%5.5)>1.2), '394f61')
            paint(layer,foot & raceway & ((bays%22)>13) & ((bays%5.5)>1.8), 'b99073')
            if z>5.9:
                paint(layer,foot & (edge<1.1),'a7b0ac')
            continue
        if z>30.4:
            break
        t=min(1.,(z-7)/22.)
        # A flared glazing skirt rises from a nearly circular foot to an offset,
        # smaller oval crown. The side alters curvature continuously as it rises.
        shrink=1.-(1.-t)**2.25
        rx=37.-12.0*shrink
        ry=36.8-11.4*shrink
        cx=37.5+1.7*t
        cy=37.+5.0*t
        x=(u-cx)/rx
        y=(v-cy)/ry
        radius=np.hypot(x,y)
        disk=(radius<=1)&foot
        ang=np.arctan2(y,x)
        sector=np.floor((ang+np.pi)*24/(2*np.pi)).astype(int)
        if z>=28.8:
            paint(layer,disk,'78838a')
            paint(layer,disk & (radius>.965),'bdc6ba')
            paint(layer,disk & (radius>.925)&(radius<=.965),'959f9f')
            paint(layer,disk & (np.abs(radius-.73)<.020),'737f87')
            if z>=29.8:
                paint(layer,disk & (np.abs(radius-.37)<.022),'748086')
            continue
        # Between the glazing bars, great slabs of reflected sky break up into
        # smaller violet and teal panes. No reflective photograph is sampled.
        refl=np.cos(ang*3.0-1.0)*.55+np.sin(ang*6.0+.2)*.25 +.16*t
        paint(layer,disk,'56798c')
        paint(layer,disk & (refl<-.28),'506478')
        paint(layer,disk & (refl<-.54),'465c74')
        paint(layer,disk & (refl>.15),'7298a2')
        paint(layer,disk & (refl>.52),'8daaad')
        phase=(ang+np.pi)*22/(2*np.pi)
        up=phase+t*2.6
        down=phase-t*2.6
        pane=(np.floor(up)+2*np.floor(down)).astype(int)%8
        paint(layer,disk & (pane==1) & (refl<.12),'687f91')
        paint(layer,disk & (pane==6) & (refl>.12),'8aa6ac')
        seam=(np.abs(up-np.round(up))<.075)|(np.abs(down-np.round(down))<.075)
        paint(layer,disk & seam,'425669')
        paint(layer,disk & seam & (refl>.32),'adc0b9')
        low=(z<10.4)&(np.sin(ang*2.4+.7)>.0)
        paint(layer,disk & low & ~seam & (sector%5<2),'cda78a')
        if 10.3<z<11.15:
            paint(layer,disk,'86999a')
    art.flags.writeable=False
    return art


def _rect(x,y,cx,cy,w,d,angle=0):
    a=radians(angle)
    x=x-cx
    y=y-cy
    dx=np.abs(cos(a)*x+sin(a)*y)-w/2
    dy=np.abs(-sin(a)*x+cos(a)*y)-d/2
    return np.maximum(dx,dy)


@lru_cache(maxsize=1)
def cbc():
    u,v,foot=coordinates('cbc')
    depth,width=foot.shape
    art=np.zeros((87,depth,width,4),np.uint8)
    # Define the main floor plate independently of the drum which bites into it.
    main=(u>1.7)&(u<112.3)&(v>1.5)&(v<119.5)&foot
    skin=np.minimum.reduce((u-1.7,112.3-u,v-1.5,119.5-v))
    along=np.where(np.minimum(u-1.7,112.3-u)<np.minimum(v-1.5,119.5-v),v,u)
    trim=(along%15.0)<1.7
    grid=(along%5.0)<1.0
    shell=(skin<2.1) & main
    front=(v>116)
    west=(u<4)
    east=(u>110)
    blank=shell & (((west|east)&(v>40)&(v<68))|(front&(u>15)&(u<29)))
    # Three actual studio masses run from the NE roof across the central west
    # and down to Front Street. Studio rotations are small and distinct in plan.
    stages=[
        (_rect(u,v,76,32,39,38,-10),61.5,'879299','637e8c'),
        (_rect(u,v,39,70,35,46,0),68.0,'9b8f87','a45c5e'),
        (_rect(u,v,36,105,43,25,-12),54.0,'92989a','71818a'),
    ]
    skylight=_rect(u,v,75.5,70,31,28,0)
    drum=np.hypot((u-92.8)*.96,v-113.5)
    drum_angle=np.arctan2(v-113.5,u-92.8)
    # Deterministic window neighborhoods beneath the horizontal studio windows.
    col=np.floor(along/5).astype(int)
    for k,layer in enumerate(art):
        z=k/PIXELS_PER_M
        if z<1.0:
            paint(layer,foot,'737b85')
        if z<47.7:
            paint(layer,main,'5d7282')
            if z<7.8:
                paint(layer,shell,'536a77')
                paint(layer,shell & ((along%11)<2.3),'b5b6ad')
                paint(layer,shell & ((along%17)>11) & (z>2.5) & (z<6),'d39d79')
            else:
                paint(layer,shell,'324961')
                tone=(col*3 + (z//4)*7 + col//4)%19
                panel=(along%5>1.1)&(z%4.2>1)
                paint(layer,shell & panel & (tone<8),'607a87')
                paint(layer,shell & panel & (tone==4),'b4937c')
                paint(layer,shell & panel & (tone==9),'d39d79')
                paint(layer,shell & (grid|((z%4.2)<1.15)),'ad5256')
                paint(layer,shell & (trim | (((z-8)%12.6)<2.05)),'c6c6b7')
                if z>44.8:
                    paint(layer,shell,'c5c4b6')
                if 13<z<43:
                    paint(layer,blank,'35586f')
                    paint(layer,blank & (((along%8)<1)|((z%9)<1.15)),'577883')
                    paint(layer,blank & (((west)&(v<48))|((front)&(u<19))),'ab5359')
            if z<7.8:
                arcade=(skin<6.0) & (skin>1.0)
                paint(layer,arcade & (v>116)&(u>77)&(u<103),'5d636c')
        if 43.8<z<47.7:
            inset=main & (skin>2.1)
            paint(layer,inset,'737c83')
            paint(layer,inset & ((u%13)<.65),'7e888c')
        if z<49.2 and z>=47.7:
            paint(layer,main & (skin<1.2),'c3c6bc')
        if 45<z<52.5:
            paint(layer,main & (skylight<=0),'526e7c')
            if z>49:
                paint(layer,main & (skylight<-1.0),'7399a0')
                paint(layer,main & (skylight<-1.) & ((v+u*.55)%9<1.5),'c3c9bc')
        for distance,high,roof,wall in stages:
            if z<47.0 or z>high:
                continue
            m=main & (distance<=0)
            paint(layer,m,wall)
            if z<high-2.5:
                paint(layer,m & ((z%7.8)<.85),'697f89')
            else:
                paint(layer,m,roof)
                paint(layer,m & (distance>-1.4),'c1b4a5')
                paint(layer,m & (distance<-3)&((v%14)<.7),'a2a29a')
        # Glazed drum breaks the flat Front Street elevation and projects past the roof.
        if z<53.3 and z>=3:
            cylinder=(drum<11.7)&foot
            paint(layer,cylinder,'83a5ae' if z>8 else '526778')
            if z>8:
                paint(layer,cylinder & (np.cos(drum_angle-1.9)>.6),'9eb5b8')
                paint(layer,cylinder & (np.cos(drum_angle+.2)>.64),'688391')
                paint(layer,cylinder & ((np.cos(drum_angle*18)>.91)|((z%4.2)<.8)),'627d87')
            if z>51.9:
                paint(layer,cylinder,'97a3a0')
                paint(layer,cylinder & (drum>10.5),'c4c9be')
        if 7<z<8.8:
            for canopy in ((u>79)&(u<105)&(v>116),(u<6)&(v>62)&(v<88)):
                paint(layer,foot & canopy,'d54c56')
        # Rooftop air handlers and satellite heads in the service margin.
        if 47<z<52:
            for cx,cy in ((11,15),(10,38),(61,93),(84,93),(107,71)):
                plant=_rect(u,v,cx,cy,7,4)
                paint(layer,main & (plant<=0),'9ba3a0')
                if z>51:
                    paint(layer,main & (plant<-.8),'5e717b')
        if 47.3<z<52:
            for cx,cy in ((103,52),(104,60),(104,78),(82,108)):
                r=np.hypot((u-cx)*.83,v-cy)
                z_dish=49.0+np.minimum(r,2.7)*.46-(v-cy)*.27
                paint(layer,main & (r<1.0),'687883')
                paint(layer,main & (r<2.7) & (abs(z-z_dish)<.85),'c2c7bb')
    art.flags.writeable=False
    return art

"""North-up frontage plan generated from the same parcels and voxel solids as the orbit."""
from functools import lru_cache
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from assemble_avenue import OUTPUT, sites
from avenue_landscape import MEWS, MEWS_LINKS, WEST_COURT, _door, _passages, entry_y
from avenue_parking import BAYS, PARKING_HOURS, fixtures as pay_stations
from avenue_sprites import ARCHITECTURE, scene_model
from studio import SQUASH


PAPER = '#f8f7f1'
INK = '#233a39'
TEXT = '#4b5b59'
RULE = '#c9cfbf'
PLOT = '#edece3'
GREEN = '#337c6c'
WALK = '#a7d7c7'
KIOSK = '#ab5344'
USE = {
    'Homes': ('#b7c9d0','#758a92'),
    'Shops & offices': ('#e0c498','#a48c68'),
    'Landmarks': ('#d8aaa5','#a17b78'),
    'Service buildings': ('#c7c6bd','#999b92'),
}
CLASS = {
    'bookshop':'Shops & offices','grocer-flats':'Shops & offices',
    'apartments':'Homes','balcony-flats':'Homes','rowhouse':'Homes','mansion-tower':'Homes',
    'tankhouse':'Homes','shop':'Shops & offices','market-hall':'Shops & offices','glass-tower':'Shops & offices',
    'clock-tower':'Landmarks','theater':'Landmarks','corner-hotel':'Landmarks','bathhouse':'Landmarks',
    'warehouse':'Service buildings',
}
NAMES = {
    'bookshop':'Bookshop','grocer-flats':'Grocer &\nflats',
    'apartments':'Apartments','balcony-flats':'Balcony\nflats','rowhouse':'Row\nhouses','mansion-tower':'Mansion\napartments',
    'tankhouse':'Tank house','shop':'Corner shop','market-hall':'Market\nhall','glass-tower':'Office\ntower',
    'clock-tower':'Clock\ntower','theater':'Theater','corner-hotel':'Corner\nhotel','bathhouse':'Bathhouse','warehouse':'Warehouse',
}
DETAIL=(-46,46,430,653)


@lru_cache(None)
def font(size,style='sans'):
    root=Path('/System/Library/Fonts/Supplemental')
    name={'sans':'Arial.ttf','bold':'Arial Bold.ttf','serif':'Georgia.ttf','italic':'Georgia Italic.ttf'}[style]
    if (root/name).exists():
        return ImageFont.truetype(str(root/name),size)
    return ImageFont.truetype({'sans':'DejaVuSans.ttf','bold':'DejaVuSans-Bold.ttf',
                               'serif':'DejaVuSerif.ttf','italic':'DejaVuSerif-Italic.ttf'}[style],size)


def rgb(h):
    return tuple(bytes.fromhex(h.lstrip('#')))


def tint(color,other,amount):
    return tuple(round(a*(1-amount)+b*amount) for a,b in zip(rgb(color),rgb(other)))


class Map:
    def __init__(self,extent,scale):
        self.extent=extent
        self.scale=scale
        l,t,r,b=extent
        self.image=Image.new('RGB',(round((r-l)*scale),round((b-t)*scale/SQUASH)),PLOT)
        self.pen=ImageDraw.Draw(self.image)

    def point(self,x,y):
        return (round((x-self.extent[0])*self.scale),round((y-self.extent[1])*self.scale/SQUASH))

    def rect(self,coords,fill,outline=None):
        l,t,r,b=coords
        self.pen.rectangle((self.point(l,t),self.point(r,b)),fill=fill,outline=outline)

    def line(self,pts,fill,width):
        self.pen.line([self.point(x,y) for x,y in pts],fill=fill,width=max(1,round(width*self.scale)))

    def stamp(self,obj,context):
        image=_object_art(obj.kind,obj.attachments,context)
        if image is None:return
        w,h=image.size
        px,py=self.point(obj.x,obj.y)
        k = self.scale*obj.scale
        span=max(w,h)*k*.8+4
        if px+span<0 or px-span>self.image.width or py+span<0 or py-span>self.image.height:return
        sprite=image.resize((max(1,round(w*k)),max(1,round(h*k))),Image.Resampling.NEAREST)
        sprite=sprite.rotate(-obj.angle,expand=True,resample=Image.Resampling.NEAREST)
        self.image.paste(sprite,(round(px-sprite.width/2),round(py-sprite.height/2)),sprite)


@lru_cache(None)
def _object_art(kind, attachments, context):
    allowed={'tree','blossom','vending','crates','bike','lantern','pole','courtyard'}
    if kind not in ARCHITECTURE and (context or kind not in allowed):
        return None
    vol,_=scene_model(kind,attachments)
    solid=vol[...,3]>0
    footprint=solid.any(0)
    z=vol.shape[0]-solid[::-1].argmax(0)
    h,w=footprint.shape
    rgba=np.zeros((h,w,4),dtype=np.uint8)
    filled=rgba[...,:3]
    interior=footprint.copy()
    p=np.pad(footprint,1)
    for neighbor in (p[2:,1:-1],p[:-2,1:-1],p[1:-1,2:],p[1:-1,:-2]):
        interior &= neighbor
    edge=footprint & ~interior
    if kind in ARCHITECTURE:
        base,outline=USE[CLASS[kind]]
        filled[:]=rgb(base)
        if not context:
            filled[(z>vol.shape[0]*.60)&footprint]=tint(base,'#f8f6f1',.19)
            high=(z>vol.shape[0]*.77)&footprint
            filled[high]=tint(base,'#fcf8ed',.30)
            upper=np.pad(high,1)
            high_border=high & ~(upper[:-2,1:-1]&upper[2:,1:-1]&upper[1:-1,:-2]&upper[1:-1,2:])
            filled[high_border]=tint(base,outline,.26)
        filled[edge]=rgb(outline)
    elif kind in ('tree','blossom'):
        base,edge_color=('#94b590','#67876d') if kind=='tree' else ('#cfaaa9','#aa8185')
        filled[:]=rgb(base)
        filled[(z>vol.shape[0]*.86)&footprint]=tint(base,'#f5efce',.25)
        filled[edge]=rgb(edge_color)
        cy,cx=h//2,w//2
        filled[cy-1:cy+1,cx-1:cx+1]=rgb('#4e715e' if kind=='tree' else '#876565')
    else:
        color={'vending':KIOSK,'bike':'#65787a','crates':'#b29a7d',
               'lantern':'#aaa091','pole':'#90897c','courtyard':'#879d79'}[kind]
        filled[:]=rgb(color)
        filled[edge]=tint(color,'#33434a',.24)
    rgba[...,3]=footprint*255
    return Image.fromarray(rgba)


def _direction(pen,x,y,north):
    tip=-1 if north else 1
    pen.line((x,y-12*tip,x,y+13*tip),fill='#e6ebe4',width=3)
    pen.polygon([(x,y+15*tip),(x-5,y+7*tip),(x+5,y+7*tip)],fill='#e6ebe4')


def frontage_map(objects,extent,scale,context=False):
    m=Map(extent,scale)
    left,top,right,bottom=extent
    for cx in MEWS:
        m.rect((cx-5,top,cx+5,bottom),'#c9ccc4')
        if not context:
            m.line([(cx-5,top),(cx-5,bottom)],'#b1b6ac',.65)
            m.line([(cx+5,top),(cx+5,bottom)],'#b1b6ac',.65)
    for x0,x1,y in _passages(objects):
        m.rect((x0,y-2,x1,y+2),'#c9ccc4')
    for route in MEWS_LINKS:
        m.line(route,'#c9ccc4',5)
    for x0,x1 in ((115,140),(244,269)):
        m.rect((x0,top,x1,bottom),'#d8d6c8')
    for x0,x1 in ((115,126),(258,268)):
        m.rect((x0,top,x1,bottom),WALK)
    m.rect((140,top,243,bottom),'#535e61')
    if not context:
        for y in range(int(top)//16*16,int(bottom),16):
            m.line([(192,y),(192,y+6)],'#a9ae9d',.75)
        for x,north in ((169,True),(216,False)):
            for y in (95,344,511):
                px,py=m.point(x,y)
                _direction(m.pen,px,py,north)
    for bay in BAYS:
        m.rect((bay.left,bay.top,bay.right-1,bay.bottom),'#6e7c80','#c6d2cd')
        if not context:
            m.pen.text(m.point(*bay.center),'P',font=font(18,'bold'),
                       fill='#f3f4e9',anchor='mm')
    l,t,r,b=WEST_COURT
    m.rect((l,t,r-1,b-1),'#c0d0ae','#98a98b')
    m.rect((l+6,b-13,114,b-5),'#dbd3bf')
    for obj in objects:
        if obj.kind=='blossom' and 270<obj.x<315 and 250<obj.y<315:
            m.rect((obj.x-17,obj.y-12,obj.x+17,obj.y+12),'#c0d0ae','#98a98b')
    for obj in objects:
        if obj.kind not in ARCHITECTURE or obj.angle%180!=90:continue
        x,y=_door(obj)
        west=obj.x<140
        inner=-18<obj.x<410
        d=1 if obj.angle%360==270 else -1
        if inner:
            target=115 if west else 268
        else:
            lanes=[cx for cx in MEWS if d*(cx-x)>0]
            if not lanes:continue
            target=min(lanes,key=lambda cx:abs(x-cx))-4*d
        y=entry_y(obj)
        half=4 if obj.kind in ('theater','clock-tower','glass-tower','market-hall') else 3
        m.rect((min(x,target),y-half,max(x,target),y+half),'#ddd3ba' if inner else '#d1d1c4')
        if obj.kind=='market-hall':
            reach=(43-3)*obj.scale*SQUASH
            m.rect((min(x,x+6*d),obj.y-reach,max(x,x+6*d),obj.y+reach),'#dbceb1')
    for obj in objects:m.stamp(obj,context)
    if context:return m
    for station in pay_stations():
        x,y=m.point(station.x,station.y)
        m.pen.rectangle((x-4,y-6,x+4,y+6),fill='#435f70',outline='#f3f5ea',width=1)
    for obj in objects:
        if obj.kind not in ARCHITECTURE or not -18<obj.x<410 or not top+8<obj.y<bottom-8:continue
        xdoor,ydoor=_door(obj)
        sign=1 if obj.x<140 else -1
        m.line([(xdoor+3*sign,ydoor),(xdoor+9*sign,ydoor)],GREEN,.95)
        tip=m.point(xdoor+1*sign,ydoor)
        m.pen.polygon([tip,m.point(xdoor+5*sign,ydoor-1.8),m.point(xdoor+5*sign,ydoor+1.8)],fill=GREEN)
        px,py=m.point(obj.x,obj.y)
        m.pen.multiline_text((px,py),NAMES[obj.kind],font=font(20,'bold'),fill=INK,anchor='mm',
                             align='center',spacing=1,stroke_width=2,stroke_fill=tint(USE[CLASS[obj.kind]][0],PAPER,.24))
    for kiosk in (obj for obj in objects if obj.kind=='vending' and -18<obj.x<410):
        label='A' if kiosk.x<140 else 'B'
        x,y=m.point(kiosk.x,kiosk.y)
        m.pen.ellipse((x-10,y-10,x+10,y+10),fill=KIOSK,outline=PAPER,width=2)
        m.pen.text((x,y+1),label,font=font(12,'bold'),fill='white',anchor='mm')
    m.pen.text(m.point(43,287),'Bathhouse garden',font=font(15,'italic'),fill='#425e44',anchor='mm',
               stroke_width=2,stroke_fill='#d2d9bc')
    # A compact name in the lane can be read from either bank.
    word=Image.new('RGBA',(195,26),'#535e61')
    ImageDraw.Draw(word).text((97,13),'NIGHT AVENUE',font=font(16,'bold'),anchor='mm',fill='#ecede1')
    word=word.rotate(90,expand=True)
    px,py=m.point(192,248)
    m.image.paste(word,(px-word.width//2,py-word.height//2),word)
    for x in (-22,404):
        side=Image.new('RGBA',(155,19),'#c9ccc4')
        ImageDraw.Draw(side).text((77,9),'SERVICE MEWS',font=font(11,'bold'),anchor='mm',fill='#536260')
        side=side.rotate(90,expand=True)
        px,py=m.point(x,282)
        m.image.paste(side,(px-side.width//2,py-side.height//2),side)
    return m


def _paragraph(pen, x, y, message, size, width, color=TEXT):
    f=font(size)
    line=''
    for word in message.split():
        candidate=(line+' '+word).strip()
        if line and pen.textlength(candidate,font=f)>width:
            pen.text((x,y),line,font=f,fill=color)
            y+=size+8
            line=word
        else:
            line=candidate
    if line:
        pen.text((x,y),line,font=f,fill=color)
        y+=size+8
    return y


def create_plan():
    objects=sites()
    main=frontage_map(objects,DETAIL,2.1)
    margin=48
    map_y=208
    panel=margin+main.image.width+42
    width=panel+370+margin
    height=map_y+main.image.height+60
    page=Image.new('RGB',(width,height),PAPER)
    pen=ImageDraw.Draw(page)
    pen.text((margin,29),'Night Avenue',font=font(65,'serif'),fill=INK)
    pen.text((margin+2,111),'Ground-floor frontage, planting and curb use',font=font(27),fill=TEXT)
    pen.line((margin,162,width-margin,162),fill=RULE,width=2)
    pen.text((margin,176),'CENTRAL FRONTAGES',font=font(16,'bold'),fill=INK)
    pen.text((margin+main.image.width-54,174),'North',font=font(17),fill=INK,anchor='ra')
    pen.polygon([(margin+main.image.width-31,175),(margin+main.image.width-38,192),
                 (margin+main.image.width-31,188),(margin+main.image.width-24,192)],fill=INK)
    page.paste(main.image,(margin,map_y))
    pen.rectangle((margin,map_y,margin+main.image.width,map_y+main.image.height),outline='#a7afa4',width=1)

    def section(y,title):
        pen.line((panel,y,width-margin,y),fill=RULE,width=2)
        pen.text((panel,y+12),title,font=font(29,'serif'),fill=INK)
        return y+60

    pen.text((panel,176),'DISTRICT CONTEXT',font=font(16,'bold'),fill=INK)
    small=frontage_map(objects,(-400,-160,810,835),.30,True)
    a,b,c,e=DETAIL
    # A pale veil beyond the focus box leaves the density of the district legible.
    dim=Image.blend(small.image,Image.new('RGB',small.image.size,PAPER),.46)
    p0,p1=small.point(a,b),small.point(c,e)
    dim.paste(small.image.crop((*p0,*p1)),p0)
    ImageDraw.Draw(dim).rectangle((*p0,*p1),outline=GREEN,width=3)
    page.paste(dim,(panel,map_y))
    pen.rectangle((panel,map_y,panel+dim.width,map_y+dim.height),outline='#acb5a9')
    yy=_paragraph(pen,panel,map_y+dim.height+12,
                  'The outlined frontage is enlarged at left. Narrow mews serve the rows behind it.',18,363)
    yy=section(yy+18,'Building use')
    for name in ('Homes','Shops & offices','Landmarks','Service buildings'):
        base,line=USE[name]
        pen.rectangle((panel,yy+4,panel+33,yy+21),fill=base,outline=line,width=1)
        pen.rectangle((panel+7,yy+8,panel+25,yy+17),outline=tint(base,line,.45),width=1)
        pen.text((panel+48,yy),name,font=font(20),fill=INK)
        yy+=33
    yy=section(yy+19,'On foot')
    pen.rectangle((panel,yy+5,panel+33,yy+19),fill=WALK,outline='#84b7a8')
    pen.text((panel+48,yy),'Continuous public walk',font=font(20,'bold'),fill=INK)
    yy+=34
    pen.line((panel+1,yy+12,panel+33,yy+12),fill='#ded1b3',width=12)
    pen.line((panel+7,yy+12,panel+26,yy+12),fill=GREEN,width=2)
    pen.polygon([(panel+3,yy+12),(panel+10,yy+8),(panel+10,yy+16)],fill=GREEN)
    pen.text((panel+48,yy),'Entrance & approach',font=font(20),fill=INK)
    yy+=38
    yy=_paragraph(pen,panel,yy,
                  'The green bands stay clear from end to end. Each short approach meets a building door. The market halls share a terrace across four shops.',18,362)
    yy=section(yy+20,'Vending')
    for label,title,body in (
        ('A','Bathhouse refreshments','An after-hours drinks stop beside the bathhouse, clear of the entrance and garden gate.'),
        ('B','Market takeaway','A kiosk beside the east market serves shoppers on the way out.')):
        pen.ellipse((panel,yy+1,panel+27,yy+28),fill=KIOSK)
        pen.text((panel+14,yy+15),label,font=font(16,'bold'),fill='white',anchor='mm')
        pen.text((panel+40,yy),title,font=font(21,'bold'),fill=INK)
        yy=_paragraph(pen,panel+40,yy+33,body,18,320)+16
    yy=section(yy+5,'Curb parking')
    pen.rounded_rectangle((panel,yy+2,panel+32,yy+28),radius=2,fill='#6e7c80')
    pen.text((panel+16,yy+15),'P',font=font(17,'bold'),fill='white',anchor='mm')
    pen.text((panel+45,yy),'Two bays per curb',font=font(21,'bold'),fill=INK)
    yy=_paragraph(pen,panel,yy+41,f'$2 per hour, {PARKING_HOURS}. Two-hour maximum during paid hours. Free overnight.',18,362)
    pen.rectangle((panel+4,yy+12,panel+17,yy+32),fill='#435f70')
    pen.text((panel+33,yy+9),'Curbside pay station',font=font(18),fill=TEXT)
    yy=section(yy+69,'Planting')
    for color,outline,caption in (('#94b590','#67876d','Street tree'),('#cfaaa9','#aa8185','Flowering tree')):
        pen.ellipse((panel+2,yy+1,panel+24,yy+23),fill=color,outline=outline,width=2)
        pen.ellipse((panel+11,yy+10,panel+15,yy+14),fill=outline)
        pen.text((panel+39,yy-1),caption,font=font(18),fill=INK)
        yy+=30
    yy=_paragraph(pen,panel,yy+10,'Street trees occupy planted wells beside the walk. The bathhouse garden opens directly onto the west sidewalk.',18,362)
    footer=map_y+main.image.height+17
    pen.text((margin,footer),'Roof and canopy outlines follow the voxel models. Entrance arrows point toward the doors.',font=font(16),fill=TEXT)
    if yy>footer:
        raise ValueError(f'Plan notes end below the map by {yy-footer} pixels')
    OUTPUT.mkdir(exist_ok=True)
    filename=OUTPUT/'night-avenue-plan.png'
    page.save(filename,optimize=True)
    return filename


if __name__=='__main__':
    print(create_plan())

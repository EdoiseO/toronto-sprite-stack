"""Render the four-lane alternative from the junction's actual ground mask and parcels."""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from avenue_parking import RATE_LABEL, PARKING_HOURS, MAX_STAY
from avenue_plan import CLASS, INK, Map, NAMES, PAPER, RULE, TEXT, USE, font, rgb, tint
from avenue_sprites import ARCHITECTURE
from junction_ground import BAYS, EXTENT, SIZE, GroundPen, _markings, _private_paving, _road_mask
from junction_lots import BATH, CHERRY_COURTS, CLOCK, MARKET, THEATER, district
from junction_signals import SIGNAL_SIZES, _BASE_CENTER, _HEAD_CENTERS
from junction_traffic import DURATION, FPS, signal_state
from studio import SQUASH


FOCUS = (-179,47,563,530)
ROAD = '#556263'
WALK = '#acccba'
STONE = '#dbd9cc'
PAINT = '#edece1'
LIGHT = {'green':'#3a8c70','amber':'#d99836','red':'#bc6256'}
GREEN = '#47816b'


def _world_sample(image, m):
    l,t,r,b=m.extent
    return image.crop((l-EXTENT[0],t-EXTENT[1],r-EXTENT[0],b-EXTENT[1])).resize(
        m.image.size,Image.Resampling.NEAREST)


def markings(m):
    # Classify paint hues from the ground renderer on black. This keeps every
    # stripe, ramp setback and stop bar at the same position as in the movie.
    source=np.asarray(_markings(Image.new('RGB',SIZE)))
    active=source.max(axis=2)>12
    yellow=source[...,0].astype(int)>source[...,2].astype(int)+12
    pigment=np.zeros((*active.shape,4),np.uint8)
    pigment[active]=(*rgb(PAINT),255)
    pigment[yellow]=(*rgb('#dbb979'),255)
    ink=_world_sample(Image.fromarray(pigment),m)
    m.image.paste(ink,(0,0),ink)


def arrow(p,at,dx,dy,color=PAINT,length=25,width=4):
    """Draw an arrow in any cardinal direction in page coordinates."""
    x,y=at; nx,ny=-dy,dx
    h=length/2
    def xy(a,b):
        return round(x+dx*a+nx*b),round(y+dy*a+ny*b)
    p.line([xy(-h,0),xy(h-4,0)],fill=color,width=width)
    p.polygon([xy(h+2,0),xy(h-8,6),xy(h-8,-6)],fill=color)


def dot(p,x,y,r,fill,outline=None,width=1):
    p.ellipse((x-r,y-r,x+r,y+r),fill=fill,outline=outline,width=width)


def _signal_map(m,site):
    w,d,_=SIGNAL_SIZES[site.kind]
    a=math.radians(site.angle)
    def local(x,y):
        xx=x-w/2; yy=y-d/2
        return (site.x+math.cos(a)*xx-math.sin(a)*yy,
                site.y+SQUASH*(math.sin(a)*xx+math.cos(a)*yy))
    axis='main' if site.kind=='main-signal' else 'cross'
    bulb=LIGHT[signal_state(0,axis)]
    base=local(*_BASE_CENTER)
    heads=[local(center,6) for center in _HEAD_CENTERS[site.kind]]
    m.line([base,heads[-1]],'#657775',2)
    bx,by=m.point(*base)
    dot(m.pen,bx,by,4,'#526460','#ecebdd')
    for center in _HEAD_CENTERS[site.kind]:
        x,y=m.point(*local(center,6))
        # A small tapered hood points toward the drivers who see this head.
        dx,dy=-math.sin(a),math.cos(a)
        nx,ny=-dy,dx
        points=[(x+dx*v+nx*u,y+dy*v+ny*u) for u,v in
                ((-6,-4),(6,-4),(6,3),(0,7),(-6,3))]
        m.pen.polygon(points,fill='#273c39',outline='#e1e3d6',width=1)
        dot(m.pen,x,y,3,bulb)


def _building_labels(m,objects):
    corner_labels={BATH:'Bathhouse',THEATER:'Cinema',CLOCK:'Clock\ntower',MARKET:'Market\nhall'}
    candidates=[]
    for obj in objects:
        if obj.kind not in ARCHITECTURE:continue
        on_avenue=-62<obj.x<444
        on_cross=183<obj.y<398 and abs(obj.y-288)<84
        if not (on_avenue or on_cross):continue
        name=corner_labels.get(obj,NAMES[obj.kind])
        if obj.kind=='apartments':name='Apartments'
        px,py=m.point(obj.x,obj.y)
        weight=19 if obj in corner_labels else 15
        f=font(weight,'bold')
        bounds=m.pen.multiline_textbbox((px,py),name,anchor='mm',font=f,spacing=1,align='center')
        if bounds[0]<6 or bounds[1]<8 or bounds[2]>m.image.width-6 or bounds[3]>m.image.height-8:
            continue
        candidates.append((obj not in corner_labels,bounds,px,py,obj,name,f))
    used=[]
    for _,bounds,px,py,obj,name,f in sorted(candidates,key=lambda entry:entry[0]):
        l,t,r,b=bounds
        if any(l<orr+7 and r>ol-7 and t<ob+3 and b>ot-3 for ol,ot,orr,ob in used):continue
        base=USE[CLASS[obj.kind]][0]
        m.pen.multiline_text((px,py),name,anchor='mm',font=f,fill=INK,align='center',spacing=1,
                             stroke_width=2,stroke_fill=tint(base,'#f8f8f3',.40))
        used.append(bounds)


def plate(objects):
    m=Map(FOCUS,1.55)
    l,t,r,b=FOCUS
    apron=Image.new('RGBA',SIZE)
    _private_paving(GroundPen(apron),objects)
    hardscape=_world_sample(apron.getchannel('A'),m)
    m.image.paste('#d0d0c5',(0,0,*m.image.size),hardscape)
    for gl,gt,gr,gb in CHERRY_COURTS:
        m.rect((gl,gt,gr,gb),'#c4d2b1','#a7b895')
    for start,end in ((75,99),(284,308)):
        m.rect((start,t,end,b),STONE)
    for start,end in ((245,261),(314,330)):
        m.rect((l,start,r,end),STONE)
    for start,end in ((75,87),(296,308)):
        m.rect((start,t,end,b),WALK)
    for start,end in ((245,253),(322,330)):
        m.rect((l,start,r,end),WALK)
    roadmask=_world_sample(_road_mask(),m)
    m.image.paste(ROAD,(0,0,*m.image.size),roadmask)
    markings(m)
    for bay in BAYS:
        m.rect((bay.left+1,bay.top+1,bay.right-2,bay.bottom-2),'#6d8280','#e1e7da')
        x,y=m.point(*bay.center)
        m.pen.text((x,y),'P',font=font(20,'bold'),fill='#f1f4e7',anchor='mm')
    for x,sign in ((141,-1),(175,-1),(209,1),(243,1)):
        for y in (133,407):
            arrow(m.pen,m.point(x,y),0,sign,length=34,width=4)
    for x in (-126,25,372,512):
        for y,sign in ((275,1),(301,-1)):
            arrow(m.pen,m.point(x,y),sign,0,length=31,width=4)
    for obj in objects:
        # Traffic is omitted from this plan so all four lane arrows stay visible.
        if obj.kind in ARCHITECTURE or obj.kind in ('tree','blossom','vending','crates','bike','lantern','courtyard'):
            m.stamp(obj,False)
    for obj in objects:
        if obj.kind in SIGNAL_SIZES:_signal_map(m,obj)
        if obj.kind=='pay-station':
            x,y=m.point(obj.x,obj.y)
            m.pen.rounded_rectangle((x-3,y-5,x+3,y+5),radius=1,fill='#3f6171',outline='#f2f0e5')
    _building_labels(m,objects)
    return m


def signal_chart(pen,x,y,width):
    # A shared time axis gives each approach its exact green, amber and red.
    bar_width=width-4
    pen.text((x,y),'24-second signal cycle',font=font(27,'serif'),fill=INK)
    yy=y+50
    for axis,label in (('main','Night Avenue'),('cross','Cross street')):
        pen.text((x,yy),label,font=font(19,'bold'),fill=INK)
        top=yy+31
        begin=0; state=signal_state(0,axis)
        for i in range(1,DURATION*FPS+1):
            current=signal_state(i,axis) if i<DURATION*FPS else None
            if current!=state:
                left=x+round(bar_width*begin/(DURATION*FPS))
                right=x+round(bar_width*i/(DURATION*FPS))
                pen.rectangle((left,top,max(left,right-1),top+13),fill=LIGHT[state])
                begin,state=i,current
        yy+=66
    for fraction,label,anchor in ((0,'0 s','la'),(.5,'12 s','ma'),(1,'24 s','ra')):
        px=x+round(bar_width*fraction)
        pen.line((px,yy-18,px,yy-12),fill='#8e9c94',width=1)
        pen.text((px,yy-10),label,font=font(15),fill=TEXT,anchor=anchor)
    yy+=30
    for offset,state,label in ((0,'green','Green'),(95,'amber','Amber'),(194,'red','Red')):
        dot(pen,x+offset+6,yy+9,6,LIGHT[state])
        pen.text((x+offset+18,yy),label,font=font(17),fill=TEXT)
    return yy+50


def paragraph(pen,x,y,width,words,size=18):
    lines=[];line=''
    for word in words.split():
        candidate=f'{line} {word}'.strip()
        if line and pen.textlength(candidate,font=font(size))>width:
            lines.append(line);line=word
        else:line=candidate
    if line:lines.append(line)
    for line in lines:
        pen.text((x,y),line,font=font(size),fill=TEXT)
        y+=size+7
    return y


def create_plan():
    m=plate(district())
    margin=46;gutter=39;side=322
    x=margin+m.image.width+gutter
    width=x+side+margin
    map_top=175
    height=map_top+m.image.height+60
    page=Image.new('RGB',(width,height),PAPER)
    pen=ImageDraw.Draw(page)
    pen.text((margin,28),'Night Avenue',font=font(20,'bold'),fill=GREEN)
    pen.text((margin-2,49),'Four-lane crossing',font=font(59,'serif'),fill=INK)
    pen.line((margin,133,width-margin,133),fill=RULE,width=2)
    pen.text((margin,147),'INTERSECTION PLAN',font=font(14,'bold'),fill=TEXT)
    nx=margin+m.image.width-6
    pen.text((nx-19,145),'North',font=font(16),fill=TEXT,anchor='ra')
    pen.polygon([(nx-7,145),(nx-13,160),(nx-7,157),(nx-1,160)],fill=INK)
    page.paste(m.image,(margin,map_top))
    pen.rectangle((margin,map_top,margin+m.image.width,map_top+m.image.height),outline='#aeb7a9')
    y=map_top
    pen.text((x,y),'Through lanes',font=font(29,'serif'),fill=INK)
    y+=54
    for name,count,description in (('Night Avenue',4,'Two lanes in each direction.'),('Cross street',2,'One lane in each direction.')):
        # Show the two lane cross-sections as actual directions seen on the map.
        icon_w=62
        pen.rounded_rectangle((x,y+1,x+icon_w,y+36),radius=4,fill=ROAD)
        if count==4:
            for i in range(count):
                arrow(pen,(x+10+i*14,y+19),0,-1 if i<2 else 1,length=16,width=2)
        else:
            for j in range(2):
                arrow(pen,(x+icon_w/2,y+11+j*15),1 if j==0 else -1,0,length=22,width=2)
        pen.text((x+78,y+1),name,font=font(20,'bold'),fill=INK)
        pen.text((x+78,y+27),description,font=font(16),fill=TEXT)
        y+=64
    pen.line((x,y+3,x+side,y+3),fill=RULE,width=2)
    y=signal_chart(pen,x,y+22,side)
    y=paragraph(pen,x,y,side,'The signals hold both streets on red briefly between green phases. Map signals show the avenue green.')
    pen.line((x,y+14,x+side,y+14),fill=RULE,width=2)
    y+=34
    pen.text((x,y),'On foot and at the curb',font=font(27,'serif'),fill=INK)
    y+=52
    pen.rectangle((x,y+3,x+28,y+16),fill=WALK,outline='#8ba89a')
    pen.text((x+40,y-1),'Public sidewalk',font=font(18),fill=INK)
    y+=33
    pen.rectangle((x,y+2,x+29,y+19),fill=ROAD)
    for ix in (3,10,17,24):
        pen.rectangle((x+ix,y+5,x+ix+3,y+16),fill=PAINT)
    pen.text((x+40,y-1),'Marked crossing',font=font(18),fill=INK)
    y+=36
    pen.rounded_rectangle((x,y,x+28,y+22),radius=2,fill='#6d8280')
    pen.text((x+14,y+11),'P',font=font(16,'bold'),fill=PAPER,anchor='mm')
    pen.text((x+40,y),'Two bays per curb',font=font(18,'bold'),fill=INK)
    y=paragraph(pen,x,y+37,side,f'{RATE_LABEL}, {PARKING_HOURS}. Up to {MAX_STAY} during paid hours. Free overnight.')
    y+=15
    pen.rectangle((x+7,y+2,x+17,y+16),fill='#3f6171')
    pen.text((x+40,y-2),'Curbside pay station',font=font(17),fill=TEXT)
    y+=42
    pen.line((x,y,x+side,y),fill=RULE,width=2)
    y+=18
    pen.text((x,y),'Frontages',font=font(27,'serif'),fill=INK)
    y+=48
    for name in ('Landmarks','Homes','Shops & offices'):
        base,edge=USE[name]
        pen.rectangle((x,y+3,x+27,y+17),fill=base,outline=edge)
        pen.text((x+40,y-1),name,font=font(18),fill=INK)
        y+=29
    if y>map_top+m.image.height:
        raise ValueError(f'Notes exceed the plan height by {y-map_top-m.image.height}')
    pen.text((margin,map_top+m.image.height+18),'Building footprints and signal arms are drawn from the city models.',
             font=font(15),fill=TEXT)
    output=Path(__file__).resolve().parent/'city/four-lane/night-avenue-crossroads-plan.png'
    output.parent.mkdir(parents=True,exist_ok=True)
    page.save(output,optimize=True)
    return output


if __name__=='__main__':
    print(create_plan())

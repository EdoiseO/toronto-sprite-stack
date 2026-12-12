"""Wet road, raised corner paving and true-world site approaches for the four-lane junction."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from avenue_landscape import _court, _door, _ground_bounds, _tree_surround
from avenue_parking import Bay
from avenue_sprites import ARCHITECTURE
from studio import SQUASH


EXTENT=(-540,-320,930,940)
MAIN=(100,284)
CROSS=(262,314)
BAYS=(Bay('east',264,135,284,174), Bay('east',264,174,284,213),
      Bay('west',100,390,120,429), Bay('west',100,429,120,468))
MEWS=(-485,-270,-62,444,657,876)
LEFT,TOP,RIGHT,BOTTOM=EXTENT
SIZE=(RIGHT-LEFT,BOTTOM-TOP)


class GroundPen:
    """Draw native art pixels using absolute avenue coordinates."""
    def __init__(self,image,extent=EXTENT):
        self.extent=extent
        self.left,self.top=extent[:2]
        self.d=ImageDraw.Draw(image)

    def rect(self,x0,y0,x1,y1,ink):
        self.d.rectangle((round(x0)-self.left,round(y0)-self.top,round(x1)-self.left,round(y1)-self.top),fill=ink)

    def line(self,points,ink,width=1):
        self.d.line([(round(x)-self.left,round(y)-self.top) for x,y in points],fill=ink,width=width)

    def poly(self,points,ink):
        self.d.polygon([(round(x)-self.left,round(y)-self.top) for x,y in points],fill=ink)


def _road_mask():
    base=Image.new('L',SIZE)
    p=GroundPen(base)
    p.rect(100,TOP,283,BOTTOM,255)
    p.rect(LEFT,262,RIGHT,313,255)
    # Each sidewalk corner has a chamfer, leaving a turning radius without
    # taking the pedestrian waiting area out of the corner.
    for points in ([(100,258),(100,259),(99,260),(97,261),(92,262),(100,262)],
                   [(283,258),(283,259),(284,260),(286,261),(291,262),(283,262)],
                   [(100,317),(100,316),(99,315),(97,314),(92,313),(100,313)],
                   [(283,317),(283,316),(284,315),(286,314),(291,313),(283,313)]):
        p.poly(points,255)
    return base


def _lots(p,rng):
    LEFT,TOP,RIGHT,BOTTOM=p.extent
    y=TOP-15
    tones=('#232d3b','#26303f','#283240','#25303d')
    while y<BOTTOM:
        h=rng.randrange(16,25)
        x=LEFT-rng.randrange(30)
        while x<RIGHT:
            w=rng.randrange(23,43)
            p.rect(x,y,x+w-2,y+h-2,rng.choice(tones))
            if rng.randrange(7)==0:
                p.line([(x+2,y+2),(x+9,y+2)],'#34404b')
            x+=w
        y+=h


def _pave_walk(p,x0,y0,x1,y1,midblock=False):
    """Individual flags in a private front walk, or small blue setts in a mews."""
    x0,x1=round(min(x0,x1)),round(max(x0,x1))
    y0,y1=round(min(y0,y1)),round(max(y0,y1))
    if x1<=x0 or y1<=y0:
        return
    p.rect(x0,y0,x1,y1,'#454c53' if midblock else '#5b5b5d')
    if x1-x0<2 or y1-y0<2:
        return
    p.rect(x0+1,y0+1,x1-1,y1-1,'#37424f' if midblock else '#50535a')
    wide=x1-x0>y1-y0
    if wide:
        for x in range(x0+5,x1,8):
            p.line([(x,y0+1),(x,y1-1)],'#2f3b48' if midblock else '#42474d')
    else:
        for y in range(y0+4,y1,6):
            p.line([(x0+1,y),(x1-1,y)],'#2f3b48' if midblock else '#42474d')


def _private_paving(p,objects,cross=CROSS):
    _,TOP,_,BOTTOM=p.extent
    lo,hi=cross
    for x in MEWS:
        _pave_walk(p,x-5,TOP,x+5,BOTTOM,True)
        for y in range(TOP+37,BOTTOM,94):
            for off in (0,2,4):
                p.line([(x-3,y+off),(x,y+off)],'#5c666b')
    # Delivery access is drawn only where both rows have a gap, including trees.
    bounds=[_ground_bounds(obj) for obj in objects if obj.kind in ARCHITECTURE or obj.kind in ('tree','blossom','courtyard','vending','crates','bike')]
    for l,r in ((-485,-270),(-270,-62),(-62,74),(309,444),(444,657),(657,876)):
        intervals=sorted((top,bottom) for left,top,right,bottom in bounds if left<r and right>l)
        end=TOP
        previous=TOP
        for top,bottom in intervals+[(BOTTOM,BOTTOM)]:
            if top-end>10 and top-end<82:
                y=round((top+end)/2)
                if y-previous>115 and not lo-42<y<hi+38:
                    _pave_walk(p,l,y-2,r,y+2,True)
                    previous=y
            end=max(end,bottom)
    for site in objects:
        if site.kind not in ARCHITECTURE:
            continue
        x,y=_door(site)
        yaw=site.angle%360
        if yaw in (0,180):
            if yaw==0 and lo-79<y<lo:
                _pave_walk(p,x-5,y,x+5,lo-17)
            if yaw==180 and hi<y<hi+84:
                _pave_walk(p,x-5,hi+16,x+5,y)
        elif yaw in (90,270):
            avenue_front = (-58<site.x<192 and yaw==270) or (192<site.x<450 and yaw==90)
            if avenue_front:
                target=74 if site.x<192 else 309
            else:
                direction=1 if yaw==270 else -1
                options=[mx for mx in MEWS if direction*(mx-x)>0]
                if not options:
                    continue
                target=min(options,key=lambda mx:abs(mx-x))-4*direction
            _pave_walk(p,x,y-3,target,y+3,not avenue_front)
            if site.kind=='market-hall':
                h=round(40*site.scale*SQUASH)
                _pave_walk(p,x,site.y-h,x+(6 if target>x else -6),site.y+h)


def _sidewalks(p,rng,cross=CROSS):
    LEFT,TOP,RIGHT,BOTTOM=p.extent
    lo,hi=cross
    colors=('#3b4351','#394350','#3e4754','#414957')
    # Continuous, relatively light through-walks on the private-property side
    # of darker furnishing strips. The broad corner landing ties them together.
    for x0,x1,west in ((75,99,True),(284,308,False)):
        p.rect(x0,TOP,x1,BOTTOM,'#2b3441')
        walk=(x0,x0+12) if west else (x1-12,x1)
        strip=(x0+14,x1) if west else (x0,x1-14)
        for y in range(TOP-6,BOTTOM,10):
            p.rect(walk[0],y,walk[1],y+8,rng.choice(colors))
            p.line([(walk[0]+1,y),(walk[1]-1,y)],'#4b5360')
        for x in range(strip[0],strip[1],5):
            for y in range(TOP+(x%4)-7,BOTTOM,7):
                p.rect(x,y,min(strip[1],x+3),y+5,rng.choice(('#343b47','#353c49','#3a414b')))
    for y0,y1,north in ((lo-17,lo-1,True),(hi,hi+16,False)):
        p.rect(LEFT,y0,RIGHT,y1,'#2c3540')
        walk=(y0,y0+8) if north else (y1-8,y1)
        strip=(y0+10,y1) if north else (y0,y1-10)
        for x in range(LEFT-3,RIGHT,12):
            p.rect(x,walk[0],x+10,walk[1],rng.choice(colors))
            p.line([(x+1,walk[0]),(x+9,walk[0])],'#4a5360')
        for row in range(strip[0],strip[1],4):
            for x in range(LEFT-row%5,RIGHT,7):
                p.rect(x,row,x+5,min(row+2,strip[1]),rng.choice(('#353c47','#383f4b','#3a424c')))
    # Four unified landings. Slightly larger scored slabs read as waiting
    # spaces, distinct from the parallel bands of the normal sidewalks.
    for x0,x1 in ((75,99),(284,308)):
        for y0,y1 in ((lo-17,lo-1),(hi,hi+16)):
            p.rect(x0,y0,x1,y1,'#454b54')
            for x in range(x0+6,x1,9):
                p.line([(x,y0),(x,y1)],'#373e49')
            for y in range(y0+6,y1,7):
                p.line([(x0,y),(x1,y)],'#373e49')


def _wet_asphalt(image,mask,extent=EXTENT,cross=CROSS,lanes=(275,301)):
    LEFT,TOP=extent[:2]
    yy,xx=np.nonzero(np.asarray(mask))
    x=(xx+LEFT).astype(np.float32)
    y=(yy+TOP).astype(np.float32)
    vertical=np.clip((abs(y-sum(cross)/2)-(cross[1]-cross[0])/2+6)/20,0,1)
    horizontal=np.clip((abs(x-192)-82)/30,0,1)
    wear=np.zeros(len(x),np.float32)
    for center in (141,175,209,243):
        wear+=np.exp(-((abs(x-center)-6.4)/4.3)**2)*vertical
    for center in lanes:
        wear+=np.exp(-((abs(y-center)-4.5)/3.1)**2)*horizontal
    grain=(np.sin(x*.32+y*.023)+np.cos(y*.23-x*.017)*.8
           +2.1*wear+.8*np.sin(x*.055+y*.073))
    rand=np.random.default_rng(45591)
    speck=rand.uniform(0,1,len(x))
    grain+=np.where(speck>.981,5,np.where(speck<.036,-2.4,0))
    arr=np.array(image)
    arr[yy,xx]=np.clip((22,33,48)+grain[:,None]*np.array([.7,.9,1.1]),0,255)
    return Image.fromarray(arr)


def _curbs(image,mask,extent=EXTENT,cross=CROSS):
    LEFT,TOP=extent[:2]
    lo,hi=cross
    # The art pixels immediately outside the roadway form a continuous stone
    # ring. Dilation also follows the diagonal corner cuts.
    m=np.asarray(mask)>0
    edge=(np.asarray(mask.filter(ImageFilter.MaxFilter(5)))>0)&~m
    iy,ix=np.nonzero(edge)
    x,y=ix+LEFT,iy+TOP
    vertical=(y<lo-8)|(y>hi+7)
    course=np.where(vertical,y,x)
    void=course%13==1
    arr=np.array(image)
    stone=np.where((course//13)%3==0,6,0)-np.where(void,28,0)
    arr[iy,ix]=np.clip(np.array((84,90,99))+stone[:,None],0,255)
    out=Image.fromarray(arr)
    p=GroundPen(out,extent)
    # Cast iron gutter drains occur midblock. Ramps stay flush with the road.
    for x in (96,286):
        for original_y in (36,117,224,351,478,612,731):
            y=original_y+(lo-CROSS[0] if original_y<288 else hi-CROSS[1])
            p.rect(x-2,y,x+1,y+8,'#26333e')
            for dy in (1,3,5,7):
                p.line([(x-2,y+dy),(x+1,y+dy)],'#68757a')
    for y in (lo-3,hi+2):
        for x in (-322,-158,-4,397,542,787):
            p.rect(x,y-1,x+9,y+1,'#26333e')
            for dx in (1,3,5,7):
                p.line([(x+dx,y-1),(x+dx,y+1)],'#68757a')
    return out


def _markings(image):
    ink=Image.new('RGBA',SIZE)
    p=GroundPen(ink)
    mustard='#bb975e'
    half='#927749'
    gray='#939d9c'
    white='#b5b9af'
    # Asphalt markings terminate upstream of each crossing and resume beyond it.
    for start,end in ((TOP,242),(334,BOTTOM)):
        for x,tone in ((190,mustard),(193,half)):
            p.rect(x,start,x+1,end,tone)
        for x in (157,225):
            for y in range((start//34)*34,end+1,34):
                a,b=max(start,y),min(end,y+13)
                if a<=b:p.rect(x,a,x+1,b,gray)
    for start,end in ((LEFT,78),(307,RIGHT)):
        for y,tone in ((286,mustard),(289,half)):
            p.rect(start,y,end,y,tone)
    # North/south stop stripes only span the inbound half. The other half
    # remains open for vehicles leaving the intersection.
    p.rect(194,243,282,245,white)
    p.rect(101,331,189,333,white)
    p.rect(79,263,81,285,white)
    p.rect(303,290,305,312,white)
    for y in (247,323):
        for x in range(101,283,11):
            p.rect(x,y,x+5,y+6,white)
    for x in (84,294):
        for y in range(263,313,8):
            p.rect(x,y,x+6,y+3,white)
    # Shared through/right arrows in the two center lanes, before the stop bars.
    for x,y,d in ((175,358,-1),(209,217,1)):
        lateral=-d
        p.rect(x-1,y-5,x+1,y+5,gray)
        p.poly([(x,y+d*9),(x-4,y+d*3),(x+4,y+d*3)],gray)
        p.line([(x,y-d*2),(x+2*lateral,y),(x+5*lateral,y+d),(x+8*lateral,y+d)],gray,2)
        p.poly([(x+11*lateral,y+d),(x+6*lateral,y+d-3),(x+6*lateral,y+d+3)],gray)

    _bay_markings(p,BAYS,white,gray)
    return _weathered_paint(image,ink)


def _bay_markings(p,bays,white,gray):
    for bay in bays:
        west=bay.bank=='west'
        edge=bay.right-2 if west else bay.left+1
        curb=bay.left+3 if west else bay.right-4
        direction=-1 if west else 1
        for y,step in ((bay.top+1,1),(bay.bottom-2,-1)):
            p.line([(edge+6*direction,y),(edge,y),(edge,y+4*step)],white)
            p.line([(curb,y),(curb-3*direction,y)],gray)
        for y in (bay.top+13,bay.top+23):
            p.line([(edge,y),(edge,y+3)],gray)
        cx,cy=map(round,bay.center)
        for row,digits in enumerate(('1110','1001','1110','1000','1000')):
            for col,digit in enumerate(digits):
                if digit=='1':
                    x=cx-4+2*(col if west else 3-col)
                    y=cy-4+round((row if west else 4-row)*1.55)
                    p.rect(x,y,x+1,y+1,'#929e9f')


def _weathered_paint(image,ink):
    a=np.array(ink)
    yy,xx=np.nonzero(a[...,3])
    grain=np.random.default_rng(820).uniform(0,1,len(xx))
    # The paint weathers toward asphalt rather than losing whole zebra bars.
    coverage=np.where(grain<.025,.41,np.where(grain<.095,.68,.88))
    a[yy,xx,3]=(coverage*255).astype(np.uint8)
    out=image.convert('RGBA')
    out.alpha_composite(Image.fromarray(a))
    return out.convert('RGB')


def _ramps(p,cross=CROSS):
    lo,hi=cross
    for y in (lo-15,hi+9):
        for x in (95,284):
            p.rect(x,y,x+4,y+6,'#67665e')
            p.rect(x+1,y+1,x+3,y+5,'#9a8a65')
            for off in (1,3,5):
                p.rect(x+2,y+off,x+2,y+off,'#c0a675')
    for x in (84,294):
        for y in (lo-5,hi):
            p.rect(x,y,x+6,y+4,'#6d6b60')
            p.rect(x+1,y+1,x+5,y+3,'#998d69')
            for off in (2,4):
                p.rect(x+off,y+2,x+off,y+2,'#b9a67d')


def _lamp_pools(image,objects,road,extent=EXTENT,cross=CROSS):
    LEFT,TOP=extent[:2]
    SIZE=image.size
    lo,hi=cross
    image=np.array(image)
    road=np.asarray(road)>0
    for obj in objects:
        if obj.kind!='lantern':continue
        if hasattr(obj,'local'):
            x,y=obj.local(9.5,3.5,0)
        else:
            x,y=round(obj.x),round(obj.y)
        ix,iy=x-LEFT,y-TOP
        x0,x1=max(0,ix-47),min(SIZE[0],ix+48)
        y0,y1=max(0,iy-40),min(SIZE[1],iy+42)
        if x0>=x1 or y0>=y1: continue
        yy,xx=np.ogrid[y0:y1,x0:x1]
        dx,dy=xx-ix,yy-iy
        onroad=road[y0:y1,x0:x1]
        pool=np.exp(-(dx/14)**2-(dy/14)**2)+.34*np.exp(-(dx/30)**2-(dy/25)**2)
        added=pool[...,None]*np.where(onroad[...,None],(40,24,8),(66,41,16))
        # Distorted, broken light silhouettes collect in the nearest gutter.
        left_edge=min((100,283),key=lambda at:abs(x-at))
        side_edge=min((lo,hi-1),key=lambda at:abs(y-at))
        if abs(x-left_edge)<35 or abs(y-side_edge)<26:
            if abs(x-left_edge)<abs(y-side_edge)/SQUASH:
                longitudinal=dy
                across=xx+LEFT-(left_edge+(2 if left_edge==100 else -2))
            else:
                longitudinal=dx
                across=yy+TOP-(side_edge+(2 if side_edge==lo else -2))
            wave=np.sin(longitudinal*.72+np.cos(longitudinal*.19))*1.15
            broken=.28+.72*((np.cos(longitudinal*1.57+np.sin(across*.4))+1)/2)**2
            reflection=np.exp(-((across-wave)/2.3)**2-(longitudinal/24)**2)*broken
            added+=(onroad*reflection)[...,None]*(106,65,21)
        patch=image[y0:y1,x0:x1]
        patch[:]=np.clip(patch.astype(np.float32)+added,0,255)
    return Image.fromarray(image)


def _paved_atlas(objects,extent,cross,courts):
    LEFT,TOP,RIGHT,BOTTOM=extent
    SIZE=(RIGHT-LEFT,BOTTOM-TOP)
    rng=random.Random(9219)
    pavement=Image.new('RGB',SIZE,'#1c2635')
    p=GroundPen(pavement,extent)
    _lots(p,rng)
    _private_paving(p,objects,cross)
    for left,top,right,bottom in courts:
        if not any(obj.kind=='blossom' and left<=obj.x<right and top<=obj.y<bottom
                   for obj in objects):
            continue
        west=right<100
        court=_court(right-left,bottom-top,left+top,False)
        if west: court=court.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        pavement.paste(court,(left-LEFT,top-TOP),court)
        _pave_walk(p,right if west else 309,bottom-9,74 if west else left,bottom-5)
    for site in objects:
        if site.kind in ('tree','blossom'):
            in_court=any(l<=site.x<r and t<=site.y<b for l,t,r,b in courts)
            stamp=_tree_surround(site,in_court)
            pavement.paste(stamp,(round(site.x)-LEFT-stamp.width//2,
                                  round(site.y)-TOP-stamp.height//2),stamp)
    _sidewalks(p,rng,cross)
    return pavement


def ground_atlas(objects):
    """One RGB ground atlas at a pixel per world X and per legacy Y unit."""
    from junction_lots import CHERRY_COURTS
    objects=list(objects)
    pavement=_paved_atlas(objects,EXTENT,CROSS,CHERRY_COURTS)
    mask=_road_mask()
    pavement=_curbs(_wet_asphalt(pavement,mask),mask)
    pavement=_markings(pavement)
    _ramps(GroundPen(pavement))
    return _lamp_pools(pavement,objects,mask)

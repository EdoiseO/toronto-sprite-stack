"""Native pixel ground and lamp locations for Night Avenue."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

from details import pavement


WIDTH, HEIGHT = 384, 576
ROAD_LEFT, ROAD_RIGHT = 140, 244
LAMPS = [
    (136, 34), (136, 143), (136, 252), (136, 367), (136, 482), (136, 590),
    (248, -9), (248, 89), (248, 199), (248, 310), (248, 418), (248, 533),
]


def _surface(kind):
    """Read the top voxel under each ground pixel from the approved paving model."""
    volume = pavement(kind)[::-1]
    top = (volume[..., 3] > 0).argmax(0)
    yy, xx = np.indices(top.shape)
    return volume[top, yy, xx, :3]


def _lots(image, rng):
    draw = ImageDraw.Draw(image)
    # Narrow service aprons between the building foundations.
    for left, right in [(0, 115), (269, WIDTH)]:
        y = -12
        while y < HEIGHT:
            depth = rng.randrange(17, 28)
            x = left - rng.randrange(5, 30)
            while x < right:
                width = rng.randrange(22, 43)
                tone = rng.choice(('#222a38', '#252e3c', '#263040', '#202b3a'))
                start,end=max(x,left),min(x+width-2,right-1)
                if start<=end:
                    draw.rectangle((start,y,end,y+depth-2),fill=tone)
                x += width
            y += depth
        for _ in range(18):
            x,y = rng.randrange(left+1,right-12),rng.randrange(HEIGHT)
            draw.line((x,y,x+8,y),fill='#35414b')
            draw.line((x+8,y,x+8,y+2),fill='#35414b')


def _paving(image, rng, tile):
    draw = ImageDraw.Draw(image)
    tones = [tile[y,x].astype(float) for y,x in [(1,1),(1,12),(6,8)]]
    grate = Image.fromarray(np.uint8(tile[8:25,13:26]*.66)).resize((7,10),Image.Resampling.NEAREST)
    # The broad flagstones make one uninterrupted walking strip on each bank.
    # Smaller pavers occupy the strip shared by streetlights, poles and drains.
    for east in (False, True):
        def across(offset):
            return 268-offset if east else 115+offset

        def course(a,b,y,end,color):
            l,r=sorted((across(a),across(b)))
            draw.rectangle((l,y,r,end),fill=color)

        course(0,24,0,HEIGHT,(41,48,61))
        y=-rng.randrange(10)
        while y < HEIGHT:
            depth=rng.choice((8,10,11,12))
            tone=rng.choice(tones)*rng.uniform(.62,.69)
            course(0,11,y,y+depth-2,tuple(tone.astype(int)))
            course(1,10,y,y,tuple((tone+5).astype(int)))
            y+=depth
        for start,end in ((13,17),(19,22)):
            y=-rng.randrange(7)
            while y<HEIGHT:
                depth=rng.choice((5,7,8))
                tone=rng.choice(tones)*rng.uniform(.45,.55)
                course(start,end,y,y+depth-2,tuple(tone.astype(int)))
                y+=depth
        y = -7
        while y < HEIGHT:
            length = rng.randrange(11,19)
            fill=tuple((tile[1,28]*rng.uniform(.56,.67)).astype(int))
            course(23,24,y,y+length-2,fill)
            y+=length
        for y in ((23,144,294,444,555) if east else (86,204,333,471)):
            image.paste(grate,(min(across(15),across(21)),y))


def _asphalt(image, rng, tile):
    y,x=np.indices((HEIGHT,WIDTH))
    # Continuous wear patterns span tile boundaries. Restrict lighter aggregate
    # to short mineral clusters and shallow water gathered near the gutter.
    base=tile[1,1].astype(float) * (.64,.73,.84)
    edge=np.minimum(abs(x-ROAD_LEFT),abs(x-(ROAD_RIGHT-1)))
    lane_wear=np.exp(-((x-166)/12)**2)+np.exp(-((x-218)/12)**2)
    tone=np.round(1.4*np.cos(x*.27+y*.018)+np.sin(y*.071)+2.8*lane_wear)
    road=base+tone[...,None]*np.array([.65,.8,1.])
    road-=np.exp(-edge/4)[...,None]*(4,4,4)
    arr=np.asarray(image).copy()
    arr[:,ROAD_LEFT:ROAD_RIGHT] = road[:,ROAD_LEFT:ROAD_RIGHT].astype(np.uint8)
    image=Image.fromarray(arr)
    draw=ImageDraw.Draw(image)
    for _ in range(2350):
        x=rng.randrange(ROAD_LEFT,ROAD_RIGHT)
        y=rng.randrange(HEIGHT)
        gutter=min(x-ROAD_LEFT,ROAD_RIGHT-1-x)<9
        if not gutter and rng.random()<.58:continue
        ink=rng.choice(('#283749','#283a4e','#253448','#1b293a')) if gutter else rng.choice(('#1c2b40','#1c2e43','#17273d'))
        draw.line((x,y,min(ROAD_RIGHT-1,x+rng.choice((0,1,1,2))),y),fill=ink)
    for edge in (ROAD_LEFT+4, ROAD_RIGHT-5):
        for _ in range(85):
            x=edge+rng.randint(-3,3);y=rng.randrange(HEIGHT)
            draw.line((x,y,x,y+rng.randrange(2,9)), fill=rng.choice(('#293c50','#314255','#243348')))
    paint=tile[9,16].astype(float)
    for y in range(-8,HEIGHT,34):
        draw.rectangle((191,y,192,y+15),fill=tuple((paint*(.90,.84,.72)).astype(int)))
        draw.line((192,y+2,192,y+13),fill=tuple((paint*(.67,.64,.60)).astype(int)))
        draw.point((191,y+15),fill='#605947')
    return image


def _lamp_light(image):
    pixels=np.asarray(image).astype(float)
    y,x=np.indices((HEIGHT,WIDTH))
    road=(x>=ROAD_LEFT)&(x<ROAD_RIGHT)
    rng=np.random.default_rng(2731)
    # Ripple heights stay coherent along a few pixels of each horizontal ripple.
    ripples=rng.random((HEIGHT, math.ceil(WIDTH/3))).repeat(3,axis=1)[:,:WIDTH]
    small=rng.random((HEIGHT,WIDTH))
    for lamp_x,lamp_y in LAMPS:
        direction=1 if lamp_x<WIDTH//2 else -1
        lamp_head_x=lamp_x+direction*4
        dy=y-lamp_y
        pool=np.exp(-((x-lamp_head_x)/12.0)**2-(dy/21.0)**2)
        shoulder=np.exp(-((x-lamp_head_x)/26.0)**2-(dy/40.0)**2)
        # Most of the diffuse pool falls on stone; asphalt predominantly
        # catches stretched, broken specular highlights along its wet edge.
        pixels+=pool[...,None]*np.where(road[...,None],(24,15,5),(76,49,21))
        pixels+=shoulder[...,None]*np.where(road[...,None],(9,5,1),(28,16,7))
        curb=ROAD_LEFT+2 if direction==1 else ROAD_RIGHT-3
        wobble=.8*np.sin(dy*.41)+.65*np.sin(dy*.16)
        width=2.2+np.maximum(dy,0)*.06
        spine=np.exp(-((x-curb-wobble)/width)**2)
        along=np.where(dy>=0,np.exp(-(dy/28)**2),np.exp(-(dy/7)**2))
        glint=spine*along*np.where(ripples>.48,.48+.80*small,.13)
        pixels+=(glint*road)[...,None]*(133,80,29)
        side_spine=np.exp(-((x-lamp_head_x-wobble)/2.6)**2)
        pixels+=(side_spine*along*np.maximum(ripples-.4,0))[...,None]*(38,27,11)
    return Image.fromarray(np.uint8(np.clip(np.round(pixels),0,255)))


def ground():
    """Unoccupied road and adjoining paving, in shared screen-space coordinates."""
    rng=random.Random(3708)
    image=Image.new('RGB',(WIDTH,HEIGHT),'#1c2533')
    _lots(image,rng)
    _paving(image,rng,_surface('sidewalk'))
    image=_asphalt(image,rng,_surface('asphalt'))
    return _lamp_light(image)

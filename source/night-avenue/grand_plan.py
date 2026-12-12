"""North-up guide to the truck movements, sidewalks and signals in the minute film."""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from avenue_parking import MAX_STAY, PARKING_HOURS, RATE_LABEL
from avenue_plan import Map, font
from avenue_sprites import ARCHITECTURE, scene_model
from grand_ground import BAYS, CROSS, EXTENT, SIZE, GroundPen, _markings, _private_paving, _road_mask
from grand_lots import BATH, CLOCK, MARKET, THEATER, CHERRY_COURTS, district
from grand_traffic import DRIVERS, FPS, ORIGIN, signal_state
from junction_signals import SIGNAL_SIZES, _BASE_CENTER, _HEAD_CENTERS
from studio import SQUASH


OUTPUT = Path(__file__).resolve().parent / 'city' / 'grand-crossing' / 'Grand Crossing plan.png'
FOCUS = (-152, 67, 536, 520)
PAPER, INK, TEXT, LINE = '#f6f3e9', '#223632', '#496059', '#c0c7b8'
ROAD, WALK = '#515f62', '#adcebb'
ROUTE = {'semi': '#ffd45a', 'recovery': '#aaafff', 'farm-truck': '#6fe3c3',
         'mixer': '#6fe3c3', 'moving-truck': '#e4e9ef', 'tipper': '#e4e9ef'}
LABELS = {'semi': 'Tractor-trailer', 'recovery': 'Recovery truck', 'farm-truck': 'Farm truck',
          'mixer': 'Concrete mixer', 'moving-truck': 'Moving truck', 'tipper': 'Dump truck'}
DIRECTIONS = {'N': 'North', 'S': 'South', 'E': 'East', 'W': 'West'}
PHASE_FRAME = 8 * FPS


def _sample(image, m):
    l,t,r,b = m.extent
    origin_x, origin_y = EXTENT[:2]
    return image.crop((l-origin_x,t-origin_y,r-origin_x,b-origin_y)).resize(
        m.image.size, Image.Resampling.NEAREST)


def _roadbed(m, objects):
    l,t,r,b = m.extent
    aprons = Image.new('RGBA', SIZE)
    _private_paving(GroundPen(aprons), objects)
    m.image.paste('#ced2c8', (0,0,*m.image.size), _sample(aprons.getchannel('A'), m))
    for bounds in CHERRY_COURTS:
        m.rect(bounds, '#c6d1aa')
    for left,right,path in ((75,99,75),(284,308,296)):
        m.rect((left,t,right,b),'#d8d8c9')
        m.rect((path,t,path+12,b), WALK)
    for top,bottom,path in ((205,221,205),(354,370,362)):
        m.rect((l,top,r,bottom),'#d8d8c9')
        m.rect((l,path,r,path+8), WALK)
    m.image.paste(ROAD,(0,0,*m.image.size), _sample(_road_mask(), m))
    paint = np.array(_sample(_markings(Image.new('RGB', SIZE)), m)).astype(int)
    gold = paint[...,0] > paint[...,2] + 10
    active = paint.max(axis=2) > 15
    rgb = np.array(m.image)
    rgb[active] = (173,181,174)
    rgb[gold] = (223,189,125)
    m.image.paste(Image.fromarray(rgb))
    for bay in BAYS:
        m.rect((bay.left+1,bay.top+1,bay.right-2,bay.bottom-2), '#617e84','#c4d8d2')
        m.pen.text(m.point(*bay.center), 'P', fill='white', font=font(20,'bold'),anchor='mm')


def _signal(m, site):
    width,depth,_ = SIGNAL_SIZES[site.kind]
    a = math.radians(site.angle)
    def local(x,y):
        dx,dy = x-width/2,y-depth/2
        return m.point(site.x+math.cos(a)*dx-math.sin(a)*dy,
                       site.y+SQUASH*(math.sin(a)*dx+math.cos(a)*dy))
    base = local(*_BASE_CENTER)
    heads = [local(cx,6) for cx in _HEAD_CENTERS[site.kind]]
    pen = m.pen
    pen.line([base,heads[-1]], fill='#344746', width=4)
    pen.ellipse((base[0]-3,base[1]-3,base[0]+3,base[1]+3), fill='#23302b',outline='#e9e4c8')
    approach = {0:'N',90:'E',180:'S',270:'W'}[site.angle%360]
    lamp = {'red':'#fa7b72','green':'#8fdf8b','amber':'#f1bf5a'}[signal_state(PHASE_FRAME,approach)]
    for x,y in heads:
        dx,dy = -math.sin(a),math.cos(a)
        def xy(side, along):
            return x+side*dy+along*dx, y-side*dx+along*dy
        pen.polygon([xy(-6,-5),xy(6,-5),xy(6,4),xy(0,8),xy(-6,4)],fill='#243b3b',outline='#f2eee1')
        pen.ellipse((x-3,y-3,x+3,y+3),fill=lamp)


def _arrowhead(p, point, vx, vy, color, length=13):
    x,y = point
    hyp = math.hypot(vx,vy)
    vx,vy = vx/hyp,vy/hyp
    p.polygon([(x+vx*length*.55,y+vy*length*.55),
               (x-vx*length*.55-vy*length*.46,y-vy*length*.55+vx*length*.46),
               (x-vx*length*.55+vy*length*.46,y-vy*length*.55-vx*length*.46)], fill=color)


def _routes(m, trucks):
    # Keep the short through paths near the outer edges so the turns read at the center.
    for kind in ('moving-truck','tipper','farm-truck','mixer','recovery','semi'):
        driver = trucks[kind]
        route = driver.route
        straight = route.turn == 'through'
        start = -33 if straight else route.start_s-34
        end = 21 if straight else route.end_s+42
        def point(d):
            x,y = route.point(d)
            return m.point(ORIGIN[0]+x, ORIGIN[1]+y*SQUASH)
        ds = np.linspace(start,end,math.ceil((end-start)/3)+1)
        pts = [point(d) for d in ds]
        p = m.pen
        p.line(pts, fill='#344847',width=7 if kind=='semi' else 6,joint='curve')
        p.line(pts, fill=ROUTE[kind],width=4 if kind=='semi' else 3,joint='curve')
        for d in ([end-5] if straight else [route.start_s+route.radius*.73,end-6]):
            _arrowhead(p,point(d),*route.tangent(d),ROUTE[kind],13)


def _truck_side(kind):
    """Rotate the topmost occupied voxel of each column into a nose-right profile."""
    solid = scene_model(kind)[0]
    mask = solid[...,3]>0
    h,d,w = mask.shape
    y,x = np.indices((d,w))
    top = h-1-mask[::-1].argmax(axis=0)
    rgba = solid[top,y,x].copy()
    rgba[...,3] = mask.any(axis=0)*255
    image = Image.fromarray(rgba).transpose(Image.Transpose.ROTATE_90)
    image = image.crop(image.getbbox())
    return image


def _truck_movement(driver):
    route = driver.route
    inbound = DIRECTIONS[route.approach]+'bound'
    if route.turn=='through':
        return inbound+' through'
    dx,dy = route.out
    outbound = {(1,0):'east',(-1,0):'west',(0,1):'south',(0,-1):'north'}[(dx,dy)]
    return f'{inbound} · {route.turn} to {outbound}'


def _plate(objects,trucks):
    m = Map(FOCUS,1.48)
    _roadbed(m,objects)
    for obj in objects:
        m.stamp(obj,False)
        if obj.kind=='pay-station':
            x,y=m.point(obj.x,obj.y)
            m.pen.rounded_rectangle((x-4,y-5,x+4,y+5),2,fill='#28484b',outline='#efedcb')
    for obj,label in ((BATH,'Bathhouse'), (CLOCK,'Clock tower'),(MARKET,'Market hall'),(THEATER,'Cinema')):
        x,y=m.point(obj.x,obj.y)
        m.pen.text((x,y),label,fill=INK,font=font(16,'bold'),anchor='mm',
                   stroke_width=2,stroke_fill='#e4d5c1')
    _routes(m,trucks)
    for site in objects:
        if site.kind in SIGNAL_SIZES:
            _signal(m,site)
    return m


def _legend(page, x, y, width, trucks):
    p = ImageDraw.Draw(page)
    p.text((x,y),'Truck movements',font=font(31,'serif'),fill=INK,anchor='lt')
    y += 56
    for kind,name in LABELS.items():
        im = _truck_side(kind)
        scale = min(1.03, 105/im.width)
        im = im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.NEAREST)
        p.rounded_rectangle((x,y,x+110,y+50),radius=4,fill=ROAD)
        p.line((x+4,y+43,x+106,y+43), fill=ROUTE[kind],width=3)
        page.paste(im,(x+(110-im.width)//2,y+(44-im.height)//2),im)
        p.text((x+124,y+4),name,font=font(18,'bold'),fill=INK,anchor='lt')
        p.text((x+124,y+29),_truck_movement(trucks[kind]),font=font(14),fill=TEXT,anchor='lt')
        y += 66
    y += 3
    p.line((x,y,x+width,y), fill=LINE,width=2)
    y += 28
    p.text((x,y),'Signal phasing',font=font(29,'serif'),fill=INK,anchor='lt')
    y += 49
    chart_x, chart_width = x+34, width-36
    phase_colors = {'red':'#ba736b','amber':'#d7a24c','green':'#5a9470'}
    for a in ('N','S','E','W'):
        p.text((x+6,y+6),a,font=font(15,'bold'),fill=INK,anchor='lm')
        state = signal_state(0,a)
        start = 0
        for frame in range(1,60*FPS+1):
            value = signal_state(frame,a) if frame<60*FPS else None
            if value!=state:
                l = chart_x+round(start*chart_width/(60*FPS))
                r = chart_x+round(frame*chart_width/(60*FPS))
                p.rectangle((l,y,r-1,y+10), fill=phase_colors[state])
                start,state = frame,value
        y += 22
    for sec in (0,15,30,45,60):
        cx=chart_x+round(sec*chart_width/60)
        p.line((cx,y-5,cx,y-1), fill=TEXT)
        p.text((cx,y+4),f'{sec}s',fill=TEXT,font=font(13),anchor='rt' if sec==60 else 'lt' if sec==0 else 'mt')
    y += 38
    p.text((x,y),'Signal heads on the map show 8 seconds.',fill=TEXT,font=font(15),anchor='lt')
    y += 40
    p.line((x,y,x+width,y),fill=LINE,width=2)
    y += 27
    p.text((x,y),'Curb parking',font=font(29,'serif'),fill=INK,anchor='lt')
    y += 50
    p.rounded_rectangle((x,y,x+43,y+40),radius=4,fill='#617e84')
    p.text((x+21,y+19),'P',font=font(25,'bold'),anchor='mm',fill='white')
    p.text((x+58,y+1),RATE_LABEL,font=font(21,'bold'),anchor='lt',fill=INK)
    p.text((x+58,y+27),PARKING_HOURS,font=font(15),anchor='lt',fill=TEXT)
    y += 64
    p.text((x,y),f'Two bays per curb · {MAX_STAY} maximum',fill=TEXT,font=font(16),anchor='lt')
    p.text((x,y+25),'Free overnight.',fill=TEXT,font=font(16),anchor='lt')
    return y+43


def create_plan():
    trucks = {d.kind:d for d in DRIVERS if d.kind in LABELS}
    m = _plate(district(),trucks)
    margin, gutter, side, top = 42, 35, 335, 145
    width = margin*2+m.image.width+gutter+side
    height = top+m.image.height+48
    page = Image.new('RGB',(width,height),PAPER)
    p = ImageDraw.Draw(page)
    p.text((margin,23),'NIGHT AVENUE',fill='#4d7967',font=font(16,'bold'),anchor='lt')
    p.text((margin-2,46),'Grand Crossing',fill=INK,font=font(57,'serif'),anchor='lt')
    p.text((width-margin,75),'Four approaches · Two lanes in each direction',fill=TEXT,font=font(20),anchor='rt')
    p.line((margin,120,width-margin,120),fill=LINE,width=2)
    page.paste(m.image,(margin,top))
    p.rectangle((margin,top,margin+m.image.width-1,top+m.image.height-1),outline='#a5b3a4')
    x,y=margin+24,top+24
    p.rounded_rectangle((x-13,y-13,x+58,y+14),radius=3,fill=PAPER)
    p.polygon([(x,y-7),(x-6,y+7),(x,y+4),(x+6,y+7)],fill=INK)
    p.text((x+10,y),'North',font=font(14,'bold'),fill=INK,anchor='lm')
    end = _legend(page,margin+m.image.width+gutter,top+4,side,trucks)
    if end>height-margin:
        raise ValueError('Legend extends below the bottom margin')
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    page.save(OUTPUT,optimize=True)
    return OUTPUT


if __name__=='__main__':
    print(create_plan())

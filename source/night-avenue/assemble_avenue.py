"""Render the assembled Night Avenue still and 12-second loop.

Run python assemble_avenue.py with Pillow, NumPy and FFmpeg. The authoritative
models are the approved PNG strips in sprites/stacks, positioned by ground pivot.
"""
import argparse
from dataclasses import dataclass
from pathlib import Path
from functools import lru_cache
import math
import subprocess

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from avenue_ground import ground, LAMPS, WIDTH, HEIGHT
from avenue_lighting import static_glow, vehicle_reflections
from avenue_landscape import landscape_overlay
from avenue_outer_lots import outer_sites
from avenue_parking import fixtures as parking_fixtures, parked, draw_bays
from avenue_sprites import ASSETS, get_sprite, get_roof_sprite, load_stack, scene_model
from avenue_steam import steam, ANCHOR
from avenue_traffic import traffic, FRAME_COUNT, FPS
from studio import SQUASH

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / 'city'
SIZE = WIDTH, HEIGHT
SCALE = 3


@dataclass(frozen=True)
class Site:
    kind: str
    x: int
    y: int
    angle: float = 0
    scale: float = 1.
    attachments: tuple = ()
    # Sort by the ground at the building's front, independently of roof height.
    front: int = 0

    def layers(self):
        if self.attachments:
            return get_roof_sprite(self.kind, self.angle, self.scale, self.attachments)
        return get_sprite(self.kind, self.angle, self.scale)

    def local(self, x, y, z):
        w,d,_ = ASSETS[self.kind]['modelSizeXYZ']
        x -= w/2
        y -= d/2
        c,s = math.cos(math.radians(self.angle)),math.sin(math.radians(self.angle))
        return (round(self.x+self.scale*(c*x-s*y)),
                round(self.y+self.scale*(SQUASH*(s*x+c*y)-z)))


# Each frontage is anchored at the street-facing edge of its actual solid,
# including the furthest projecting awning, marquee or entrance step.
@lru_cache(maxsize=None)
def front_reach(kind, attachments):
    volume,_=scene_model(kind,attachments)
    occupied_y=np.where((volume[...,3]>0).any(axis=(0,2)))[0]
    return occupied_y[-1]+1-volume.shape[1]/2


def frontage(kind, bank, y, scale, attachments=()):
    west=bank=='west'
    reach=front_reach(kind,attachments)*scale
    pivot=round(86-reach) if west else round(298+reach)
    return Site(kind,pivot,y,-90 if west else 90,scale,attachments,
                round(ASSETS[kind]['modelSizeXYZ'][0]*scale*SQUASH/2))


BATH = frontage('bathhouse','west',207,1.48,(('bath-sign',68,35,6,.63),))
THEATER = frontage('theater','east',225,1.55,(('condenser',32,12,29,.51),))
WEST_SHOP = frontage('shop','west',618,1.52,(('cistern',48,21,19,.68),))
EAST_SHOP = frontage('shop','east',23,1.51,
                     (('skylight',24,16,28,1.08),('condenser',49,25,19,.50)))
EAST_TERRACE = frontage('rowhouse','east',425,1.52)
CROSSINGS = [(135,80,249,72),(135,294,249,282),(135,498,249,483)]


def sites():
    west = [
        frontage('shop','west',-150,1.50), frontage('mansion-tower','west',-62,1.43),
        frontage('apartments','west',25,1.45,(('balcony',37,40,6,.55),)),
        frontage('balcony-flats','west',112,1.40), BATH,
        frontage('clock-tower','west',343,1.57), frontage('market-hall','west',435,1.48),
        frontage('rowhouse','west',534,1.5), WEST_SHOP,
        frontage('apartments','west',705,1.50), frontage('tankhouse','west',795,1.49),
    ]
    east = [
        frontage('tankhouse','east',-150,1.46), frontage('warehouse','east',-64,1.48),
        EAST_SHOP, frontage('glass-tower','east',122,1.37), THEATER,
        frontage('corner-hotel','east',343,1.51), EAST_TERRACE,
        frontage('mansion-tower','east',512,1.54),
        frontage('market-hall','east',601,1.39),
        frontage('apartments','east',696,1.51,(('vent',53,25,29,.64),)),
        frontage('shop','east',785,1.50),
    ]
    # Single planting lines sit on private land behind the public walking bands.
    # The gaps coincide with entrances to the two courts and the delivery bays.
    street = []
    for x, stations in [(102,(-117,-32,66,158,313,395,484,568,659,744)),
                        (282,(-100,-20,68,165,394,470,553,646,740))]:
        for i,y in enumerate(stations):
            street.append(Site('tree',x,y,(0,90,180,270)[i%4],(1.0,.95,1.03)[i%3]))
    courts = [
        Site('courtyard',41,269,0,1.08),
        Site('blossom',80,269,270,1.24), Site('lantern',19,278,0,.70),
        Site('blossom',290,285,90,1.22),
    ]
    # Bikes park lengthwise; vending units and delivery crates use frontage
    # bays. Street lamps and pole bases are in a separate strip at the curb.
    furnishings = [
        # Tucked against a side bay of each facade; leave the central doors clear.
        Site('vending',83,230,-90,.91), Site('vending',293,576,90,.88),
        # Cycle parking at the flats, rowhouses, theater, apartments and shop.
        Site('bike',103,90,90,.82), Site('bike',102,506,90,.83),
        Site('bike',282,42,90,.84), Site('bike',282,259,90,.77),
        Site('bike',282,536,90,.84),
        # Supplies belong by the markets' loading doors, away from the avenue.
        Site('crates',21,452,90,.79), Site('crates',359,618,90,.78),
    ]
    fixtures = [Site('lantern',x,y,0 if x<WIDTH/2 else 180,1.06) for x,y in LAMPS]
    for lx,ly,rx,ry in CROSSINGS:
        fixtures.extend((Site('pole',lx,ly,0,1.24),Site('pole',rx,ry,0,1.24)))
    return outer_sites()+west+east+street+courts+furnishings+fixtures+parking_fixtures()+parked()


def utility_wires():
    image=Image.new('RGBA',SIZE)
    pen=ImageDraw.Draw(image)
    model=load_stack('wire')
    column_heights=[]
    for i in range(2,model.shape[2]-2):
        levels=np.nonzero(model[:,2,i,3])[0]
        column_heights.append(levels.mean())
    depth=np.max(column_heights)-np.asarray(column_heights)
    depth/=depth.max()
    for lx,ly,rx,ry in CROSSINGS:
        for off,fall in [(-3,6.),(3,8.)]:
            x0,x1=lx+off,rx+off
            route=[]
            for x in range(x0,x1+1):
                t=(x-x0)/(x1-x0)
                dip=np.interp(t,np.linspace(0,1,len(depth)),depth)
                y=round(ly*(1-t)+ry*t-31+dip*fall)
                route.append((x,y))
            pen.line(route,fill=(13,20,35,223),width=1)
        # Small couplers on the cable and at the pole ends.
        for x,y in [(lx,ly),(rx,ry)]:
            pen.line((x-4,y-31,x+4,y-31),fill=(74,75,84,255),width=2)
    for side in (0,2):
        knots=[(a[side],a[side+1]-31) for a in CROSSINGS]
        knots=[(knots[0][0],-20),*knots,(knots[-1][0],HEIGHT+14)]
        for (ax,ay),(bx,by) in zip(knots,knots[1:]):
            pts=[]
            for y in range(ay,by+1):
                t=(y-ay)/(by-ay)
                x=round((1-t)*ax+t*bx+1.85*math.sin(math.pi*t))
                pts.append((x,y))
            pen.line(pts,fill=(24,30,45,173))
    return image


def lamp_bounce(background):
    # Broad sign spill and narrow broken reflections on the adjoining wet stone.
    rgb=np.asarray(background).astype(np.float32)
    yy,xx=np.indices((HEIGHT,WIDTH))
    rng=np.random.default_rng(103)
    wet=np.repeat(rng.uniform(.17,1,(HEIGHT,(WIDTH+2)//3)),3,axis=1)[:,:WIDTH]
    for obj,point,color in [(BATH,(68,38),(17,63,67)),
                            (THEATER,(32,49),(116,57,22)),
                            (WEST_SHOP,(32,43),(81,38,16)),
                            (EAST_SHOP,(31,44),(67,40,20)),
                            (EAST_TERRACE,(40,49),(64,38,15))]:
        x,y=obj.local(*point,0)
        broad=np.exp(-((xx-x)/21)**2-((yy-y)/15)**2)
        run=np.exp(-((xx-x-2*np.sin(yy*.35))/8)**2-((yy-y-12)/24)**2)
        rgb+=(broad*.5+run*wet*.71)[...,None]*color
    return Image.fromarray(rgb.clip(0,255).astype('uint8'))


def placement(sprite,x,y):
    return round(x)-sprite.pivot[0],round(y)-sprite.pivot[1]


def apply_light(image, light, xy, strength=1.):
    bbox=light.getbbox()
    if not bbox:return
    left,top,right,bottom=bbox
    left=max(left,-xy[0]);top=max(top,-xy[1])
    right=min(right,image.width-xy[0]);bottom=min(bottom,image.height-xy[1])
    if right<=left or bottom<=top:return
    area=(xy[0]+left,xy[1]+top,xy[0]+right,xy[1]+bottom)
    emission=light.crop((left,top,right,bottom))
    if strength!=1:emission=emission.point(lambda n:round(n*strength))
    image.paste(ImageChops.add(image.crop(area),emission),area[:2])


def shadow(image,sprite,xy):
    # Directly blend toward deep shadow without losing the underlying paver texture.
    image.paste((8,13,27),xy+(xy[0]+sprite.shadow.width,xy[1]+sprite.shadow.height),sprite.shadow)


def night_exposure(image):
    """Keep the unlit masonry cool while retaining detail in the colored lamps."""
    value=np.asarray(image,dtype=np.float32)
    luma=value @ np.array([.25,.60,.15],np.float32)
    lit=np.clip((luma-36)/135,0,1)[...,None]
    gain=np.array([.81,.85,.95])+lit*np.array([.24,.18,.06])
    return Image.fromarray(np.clip(value*gain,0,255).astype(np.uint8))


def facade_lights(objects, theater=THEATER, bath=BATH):
    heads=[site.local(9.5,3.5,18.5) for site in objects if site.kind=='lantern']
    lamps=[]
    def glow(site,point,radius,rgb,level):
        x,y=site.local(*point)
        lamps.append((x,y,radius,rgb,level))
    for x in (21,36,51):
        glow(theater,(x,47,16),17,(255,136,51),.36)
    glow(theater,(35,43,31),11,(255,153,60),.35)
    glow(bath,(36,42,23),13,(255,167,80),.40)
    glow(bath,(68,37,15),10,(48,190,174),.37)
    for x in (10,59):glow(bath,(x,40,10),10,(254,144,58),.31)
    for obj in objects:
        if obj.kind=='rowhouse':
            glow(obj,(39,49,18),13,(250,150,66),.34)
        if obj.kind=='vending':
            glow(obj,(5,8,16),7,(109,220,216),.31)
    return heads,lamps


def pixel_glints(theater=THEATER, size=SIZE):
    coords=[]
    for row,(extra,z) in enumerate([(2,13),(1,20)]):
        for i in range(6,66,4):
            t=(i-6)/59
            front=44+round(4*math.sin(math.pi*t)+1.5*math.sin(3*math.pi*t))
            x,y=theater.local(i+.5,front+extra+1,z+.5)
            if 0<=x<size[0] and 0<=y<size[1]:coords.append((x,y,i//4+row))
    return coords


class Avenue:
    def __init__(self):
        floor=lamp_bounce(ground())
        district=sites()
        landscaping=landscape_overlay(district,(0,0,*SIZE))
        draw_bays(landscaping,(0,0,*SIZE))
        floor.paste(landscaping,(0,0),landscaping)
        objects=sorted((site for site in district if -128<site.x<WIDTH+128 and -110<site.y<HEIGHT+130),
                       key=lambda site:site.y+site.front)
        layers=[(obj,obj.layers()) for obj in objects]
        for obj,art in layers:
            shadow(floor,art,placement(art,obj.x,obj.y))
        for obj,art in layers:
            apply_light(floor,art.light,placement(art,obj.x,obj.y),.76)
        self.base=floor.copy()
        for obj,art in layers:
            self.base.paste(art.body,placement(art,obj.x,obj.y),art.body)
        self.base=static_glow(night_exposure(self.base),*facade_lights(objects))
        self.wires=utility_wires()
        self.chimney=BATH.local(10,6,34)
        self.bulbs=[]
        for x,y,i in pixel_glints():
            r,g,b=self.base.getpixel((x,y))
            if r>145 and g>65 and r>b*1.4:self.bulbs.append((x,y,i))
        self.models={obj.kind for obj in objects}
        self.models.update(a[0] for obj in objects for a in obj.attachments)
        self.models.update(('wire','asphalt','sidewalk'))

    def frame(self,index):
        canvas=self.base.copy()
        roster=traffic(index)
        cars=[(kind,x,y,get_sprite(kind,angle,scale)) for kind,x,y,angle,scale in roster]
        for _,x,y,art in cars:
            xy=placement(art,x,y);shadow(canvas,art,xy);apply_light(canvas,art.light,xy,.96)
        vehicle_reflections(canvas,roster,index)
        for _,x,y,art in cars:
            canvas.paste(art.body,placement(art,x,y),art.body)
        pen=ImageDraw.Draw(canvas)
        for x,y,i in self.bulbs:
            phase=(i-index//5)%8
            if phase in (0,1):pen.point((x,y),fill=(255,222,155))
        vapor=steam(index)
        canvas.paste(vapor,(self.chimney[0]-ANCHOR[0],self.chimney[1]-ANCHOR[1]),vapor)
        canvas.paste(self.wires,(0,0),self.wires)
        return canvas


def write_scene(avenue, name, size, still_only=False, scale=SCALE):
    width,height=size
    filename=OUTPUT/f'{name}.png'
    filename.parent.mkdir(parents=True,exist_ok=True)
    avenue.frame(0).resize((width*scale,height*scale),Image.Resampling.NEAREST).save(filename)
    if still_only:return
    temporary=OUTPUT/f'{name}.tmp.mp4'
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
         '-s',f'{width}x{height}','-r',str(FPS),'-i','pipe:0','-vf',f'scale=iw*{scale}:ih*{scale}:flags=neighbor',
         '-an','-c:v','libx264','-preset','medium','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(temporary)]
    try:
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
            frames = avenue.frames() if hasattr(avenue,'frames') else (avenue.frame(i) for i in range(FRAME_COUNT))
            for frame in frames:
                encoder.stdin.write(frame.tobytes())
            encoder.stdin.close()
            if encoder.wait():raise RuntimeError('Could not encode Night Avenue')
        temporary.replace(OUTPUT/f'{name}.mp4')
    finally:
        temporary.unlink(missing_ok=True)


def render(still_only=False):
    from orbit_avenue import Orbit
    city=Orbit()
    class FixedView:
        def frame(self,index):
            return city.frame(index,yaw=0,size=SIZE)
    write_scene(FixedView(),'night-avenue',SIZE,still_only)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--still-only',action='store_true')
    render(parser.parse_args().still_only)

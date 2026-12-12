"""Light scattered by the night air and specular images on wet asphalt."""
import math
from functools import lru_cache

import numpy as np
from PIL import Image

from avenue_ground import ROAD_LEFT, ROAD_RIGHT
from avenue_sprites import load_stack
from studio import SQUASH
from vehicles import VEHICLE_EMITTERS


def _screen(surface, energy):
    """Retain the texture and highlight headroom of the underlying material."""
    surface += (255 - surface) * (1 - np.exp(-energy / 255))


def _halo(surface, x, y, radius, rgb, amount):
    h,w=surface.shape[:2]
    x0,x1=max(0,math.floor(x-2*radius)),min(w,math.ceil(x+2*radius)+1)
    y0,y1=max(0,math.floor(y-2*radius)),min(h,math.ceil(y+2*radius)+1)
    if x0>=x1 or y0>=y1:
        return
    yy,xx=np.ogrid[y0:y1,x0:x1]
    distance=((xx-x)**2+(yy-y)**2)/(radius*radius)
    # Dense light around the glass, plus softer scatter in the damp night air.
    falloff=.56*np.exp(-25*distance)+.4*np.exp(-3.8*distance)+.22*np.exp(-1.2*distance)
    _screen(surface[y0:y1,x0:x1],falloff[...,None]*np.asarray(rgb)*amount)


def static_glow(image, lantern_heads, facade_lights):
    """Illuminate the visible lamp heads and facade emitters in screen coordinates."""
    canvas=np.array(image,dtype=np.float32)
    for x,y,radius,color,strength in facade_lights:
        _halo(canvas,x,y,radius,color,strength)
    for x,y in lantern_heads:
        _halo(canvas,x,y,16,(255,165,61),.94)
        _halo(canvas,x,y,5,(255,218,126),.82)
    return Image.fromarray(canvas.round().clip(0,255).astype(np.uint8))


@lru_cache(maxsize=None)
def _fixture_offsets(kind,angle,scale):
    """Project the centers of the four approved lamp clusters onto the water."""
    v=load_stack(kind)
    h,d,w=v.shape[:3]
    rgb=v[...,:3]
    s=math.sin(math.radians(angle))
    c=math.cos(math.radians(angle))
    groups=(VEHICLE_EMITTERS[:3],VEHICLE_EMITTERS[3:6])
    fixtures=[]
    for group,palette in enumerate(groups):
        mask=np.zeros((h,d,w),bool)
        for color in palette:
            mask|=(rgb==color).all(3)
        zz,yy,xx=np.where(mask)
        for half in (xx < w/2,xx >= w/2):
            if not np.any(half):
                continue
            dx=xx[half].mean()+.5-w/2
            dy=yy[half].mean()+.5-d/2
            z=zz[half].mean()+.5
            sx=scale*(c*dx-s*dy)
            # A reflected light is first seen beneath its lamp at mirrored height.
            sy=scale*(SQUASH*(s*dx+c*dy)+.52*z)
            near=(c*dy)>0
            fixtures.append((sx,sy,bool(group),near))
    return tuple(fixtures)


@lru_cache(maxsize=2)
def _water(width,height):
    """World-fixed ripples keep the highlights tied to the road as headlamps move."""
    rng=np.random.default_rng(814)
    yy,xx=np.indices((height,width))
    long=rng.uniform(.06,1,(height,(width+3)//4)).repeat(4,axis=1)[:,:width]
    offset=np.floor(np.sin(yy[:,0]*.40)*2).astype(int)
    for row,n in enumerate(offset):
        long[row]=np.roll(long[row],n)
    breaks=np.sin(yy*.98+np.sin(xx*.12+yy*.084)*1.1)
    texture=(.16+.84*long)*np.where(breaks>.7,.44,1.)
    # Broad bands of drier paving interrupt both wheel tracks.
    dryness=.62+.38*(.5+.5*np.cos(yy*.034+xx*.041))**2
    shimmer=.65*np.sin(yy*.73+xx*.033)+.42*np.sin(yy*.22+xx*.14)
    return (texture*dryness).astype(np.float32),shimmer.astype(np.float32)


def vehicle_reflections(image,cars,frame):
    """Paint four reflected light clusters per vehicle in place, before its body."""
    # The source of time variation is the fixture position; a stationary puddle
    # keeps its ripples between frames and at the twelve-second wrap.
    w,h=image.size
    wet,ripple=_water(w,h)
    left,right=ROAD_LEFT,min(ROAD_RIGHT,w)
    if right<=left:
        return
    road=np.array(image.crop((left,0,right,h)),dtype=np.float32)
    for kind,x,y,angle,scale in cars:
        if y < -65 or y > h+40:
            continue
        for off_x,off_y,red,near in _fixture_offsets(kind,angle,scale):
            lx,ly=x+off_x,y+off_y
            length=scale*((30 if red else 37) if near else 11)
            x0,x1=max(left,math.floor(lx-9)),min(right,math.ceil(lx+10))
            y0,y1=max(0,math.floor(ly-4)),min(h,math.ceil(ly+length+1))
            if x0>=x1 or y0>=y1:
                continue
            yy,xx=np.ogrid[y0:y1,x0:x1]
            run=(yy-ly)/length
            positive=np.maximum(0,run)
            centered=xx-lx-ripple[y0:y1,x0:x1]*(.55+positive*1.25)
            fade=np.maximum(0,1-positive)**1.28*np.minimum(1,np.maximum(0,(yy-ly+4)/4))
            width=1.65+positive*2.65
            glint=np.exp(-(centered/width)**2)
            haze=.12*np.exp(-(centered/(width*1.8))**2)
            energy=fade*(glint*wet[y0:y1,x0:x1]+haze)*(1 if near else .32)
            pigment=(255,50,39) if red else (255,223,155)
            _screen(road[y0:y1,x0-left:x1-left],energy[...,None]*pigment*1.55)
    image.paste(Image.fromarray(road.round().clip(0,255).astype(np.uint8)),(left,0))

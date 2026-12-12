"""Render the 12-second turn around Night Avenue from its original voxel stacks.

Run python orbit_avenue.py from any directory with NumPy, Pillow, FFmpeg and a C++ compiler.
The avenue stays in world space. Only the orthographic camera and the traffic move.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from functools import lru_cache
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from assemble_avenue import BATH, CROSSINGS, OUTPUT, Site, THEATER, pixel_glints, sites, write_scene
from avenue_camera import Camera, EXTRA_LAMPS, floor, wires
from avenue_camera_traffic import car_volume, reflections, traffic, wheel_phase
from avenue_lighting import _halo
from avenue_landscape import landscape_overlay
from avenue_parking import draw_bays
from avenue_raycast import cast
from avenue_sprites import ARCHITECTURE, ASSETS, scene_model
from avenue_steam import ANCHOR, steam
from avenue_traffic import FRAME_COUNT
from studio import SQUASH
from vehicles import CARS
from grand_trucks import TRUCK_SIZES, truck_volume
from junction_signals import SIGNAL_SIZES, signal_head_points, signal_volume
from junction_traffic import signal_state

SIZE = (512, 544)
START_ANGLE = 30.0


def district():
    return sites()+[Site('lantern',x,y,0 if x<192 else 180,1.06) for x,y in EXTRA_LAMPS]


@lru_cache(maxsize=None)
def material_volume(kind, attachments, wheel):
    volume, lamps = scene_model(kind,attachments)
    if kind in CARS:
        volume = car_volume(kind,wheel)
    elif kind in TRUCK_SIZES:
        phases = wheel if isinstance(wheel,tuple) else (wheel,0)
        volume = truck_volume(kind,*phases)
    elif kind in SIGNAL_SIZES:
        volume = signal_volume(kind,wheel if isinstance(wheel,str) else 'red')
    # Put emission membership in the spare alpha values of the opaque volume.
    # The ray then returns the exact visible emitter, even through a canopy.
    tagged = volume.copy()
    colors = (tagged[...,0].astype('uint32')<<16) | (tagged[...,1].astype('uint32')<<8) | tagged[...,2]
    lookup = []
    for rgb in lamps:
        if isinstance(rgb,str):
            rgb = bytes.fromhex(rgb.lstrip('#'))
        lookup.append((int(rgb[0])<<16) | (int(rgb[1])<<8) | int(rgb[2]))
    tagged[...,3][np.isin(colors,lookup) & (tagged[...,3]>0)] = 254
    return tagged


# Sample one world-fixed shadow field at every yaw. Select the light vector in
# map space so building shadows never swivel with the camera.
SHADOW_EXTENT = (-423,-220,811,843)


def shadow_field(objects, extent=SHADOW_EXTENT):
    left,upper,right,lower = extent
    mask = Image.new('L',(right-left,lower-upper))
    pen = ImageDraw.Draw(mask)
    for obj in objects:
        w,d,h = ASSETS[obj.kind]['modelSizeXYZ']
        a = math.radians(obj.angle)
        c,s = math.cos(a),math.sin(a)
        def ground(x,y,drop):
            return (round(obj.x + obj.scale*(c*x-s*y-.32*drop))-left,
                    round(obj.y + SQUASH*obj.scale*(s*x+c*y+.38*drop))-upper)
        if obj.kind in ARCHITECTURE:
            # An offset footprint plus the connecting faces keep the long shadow
            # joined to the building's base on every street-facing side.
            outline = [(-.43*w,-.38*d),(.43*w,-.38*d),(.43*w,.38*d),(-.43*w,.38*d)]
            base = [ground(x,y,0) for x,y in outline]
            tip = [ground(x,y,.8*h) for x,y in outline]
            pen.polygon(tip,fill=103)
            for i in range(4):
                j = (i+1)%4
                pen.polygon([base[i],base[j],tip[j],tip[i]],fill=103)
            pen.polygon(base,fill=105)
        else:
            cx,cy=ground(0,0,h*.47)
            rx=max(2,w*obj.scale*.36)
            ry=max(1,d*obj.scale*.34*SQUASH)
            pen.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill=72)
    return np.asarray(mask.filter(ImageFilter.GaussianBlur(1)))


def shadowed_ground(cam, shadows, landscape):
    rgb = np.array(floor(cam))
    yy,xx = np.ogrid[:cam.height,:cam.width]
    x,y = cam.ground_point(xx,yy)
    left,upper,right,lower = SHADOW_EXTENT
    ix = np.clip(np.rint(x).astype(int)-left,0,right-left-1)
    iy = np.clip(np.rint(y).astype(int)-upper,0,lower-upper-1)
    plantings = landscape[iy,ix]
    alpha = plantings[...,3:4].astype(np.float32)/255
    rgb = rgb*(1-alpha)+plantings[...,:3]*alpha
    amount = shadows[iy,ix].astype(np.float32)[...,None]/255
    rgb = rgb*(1-amount) + (8,13,26)*amount
    return Image.fromarray(rgb.astype(np.uint8))


@dataclass
class Fragment:
    rgb: np.ndarray
    emission: np.ndarray
    z: np.ndarray
    xy: tuple


def project_object(kind, attachments, scale, heading, screen, phase=0):
    ox,oy=map(math.floor,screen)
    angle=heading%360
    volume=material_volume(kind,attachments,phase)
    raw,face,z,pivot=cast(volume,angle,scale=scale,offset=(screen[0]-ox,screen[1]-oy))
    occupied=raw[...,3]>0
    y,x=np.nonzero(occupied)
    if not y.size:
        return None
    top,bottom=y.min()-1,y.max()+2
    left,right=x.min()-1,x.max()+2
    box=np.s_[top:bottom,left:right]
    raw,face,z,occupied=raw[box],face[box],z[box],occupied[box]
    lit=raw[...,3]==254
    color=raw[...,:3]
    radians=math.radians(angle)
    xside=.88 if math.sin(radians)>0 else .95
    yside=.97 if math.cos(radians)>0 else .90
    ramps=np.array([[.66*xside,.75*xside,.90*xside],
                    [.70*yside,.76*yside,.88*yside],
                    [.78,.85,.99]],dtype=np.float32)
    rgb=(color*ramps[face]).astype('uint8')
    rgb[lit]=color[lit]
    emit=np.zeros_like(rgb)
    emit[lit]=color[lit]
    # A one-art-pixel outline around the completed solid. Elevation for the
    # outline comes from its closest contributing surface at the silhouette.
    padded=np.pad(z,1,constant_values=-1)
    adjacent=np.maximum.reduce((padded[:-2,1:-1],padded[2:,1:-1],
                                padded[1:-1,:-2],padded[1:-1,2:]))
    edge=(~occupied)&(adjacent>=0)
    z=z.copy()
    z[edge]=adjacent[edge]-.04
    rgb[edge]=(24,25,43)
    return Fragment(rgb,emit,z,(ox-pivot[0]+left,oy-pivot[1]+top))


class Canvas:
    def __init__(self,ground):
        self.rgb=np.array(ground)
        self.emission=np.zeros_like(self.rgb)
        self.z=np.full(self.rgb.shape[:2],-1,dtype=np.float32)

    def put(self,part):
        if part is None:return
        x,y=part.xy
        h,w=part.z.shape
        sh,sw=self.z.shape
        lx,ly=max(0,x),max(0,y)
        rx,ry=min(x+w,sw),min(y+h,sh)
        if rx<=lx or ry<=ly:return
        screen=np.s_[ly:ry,lx:rx]
        local=np.s_[ly-y:ry-y,lx-x:rx-x]
        z=part.z[local]
        closer=(z>=0)&(z>=self.z[screen])
        np.copyto(self.z[screen],z,where=closer)
        np.copyto(self.rgb[screen],part.rgb[local],where=closer[...,None])
        np.copyto(self.emission[screen],part.emission[local],where=closer[...,None])

    def finish(self,fixtures):
        # Only visible luminous surfaces bloom. This prevents a window on the
        # far wall of a house from glowing through its roof halfway around the turn.
        light=Image.fromarray(self.emission)
        halo=np.asarray(light.filter(ImageFilter.GaussianBlur(4.8)),dtype=np.float32)
        core=np.asarray(light.filter(ImageFilter.GaussianBlur(1.5)),dtype=np.float32)
        lit=self.rgb+(255-self.rgb.astype(np.float32))*(halo*.71+core*.25)/255
        for x,y,z,radius,color,strength in fixtures:
            left,right=max(x-2,0),min(x+3,lit.shape[1])
            top,bottom=max(y-2,0),min(y+3,lit.shape[0])
            if right<=left or bottom<=top:continue
            light_patch=self.emission[top:bottom,left:right].max(axis=2)
            nearby=np.abs(self.z[top:bottom,left:right]-z)<4
            power=np.sum(light_patch*nearby)/(255*8)
            if power>0:
                _halo(lit,x,y,radius,color,min(power,1)*strength)
        return Image.fromarray(np.rint(lit).clip(0,255).astype('uint8'))


class Orbit:
    period=FRAME_COUNT
    bath=BATH
    theater=THEATER
    crossings=CROSSINGS

    def __init__(self):
        self.lots=district()
        self.shadow=shadow_field(self.lots)
        self.landscape=np.asarray(draw_bays(landscape_overlay(self.lots,SHADOW_EXTENT),SHADOW_EXTENT))

    def ground(self,cam):
        return shadowed_ground(cam,self.shadow,self.landscape)

    def vehicles(self,cam,tick):
        return traffic(cam,tick)

    def wheel_pose(self,cam,tick,angle,sx,sy):
        return wheel_phase(tick,round((angle-cam.yaw)%360))

    def vehicle_poses(self,cam,tick):
        return [(car,self.wheel_pose(cam,tick,car[3],car[1],car[2]))
                for car in self.vehicles(cam,tick)]

    def signal_color(self,obj,tick):
        return signal_state(tick,'main' if obj.kind=='main-signal' else 'cross')

    def frame(self,index,yaw=None,size=SIZE):
        tick=index%self.period
        cam=Camera(START_ANGLE+360*tick/self.period if yaw is None else yaw,*size)
        ground=self.ground(cam)
        poses=self.vehicle_poses(cam,tick)
        cars=[car for car,_ in poses]
        # Soft contact beneath the tires and independent moving highlights.
        pen=ImageDraw.Draw(ground,'RGBA')
        for kind,x,y,a,scale in cars:
            pts=[]
            rx,ry=8.8,18.8
            if kind in TRUCK_SIZES:
                width,depth,_=TRUCK_SIZES[kind]
                rx,ry=.47*width,.46*depth
            angle=math.radians(a)
            for t in np.linspace(0,2*math.pi,27):
                xx,yy=rx*scale*math.cos(t),ry*scale*math.sin(t)
                pts.append((x+math.cos(angle)*xx-math.sin(angle)*yy-2,
                            y+SQUASH*(math.sin(angle)*xx+math.cos(angle)*yy)+1))
            pen.polygon(pts,fill=(3,7,16,135))
        reflections(ground,cars,tick,cam)
        scene=Canvas(ground)
        fixtures=[]
        for obj in self.lots:
            sx,sy=cam.float_point(obj.x,obj.y)
            w,d,h=ASSETS[obj.kind]['modelSizeXYZ']
            radius=math.hypot(w,d)*obj.scale/2+5
            if sx+radius<0 or sx-radius>=cam.width or sy+radius*SQUASH<0 or sy-radius*SQUASH-(h+14)*obj.scale>=cam.height:
                continue
            signal=obj.kind in SIGNAL_SIZES
            state=self.signal_color(obj,tick) if signal else 0
            scene.put(project_object(obj.kind,obj.attachments,obj.scale,obj.angle+cam.yaw,(sx,sy),state))
            if signal or obj.kind in ('lantern','theater','bathhouse'):
                facing=replace(obj,x=sx,y=sy,angle=obj.angle+cam.yaw)
                if signal:
                    tint={'red':(255,66,48),'green':(57,233,151),'amber':(255,168,55)}[state]
                    points=[(p,9,tint,1.0) for p in signal_head_points(obj.kind,state)]
                elif obj.kind=='lantern':
                    points=[((9.5,3.5,18.5),16,(255,166,69),.95)]
                elif obj.kind=='theater':
                    points=[((x,47,15),14,(255,150,68),.38) for x in (20,37,50)]
                else:
                    points=[((36,42,23),11,(250,167,84),.32),((68,37,15),10,(81,207,198),.31)]
                for local,spread,tint,power in points:
                    hx,hy=facing.local(*local)
                    fixtures.append((hx,hy,local[2]*obj.scale,spread,tint,power))
        for (kind,sx,sy,angle,scale),phase in poses:
            scene.put(project_object(kind,(),scale,angle,(sx,sy),phase))

        # The line and the opacity share the same depth at every sagging wire pixel.
        if self.crossings:
            cable,altitude=wires(cam,self.crossings,with_elevation=True)
            overlay=np.array(cable)
            visible=(overlay[...,3]>0)&(np.asarray(altitude)>=scene.z)
            amount=overlay[...,3][visible,None]/255
            scene.rgb[visible]=(1-amount)*scene.rgb[visible]+amount*overlay[...,:3][visible]
            scene.emission[visible]=(1-amount)*scene.emission[visible]
        tx,ty=cam.point(self.theater.x,self.theater.y)
        projected_theater=replace(self.theater,x=tx,y=ty,angle=self.theater.angle+cam.yaw)
        for x,y,n in pixel_glints(projected_theater,size):
            if (n-tick//5)%8<2 and scene.emission[y,x,0]>190:
                scene.rgb[y,x]=(255,229,168)
        image=scene.finish(fixtures)
        bx,by=cam.point(self.bath.x,self.bath.y)
        bath=replace(self.bath,x=bx,y=by,angle=self.bath.angle+cam.yaw)
        cx,cy=bath.local(10,6,34)
        cloud=steam(tick)
        x0,y0=cx-ANCHOR[0],cy-ANCHOR[1]
        if 0<=x0 and x0+cloud.width<=cam.width and 0<=y0 and y0+cloud.height<=cam.height:
            sky=np.arange(cloud.height)[:,None]
            vapor=np.array(cloud)
            vapor[...,3][34*bath.scale+ANCHOR[1]-sky < scene.z[y0:y0+cloud.height,x0:x0+cloud.width]]=0
            cloud=Image.fromarray(vapor)
        image.paste(cloud,(x0,y0),cloud)
        return image


@lru_cache(maxsize=1)
def scene():
    return Orbit()


def frame_bytes(index):
    return scene().frame(index).tobytes()


class Export:
    def __init__(self,workers):
        self.workers=workers

    def frame(self,index):
        return scene().frame(index)

    def frames(self):
        with ProcessPoolExecutor(max_workers=self.workers) as queue:
            for frame in queue.map(frame_bytes,range(FRAME_COUNT),chunksize=2):
                yield Image.frombytes('RGB',SIZE,frame)


def animated_preview():
    """A compact, endlessly repeating preview for inline playback."""
    basename=OUTPUT/'night-avenue-orbit'
    filters=('fps=15,scale=384:408:flags=area,split[a][b];'
             '[a]palettegen=max_colors=144[p];[b][p]paletteuse=dither=none')
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(basename.with_suffix('.mp4')),
                    '-filter_complex',filters,'-loop','0',str(basename.with_suffix('.gif'))],check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--still-only',action='store_true')
    parser.add_argument('--workers',type=int,default=min(os.cpu_count() or 1,5))
    args=parser.parse_args()
    write_scene(Export(args.workers),'night-avenue-orbit',SIZE,args.still_only)
    if not args.still_only:
        animated_preview()

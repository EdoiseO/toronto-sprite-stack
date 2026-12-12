"""Render the alternate four-lane junction, its spinning loop and its shareable cut."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import math
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image

from assemble_avenue import OUTPUT, write_scene
from junction_ground import EXTENT, ground_atlas
from junction_lots import district, BATH, THEATER
from junction_signals import SIGNAL_SIZES
from junction_traffic import FRAME_COUNT, world_traffic
from orbit_avenue import Orbit, SHADOW_EXTENT, shadow_field
from studio import SQUASH


SIZE=(640,560)
NAME='four-lane/night-avenue-crossroads'
ART=OUTPUT/'four-lane'


class Crossroads(Orbit):
    period=FRAME_COUNT
    bath=BATH
    theater=THEATER
    crossings=()

    def __init__(self):
        self.lots=district()
        art=np.array(ground_atlas(self.lots).convert('RGB'))
        # The fixed ground field receives the buildings' shadows before any yaw
        # is sampled. Traffic signals use narrow pole footings and high mast arms.
        shade=shadow_field([obj for obj in self.lots if obj.kind not in SIGNAL_SIZES])
        left,top,right,bottom=SHADOW_EXTENT
        x0,y0=left-EXTENT[0],top-EXTENT[1]
        region=art[y0:y0+bottom-top,x0:x0+right-left]
        amount=shade.astype(np.float32)[...,None]/255
        region[:]=(region*(1-amount)+np.array((8,13,26))*amount).astype('uint8')
        self.atlas=art

    def ground(self,cam):
        yy,xx=np.ogrid[:cam.height,:cam.width]
        gx,gy=cam.ground_point(xx,yy)
        ix=np.clip(np.rint(gx).astype(int)-EXTENT[0],0,self.atlas.shape[1]-1)
        iy=np.clip(np.rint(gy).astype(int)-EXTENT[1],0,self.atlas.shape[0]-1)
        return Image.fromarray(self.atlas[iy,ix])

    def vehicles(self,cam,tick):
        cars=[]
        for kind,x,y,heading,scale in world_traffic(tick):
            sx,sy=cam.float_point(x,y)
            if -90<=sx<cam.width+90 and -90<=sy<cam.height+90:
                cars.append((kind,sx,sy,(heading+cam.yaw)%360,scale))
        return sorted(cars,key=lambda car:car[2])

    def wheel_pose(self,cam,tick,angle,sx,sy):
        heading=math.radians(angle-cam.yaw)
        x,y=cam.ground_point(sx,sy)
        travel=-math.sin(heading)*x+math.cos(heading)*y/SQUASH
        # Phase is tied to road distance. A stopped wheel stays still while
        # the camera orbits, even during the all-red clearance.
        return math.floor(round(travel,5)*4/(math.tau*3.6))%4


@lru_cache(maxsize=1)
def scene():
    return Crossroads()


def frame_bytes(index):
    return scene().frame(index,size=SIZE).tobytes()


class Export:
    def __init__(self,workers):
        self.workers=workers

    def frame(self,index):
        return scene().frame(index,size=SIZE)

    def frames(self):
        with ProcessPoolExecutor(max_workers=self.workers) as queue:
            for data in queue.map(frame_bytes,range(FRAME_COUNT),chunksize=2):
                yield Image.frombytes('RGB',SIZE,data)


def share_copies():
    source=ART/'night-avenue-crossroads.mp4'
    with tempfile.TemporaryDirectory(dir=ART) as temp:
        base=Path(temp)
        encoder=['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(source),'-map','0:v:0',
                 '-vf','scale=640:560:flags=area,setsar=1','-an','-c:v','libx264','-preset','slow',
                 '-pix_fmt','yuv420p','-profile:v','high','-level','3.1','-b:v','2750k',
                 '-passlogfile',str(base/'junction')]
        subprocess.run(encoder+['-pass','1','-f','null',os.devnull],check=True)
        mp4=base/'share.mp4'
        subprocess.run(encoder+['-pass','2','-movflags','+faststart',str(mp4)],check=True)
        if mp4.stat().st_size>10_000_000:
            raise ValueError('Unexpected Discord export size')
        mp4.replace(ART/'Four-lane crossing - Discord.mp4')
        gif=base/'preview.gif'
        filters=('fps=10,scale=352:308:flags=area,split[a][b];'
                 '[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=none')
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(source),
                        '-filter_complex',filters,'-loop','0',str(gif)],check=True)
        gif.replace(ART/'night-avenue-crossroads.gif')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=min(5,os.cpu_count() or 1))
    parser.add_argument('--still-only',action='store_true')
    args=parser.parse_args()
    write_scene(Export(args.workers),NAME,SIZE,args.still_only,scale=2)
    if not args.still_only:
        share_copies()

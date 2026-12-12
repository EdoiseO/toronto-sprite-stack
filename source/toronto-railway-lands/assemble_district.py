"""Export the continuous 60-second Toronto Railway Lands orbit and share copy."""
import argparse
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import os
from pathlib import Path
import subprocess
import tempfile

from PIL import Image
from district_scene import Camera, FPS, OUTPUT, SECONDS, SIZE, Scene, bake

TITLE='Toronto Railway Lands'
NIGHT_OUTPUT=OUTPUT.parent/'night-waterfront'
NIGHT_TITLE='Toronto after dark'

@lru_cache(maxsize=1)
def load(path): return Scene(path)

def master_frame(scene, seconds):
    camera = scene.camera(seconds)
    factor = 1.5
    sample = Camera(tuple(round(v * factor) for v in SIZE), camera.yaw,
                    camera.zoom * factor, camera.squash,
                    camera.offx * factor, camera.offy * factor)
    return scene.frame(seconds, sample).resize(SIZE, Image.Resampling.LANCZOS)

def render(index,baked): return master_frame(load(baked),index/FPS).tobytes()

def film(baked,workers,destination):
    w,h=SIZE
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        movie=Path(tmp)/'orbit.mp4'
        args=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
              '-s',f'{w}x{h}','-framerate',str(FPS),'-i','pipe:0','-vf',
              'scale=iw*2:ih*2:flags=neighbor:out_color_matrix=bt709,setsar=1','-an','-c:v','libx264','-preset','veryfast',
              '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
              '-crf','16','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)]
        with ProcessPoolExecutor(max_workers=workers) as pool, subprocess.Popen(args,stdin=subprocess.PIPE) as ff:
            pending=deque()
            for i in range(FPS*SECONDS):
                pending.append(pool.submit(render,i,str(baked)))
                if len(pending)>=workers*2: ff.stdin.write(pending.popleft().result())
                if i and i%180==0: print(f'{i/FPS:.0f} of {SECONDS} seconds rendered',flush=True)
            while pending: ff.stdin.write(pending.popleft().result())
            ff.stdin.close()
            if ff.wait(): raise RuntimeError('The district video encoder failed')
        movie.replace(destination)

def share(master, destination, *, keyframe_interval=None):
    with tempfile.TemporaryDirectory(dir=destination.parent) as t:
        tmp=Path(t); out=tmp/'share.mp4'
        args=['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(master),'-map','0:v:0',
              '-an','-vf','scale=640:640:flags=area,setsar=1','-c:v','libx264','-preset','slow',
              '-profile:v','high','-pix_fmt','yuv420p','-b:v','1240k','-passlogfile',str(tmp/'share')]
        if keyframe_interval is not None:
            if not isinstance(keyframe_interval, int) or keyframe_interval < 1:
                raise ValueError('The keyframe interval must be a positive frame count')
            args.extend(['-x264-params', f'keyint={keyframe_interval}:min-keyint={keyframe_interval}:scenecut=0'])
        subprocess.run(args+['-pass','1','-f','null',os.devnull],check=True)
        subprocess.run(args+['-pass','2','-movflags','+faststart',str(out)],check=True)
        if out.stat().st_size>=10_000_000: raise RuntimeError('Share video exceeds the 10 MB budget')
        out.replace(destination)

def export(path,workers,output,title,poster_time):
    master=output/(title+'.mp4')
    view=master_frame(load(path),poster_time)
    view.resize((SIZE[0]*2,SIZE[1]*2),Image.Resampling.NEAREST).save(output/(title+'.png'),optimize=True)
    film(path,workers,master)
    share(master,output/(title+' - Discord.mp4'))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baked',type=Path,help='Reuse a district bake for multiple cameras')
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--night',action='store_true',help='Render the full-frame waterfront edition')
    p.add_argument('--poster-time',type=float,help='Orbit time for the high-resolution PNG')
    p.add_argument('--share-only',action='store_true'); a=p.parse_args()
    output,title=(NIGHT_OUTPUT,NIGHT_TITLE) if a.night else (OUTPUT,TITLE)
    poster=a.poster_time if a.poster_time is not None else (47. if a.night else 17.)
    output.mkdir(exist_ok=True)
    if a.share_only: share(output/(title+'.mp4'),output/(title+' - Discord.mp4'))
    elif a.baked:
        if load(a.baked).night!=a.night: p.error('The bake and requested edition must match')
        export(a.baked,a.workers,output,title,poster)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            bake(tmp,night=a.night);export(tmp,a.workers,output,title,poster)

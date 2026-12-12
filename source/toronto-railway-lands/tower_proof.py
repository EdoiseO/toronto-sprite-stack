"""Matched midnight comparisons for the observation deck and elevator bays."""
import argparse
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

from assemble_district import master_frame
from district_scene import Scene, Camera, bake
from graphics import DARK, font
from round4_release import prepare_bake

# Dimensions, elevation at screen centre, yaw, zoom, projection, title height.
DECK = (640, 532, 341, 100, 6.7, .52, 52)
LIFTS = (400, 760, 195, 114, 1.9, .52, 40)
START, DURATION, FPS = 9.5, 20, 24
GAP = 8


@lru_cache(maxsize=1)
def load(folder):
    return Scene(folder)


def pair(folder, shot, t):
    """Render both models from exactly the same angle and scene clock."""
    w,h,centre,yaw,zoom,squash,bar = shot
    scene = load(folder)
    camera = Camera((w*3//2,h*3//2),yaw,zoom*1.5,squash,w*.75,(h/2+centre*zoom)*1.5)
    proof = Image.new('RGB',(w*2+GAP,h+bar),DARK)
    pen = ImageDraw.Draw(proof)
    detail = scene.tower_detail
    try:
        for x,label,model in [(0,'Before',None),(w+GAP,'After',detail)]:
            scene.tower_detail = model
            panel = scene.frame(t,camera).resize((w,h),Image.Resampling.LANCZOS)
            proof.paste(panel,(x,bar))
            pen.text((x+bar//3,bar//2),label,fill='#f6efdf',
                     font=font(round(bar*.58),'title'),anchor='lm')
    finally:
        scene.tower_detail = detail
    return proof


def frame(folder,number):
    return pair(folder,LIFTS,START+number/FPS).tobytes()


def export(folder,output,workers,stills_only):
    output.mkdir(exist_ok=True,parents=True)
    pair(folder,DECK,47.).save(output/'CN-Tower-deck.png')
    master_frame(load(folder),47.).save(output/'CN-Tower-midnight.png')
    if stills_only:
        return
    w,h = LIFTS[:2]
    with TemporaryDirectory(dir=output) as tmp:
        movie = Path(tmp)/'comparison.mp4'
        command = [
            'ffmpeg','-nostdin','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
            '-s',f'{2*w+GAP}x{h+LIFTS[-1]}','-r',str(FPS),'-i','pipe:0','-an',
            '-vf','scale=iw*2:ih*2:flags=neighbor:out_color_matrix=bt709,setsar=1',
            '-vcodec','libx264','-pix_fmt','yuv420p','-crf','14','-preset','fast',
            '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
            '-threads','2','-movflags','+faststart',str(movie)]
        with ProcessPoolExecutor(max_workers=workers) as pool, subprocess.Popen(
                command,stdin=subprocess.PIPE) as encoder:
            pending = deque()
            for n in range(DURATION*FPS):
                pending.append(pool.submit(frame,folder,n))
                if len(pending)>=2*workers:
                    encoder.stdin.write(pending.popleft().result())
                if n%FPS==0:
                    print(f'Rendering second {n//FPS+1} of {DURATION}',flush=True)
            while pending:
                encoder.stdin.write(pending.popleft().result())
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError('FFmpeg could not finish the proof.')
        movie.replace(output/'CN-Tower-elevators.mp4')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path(__file__).resolve().parent/'tower-proof')
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--ready',type=Path,help='Reuse an existing fourth-night bake')
    parser.add_argument('--stills-only',action='store_true')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='tower-') as tmp:
        folder = args.ready
        if folder is None:
            base = Path(tmp)/'base'
            bake(base,night=True,reviewed=True,legacy_street_pools=False)
            folder = prepare_bake(base,Path(tmp)/'night')
        export(folder,args.output,args.workers,args.stills_only)

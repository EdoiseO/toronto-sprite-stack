"""Render the midnight district, crossing trains and the Gardiner queue."""
import argparse
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image

from assemble_district import master_frame
from district_scene import Scene, bake, tracking_camera
from rail_cut import TrackScene
from round4_release import prepare_bake

FPS = 30
SIZE = (896,504)
# Seconds in the edit, scene clock, centre east and south, yaw, zoom,
# vertical ground scale, position of centre, detailed track bed.
SHOTS = (
    (5, 46.75, -40, 124, 83, .75, .755, .91, False),
    (7, 2.75, 137, -95, -2, 4.12, 1.14, .52, True),
    (6, 44, -134, 371, 40, 7.9, .98, .59, False),
)


@lru_cache(maxsize=2)
def load(folder, rails):
    return (TrackScene if rails else Scene)(folder)


def view(folder, shot, frame):
    _, start, x, y, yaw, zoom, squash, vertical, rails = SHOTS[shot]
    scene = load(folder, rails)
    # Match the 1.5x sampling used for the full orbit. Locked cameras make
    # the traffic and changing tower lights easy to follow at pixel scale.
    size = tuple(n*3//2 for n in SIZE)
    cam = tracking_camera(x, y, yaw, zoom*1.5, squash, size, vertical)
    return scene.frame(start+frame/FPS, cam).resize(SIZE, Image.Resampling.LANCZOS)


def frame_bytes(folder, shot, frame):
    return view(folder, shot, frame).tobytes()


def export(folder, output, workers):
    output.mkdir(exist_ok=True, parents=True)
    poster = master_frame(Scene(folder),47)
    poster.save(output/'Toronto-midnight.png')
    w,h = SIZE
    with TemporaryDirectory(dir=output) as tmp:
        movie = Path(tmp)/'motion.mp4'
        command = [
            'ffmpeg','-nostdin','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
            '-s',f'{w}x{h}','-r',str(FPS),'-i','pipe:0','-an',
            '-vf','scale=iw*2:ih*2:flags=neighbor:out_color_matrix=bt709,setsar=1',
            '-vcodec','libx264','-pix_fmt','yuv420p','-crf','15','-preset','fast',
            '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
            '-threads','2','-movflags','+faststart',str(movie)]
        with ProcessPoolExecutor(max_workers=workers) as pool, subprocess.Popen(
                command,stdin=subprocess.PIPE) as encoder:
            pending = deque()
            for shot, (duration,*_) in enumerate(SHOTS):
                for position in range(duration*FPS):
                    pending.append(pool.submit(frame_bytes,folder,shot,position))
                    if len(pending) >= workers*2:
                        encoder.stdin.write(pending.popleft().result())
                    if position%FPS == 0:
                        print(f'Shot {shot+1} of {len(SHOTS)}, second {position//FPS+1} of {duration}', flush=True)
            while pending:
                encoder.stdin.write(pending.popleft().result())
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("FFmpeg could not finish the proof.")
        movie.replace(output/'Toronto-in-motion.mp4')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path(__file__).resolve().parent/'motion-proof')
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--ready',type=Path,help='Reuse a midnight bake made with this lighting pass')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='railway-lands-') as tmp:
        folder = args.ready
        if folder is None:
            base = Path(tmp)/'base'
            bake(base,night=True,reviewed=True,legacy_street_pools=False)
            folder = prepare_bake(base,Path(tmp)/'night')
        export(folder,args.output,args.workers)

"""Render the one-minute Night Avenue orbit from the approved voxel models."""
import argparse
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from math import floor, tau
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image

from assemble_avenue import OUTPUT
from grand_ground import EXTENT, ground_atlas
from grand_lots import BATH, THEATER, district
from grand_traffic import FPS, FRAME_COUNT, render_traffic, signal_state
from grand_trucks import TRUCK_SIZES
from junction_signals import SIGNAL_SIZES
from orbit_avenue import Orbit, shadow_field


SIZE = (880, 672)
OUTPUT_DIR = OUTPUT / 'grand-crossing'
MASTER = OUTPUT_DIR / 'Grand Crossing.mp4'
DISCORD = OUTPUT_DIR / 'Grand Crossing - Discord.mp4'


def bake_ground(objects):
    pixels = np.array(ground_atlas(objects).convert('RGB'))
    fixed = [obj for obj in objects if obj.kind not in SIGNAL_SIZES]
    shadows = shadow_field(fixed, EXTENT)
    # Composite in strips to keep peak memory small during a full district bake.
    for top in range(0, len(pixels), 128):
        band = pixels[top:top + 128]
        amount = shadows[top:top + 128, :, None].astype(np.float32) / 255
        band[:] = band * (1 - amount) + np.array([8,13,26], np.float32) * amount
    return pixels


class GrandCrossing(Orbit):
    period = FRAME_COUNT
    bath = BATH
    theater = THEATER
    crossings = ()

    def __init__(self, baked=None):
        self.lots = district()
        self.atlas = np.load(baked, mmap_mode='r') if baked else bake_ground(self.lots)

    def ground(self, cam):
        yy, xx = np.ogrid[:cam.height, :cam.width]
        gx, gy = cam.ground_point(xx, yy)
        ix = np.rint(gx).astype(np.int32) - EXTENT[0]
        iy = np.rint(gy).astype(np.int32) - EXTENT[1]
        return Image.fromarray(self.atlas[iy, ix])

    def signal_color(self, obj, tick):
        # The lens faces the arriving driver, opposite their travel direction.
        direction = {0:'N', 90:'E', 180:'S', 270:'W'}[obj.angle % 360]
        return signal_state(tick, direction)

    def vehicle_poses(self, cam, tick):
        poses = []
        for kind, x, y, heading, scale, travel in render_traffic(tick):
            sx, sy = cam.float_point(x, y)
            if -90 <= sx < cam.width + 90 and -90 <= sy < cam.height + 90:
                radius = 4.75 if kind in TRUCK_SIZES else 3.6
                phase = floor(travel * 4 / (tau * radius * scale)) % 4
                if kind == 'mixer':
                    phase = (phase, (tick // 9) % 8)
                car = (kind, sx, sy, (heading + cam.yaw) % 360, scale)
                poses.append((car, phase))
        return poses


@lru_cache(maxsize=1)
def scene(baked):
    return GrandCrossing(baked)


def pixels(frame, baked):
    return scene(baked).frame(frame, size=SIZE).tobytes()


def render_movie(workers):
    with tempfile.TemporaryDirectory(dir=OUTPUT_DIR) as tmp:
        path = Path(tmp)
        atlas = path / 'ground.npy'
        np.save(atlas, bake_ground(district()))
        movie = path / 'master.mp4'
        width, height = SIZE
        args = ['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo',
                '-pixel_format','rgb24','-video_size',f'{width}x{height}',
                '-framerate',str(FPS),'-i','pipe:0','-vf','scale=iw*2:ih*2:flags=neighbor,setsar=1',
                '-an','-c:v','libx264','-preset','veryfast','-crf','16','-threads','2',
                '-pix_fmt','yuv420p','-movflags','+faststart',str(movie)]
        with ProcessPoolExecutor(max_workers=workers) as pool, subprocess.Popen(args, stdin=subprocess.PIPE) as ff:
            # Keep the render distributed but only buffer two frames per worker.
            pending = deque()
            for i in range(FRAME_COUNT):
                pending.append(pool.submit(pixels, i, str(atlas)))
                if len(pending) >= 2 * workers:
                    ff.stdin.write(pending.popleft().result())
                if i and i % 150 == 0:
                    print(f'{i}/{FRAME_COUNT} frames', flush=True)
            while pending:
                ff.stdin.write(pending.popleft().result())
            ff.stdin.close()
            if ff.wait():
                raise RuntimeError('The master video encoder failed')
        movie.replace(MASTER)


def render_share():
    with tempfile.TemporaryDirectory(dir=OUTPUT_DIR) as tmp:
        path = Path(tmp)
        args = ['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(MASTER),
                '-map','0:v:0','-vf','scale=660:504:flags=area,setsar=1','-an','-c:v','libx264',
                '-preset','slow','-pix_fmt','yuv420p','-profile:v','high','-level','3.1',
                '-b:v','1230k','-passlogfile',str(path/'share')]
        subprocess.run(args + ['-pass','1','-f','null',os.devnull], check=True)
        video = path / 'share.mp4'
        subprocess.run(args + ['-pass','2','-movflags','+faststart',str(video)], check=True)
        if video.stat().st_size >= 10_000_000:
            raise ValueError('The share copy exceeds the 10 MB target')
        video.replace(DISCORD)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=5)
    parser.add_argument('--share-only', action='store_true')
    args = parser.parse_args()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if not args.share_only:
        render_movie(args.workers)
    render_share()

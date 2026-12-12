"""Show the end of the orbit and its true return to frame zero around the CN Tower."""
import argparse
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw

from district_scene import Camera, FPS, Scene


# Kept in original art pixels across the whole clip. All six snapshots and
# both sides of the loop show the exact scale, camera drift and viewing angle
# seen in the full square orbit.
LEFT, TOP, WIDTH, HEIGHT = 464, 108, 320, 560
START_FRAME = 1395  # 46.5 seconds
END_FRAME = 75      # 2.5 seconds into the following orbit
FRAME_IDS = (*range(START_FRAME, 60*FPS), *range(END_FRAME))
SNAPSHOTS = (47., 50., 52., 53.5, 55.5, .5)
CLIP_NAME = 'CN Tower colour sequence.mp4'


def art_frame(scene, seconds):
    cam = scene.camera(seconds)
    factor = 1.5
    sample = Camera((round(WIDTH*factor), round(HEIGHT*factor)), cam.yaw, cam.zoom*factor,
                    cam.squash, (cam.offx-LEFT)*factor, (cam.offy-TOP)*factor)
    return scene.frame(seconds, sample).resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)


def palette_strip(scene, destination):
    w, h = 160, 280
    image = Image.new('RGB', (w*len(SNAPSHOTS), h+25), '#101520')
    draw = ImageDraw.Draw(image)
    for index, seconds in enumerate(SNAPSHOTS):
        frame = art_frame(scene, seconds)
        image.paste(frame.resize((w, h), Image.Resampling.BOX), (index*w, 0))
        label = f'{seconds:g} s' if seconds > 1 else '0.5 s · next orbit'
        draw.text((index*w+8, h+5), label, fill='#d5d9df')
    image.save(destination)


def render_clip(scene, destination):
    # A proof can be reviewed while the full minute is rendering. The master
    # option below replaces the proof with a crop of the encoded movie.
    with tempfile.TemporaryDirectory(dir=destination.parent) as t:
        output = Path(t)/'proof.mp4'
        command = ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo',
                   '-pixel_format', 'rgb24', '-video_size', f'{WIDTH}x{HEIGHT}',
                   '-framerate', str(FPS), '-i', 'pipe:0', '-vf',
                   'scale=iw*2:ih*2:flags=neighbor:out_color_matrix=bt709,setsar=1',
                   '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                   '-c:v', 'libx264', '-crf', '18', '-maxrate', '4300k', '-bufsize', '4300k',
                   '-threads', '2', '-pix_fmt', 'yuv420p',
                   '-movflags', '+faststart', str(output)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as ff:
            for frame_id in FRAME_IDS:
                ff.stdin.write(art_frame(scene, frame_id/FPS).tobytes())
            ff.stdin.close()
            if ff.wait():
                raise RuntimeError('Tower proof encoding failed')
        output.replace(destination)


def extract_clip(master, destination):
    # Trim by exact input frame count on either side of the release's true
    # loop. Each offset and size is already even in the H.264 4:2:0 grid.
    rect = f'crop={WIDTH*2}:{HEIGHT*2}:{LEFT*2}:{TOP*2}'
    filters = (f'[0:v]{rect},trim=end_frame={60*FPS-START_FRAME},setpts=PTS-STARTPTS[a];'
               f'[1:v]{rect},trim=end_frame={END_FRAME},setpts=PTS-STARTPTS[b];'
               '[a][b]concat=n=2:v=1:a=0[v]')
    with tempfile.TemporaryDirectory(dir=destination.parent) as t:
        output = Path(t)/'proof.mp4'
        subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-threads', '2',
                        '-ss', str(START_FRAME/FPS), '-i', str(master), '-threads', '2',
                        '-t', str(END_FRAME/FPS), '-i', str(master), '-filter_complex',
                        filters, '-map','[v]', '-frames:v', str(len(FRAME_IDS)), '-an', '-c:v',
                        'libx264', '-preset', 'fast', '-crf', '18', '-maxrate', '4300k',
                        '-bufsize', '4300k', '-threads','2','-pix_fmt',
                        'yuv420p', '-movflags', '+faststart', str(output)], check=True)
        output.replace(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--bake', type=Path)
    source.add_argument('--master', type=Path)
    parser.add_argument('--output', type=Path, default=Path(__file__).parent/'review'/'round4')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    clip = args.output/CLIP_NAME
    if args.bake:
        scene = Scene(args.bake)
        if scene.tower_lights is None:
            parser.error('This proof requires a round-four night bake')
        palette_strip(scene, args.output/'CN Tower sequence frames.png')
        render_clip(scene, clip)
    else:
        extract_clip(args.master, clip)

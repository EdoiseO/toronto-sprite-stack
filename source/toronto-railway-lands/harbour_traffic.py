"""Render a locked-off night view along the Gardiner by the waterfront."""
import argparse
from pathlib import Path
import subprocess
import tempfile

from district_scene import Scene, tracking_camera

SIZE = (720,720)
FPS = 24
DURATION = 8
START = 24.
DEST = Path(__file__).resolve().parent / 'night-waterfront' / 'Harbour traffic.mp4'


def camera():
    return tracking_camera(-310,415,132,1.82,.78,SIZE,.58)


def write_clip(bake, output):
    scene = Scene(bake)
    if not scene.night:
        raise ValueError('The waterfront traffic shot requires the night edition')
    frame = camera()
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        dest=Path(tmp)/'traffic.mp4'
        cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24',
             '-s','720x720','-framerate',str(FPS),'-i','pipe:0','-an',
             '-vf','scale=out_color_matrix=bt709,setsar=1','-c:v','libx264','-preset','veryfast',
             '-threads','1','-crf','17','-maxrate','7600k','-bufsize','2000k',
             '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
             '-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ff:
            try:
                for i in range(FPS*DURATION):
                    img=scene.frame(START+i/FPS,frame)
                    ff.stdin.write(img.tobytes())
            finally:
                ff.stdin.close()
            if ff.wait():raise RuntimeError('Traffic clip encoder failed')
        if dest.stat().st_size>=10_000_000:raise RuntimeError('Traffic clip exceeded the upload budget')
        dest.replace(output)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('bake',type=Path)
    p.add_argument('--output',type=Path,default=DEST)
    args=p.parse_args()
    write_clip(args.bake,args.output)

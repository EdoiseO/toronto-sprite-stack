"""Render the wide Toronto backdrop, with a fixed camera and a looping clock."""
from functools import lru_cache
from pathlib import Path
import argparse
import subprocess
from tempfile import TemporaryDirectory
from PIL import Image
from district_scene import Camera, Scene, bake
from round4_release import prepare_bake

SIZE = (2320,1316)
TOWER_X, TOWER_Y, ZOOM = 185., 510., .72
START = 47.
FPS = 24


@lru_cache(maxsize=1)
def setup(folder):
    scene=Scene(folder)
    orbit=scene.camera(START)
    camera=Camera(tuple(n*3//2 for n in SIZE),orbit.yaw,3*ZOOM,orbit.squash,
                  3*TOWER_X,3*TOWER_Y)
    return scene,camera


def frame(folder,i):
    scene,camera=setup(folder)
    return scene.frame((START+i/FPS)%60,camera,fixed=True).resize(SIZE,Image.Resampling.LANCZOS)


def movie(folder,target,*,full=False):
    # The portfolio loop covers the whole timed state. The longer master keeps
    # the original 24 frames per second and the complete one-minute clock.
    fps=FPS if full else 16
    count=60*fps if full else round(16.5*fps)
    command=['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo',
             '-pix_fmt','rgb24','-s','2320x1316','-framerate',str(fps),'-i','pipe:0','-an',
             '-c:v','libx264rgb','-crf','0','-preset','ultrafast','-threads','2',str(target)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for i in range(count):
            pic=frame(folder,i*(FPS/fps))
            if not i:
                # The fixed camera holds the static surfaces in its colour,
                # depth and light buffers. Retain only the moving models.
                scene,_=setup(folder)
                keep=set(scene.keys.values())|{o[5] for o in scene.objects if o[0]=='tower'}
                scene.vol={k:v for k,v in scene.vol.items() if k in keep}
            encoder.stdin.write(pic.tobytes())
            if i%fps==0:
                print('Rendered',i//fps,'seconds',flush=True)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('FFmpeg could not finish the master.')
    setup.cache_clear()


def animated(master,output,still,rate=16):
    # One stable, shared palette. Building it in a separate pass avoids
    # buffering the uncompressed city sequence while measuring colours.
    common=['ffmpeg','-nostdin','-loglevel','error','-y','-filter_complex_threads','2',
            '-threads','2','-i',str(master)]
    with TemporaryDirectory(prefix='railway-palette-') as folder:
        palette=Path(folder)/'palette.png'
        subprocess.run(common+['-vf','trim=duration=16.5,fps=2,format=rgb24,palettegen=stats_mode=full:reserve_transparent=1',
            '-frames:v','1',str(palette)],check=True)
        graph=(f'[0:v]trim=duration=16.5,fps={rate},format=gbrp,settb=1/{rate}[clip];'
               f'[1:v]fps={rate},format=gbrp,settb=1/{rate}[still];'
               '[clip][still]xfade=transition=fade:duration=0.7:offset=15.8,'
               f'trim=end_frame={round(rate*16.5)},format=rgb24[loop];'
               '[loop][2:v]paletteuse=dither=none:diff_mode=rectangle[seq]')
        subprocess.run(common+['-loop','1','-framerate',str(rate),'-i',str(still),
            '-i',str(palette),'-filter_complex',graph,'-map','[seq]','-loop','0',
            '-gifflags','+offsetting+transdiff',str(output)],check=True)


def deliver(master,output):
    common=['ffmpeg','-nostdin','-loglevel','error','-y','-i',str(master)]
    subprocess.run(common+['-vf','scale=iw:ih:out_color_matrix=bt709,setsar=1',
        '-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','14','-preset','fast',
        '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-threads','4',
        '-movflags','+faststart',str(output/'Toronto-wide-motion.mp4')],check=True)
    still=output/'Toronto-wide-midnight.png'
    animated(master,output/'Toronto-wide-Figma.gif',still)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full',action='store_true',help='Render the full one-minute source clock')
    parser.add_argument('--output',type=Path,default=Path('wide'))
    parser.add_argument('--ready',type=Path,help='Existing fourth midnight bake')
    parser.add_argument('--stills-only',action='store_true')
    parser.add_argument('--daylight',action='store_true',help='Include the original daylight edition at the same angle')
    parser.add_argument('--keep-master',action='store_true',help='Retain RGB video for compositing')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='railway-lands-') as tmpdir:
        tmp=Path(tmpdir)
        folder=args.ready
        if folder is None:
            bake(tmp/'base',night=True,reviewed=True,legacy_street_pools=False)
            folder=prepare_bake(tmp/'base',tmp/'night')
        frame(folder,0).save(args.output/'Toronto-wide-midnight.png')
        setup.cache_clear()
        if args.daylight:
            bake(tmp/'day',night=False,reviewed=True)
            frame(tmp/'day',0).save(args.output/'Toronto-wide-daylight.png')
            setup.cache_clear()
        if not args.stills_only:
            target=(args.output if args.keep_master else tmp)/'fixed.mkv'
            movie(folder,target,full=args.full)
            deliver(target,args.output)

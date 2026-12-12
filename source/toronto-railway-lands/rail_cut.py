"""Three shots from a continuous 21 seconds on the Union Station Rail Corridor.

Render with the same baked district passed to the orbit renderer. The moving
cars stay in world space throughout a cut. Foreground bridges and buildings
use the district's ordinary depth buffer.
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import argparse
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from district_scene import OUTPUT, Scene, tracking_camera
from district_trains import survey as track_survey
from district_ground import read as ground_survey
from graphics import PAPER, INK, MUTED, LINE, font

SIZE = (840, 840)
FPS = 24
SHOT_LENGTH = 7
SCENE_START = -2


# The overview samples its ground at 1 m per pixel. These closer cameras
# resolve both rails, so rasterize the same track survey on a 0.2 m grid.
RAIL_TILE = (-200, -290, 480, 40)
RAIL_SCALE = 5


def detailed_ballast(scene):
    west, north, east, south = RAIL_TILE
    scale = RAIL_SCALE
    size = (east - west) * scale, (south - north) * scale
    rng = np.random.default_rng(8729)
    stones = rng.integers(-6, 7, (*size[::-1], 1), dtype=np.int8)
    tile = Image.fromarray((np.array([65, 65, 68], np.int16) + stones).astype(np.uint8))
    mask = Image.new('L', size)
    d, m = ImageDraw.Draw(tile), ImageDraw.Draw(mask)
    rails = []

    def point(x, y):
        return (round((x - west) * scale), round((y - north) * scale))

    for way in track_survey().values():
        dist = 0
        for (x, y), (end_x, end_y) in zip(way, way[1:]):
            dx, dy = end_x - x, end_y - y
            length = float(np.hypot(dx, dy))
            if not length:
                continue
            if (max(x, end_x) < west - 4 or min(x, end_x) > east + 4 or
                    max(y, end_y) < north - 4 or min(y, end_y) > south + 4):
                dist += length
                continue
            ux, uy = dx / length, dy / length
            m.line((point(x, y), point(end_x, end_y)), fill=255, width=5 * scale)
            for j, along in enumerate(np.arange((-dist) % .67, length, .67)):
                tx, ty = x + along * ux, y + along * uy
                tone = (j * 13 + int(x)) % 9
                d.line((point(tx - uy * 1.26, ty + ux * 1.26),
                        point(tx + uy * 1.26, ty - ux * 1.26)),
                       fill=(70 + tone, 63 + tone, 60 + tone), width=2)
            for offset, ink in ((-.72, (149, 147, 135)), (.72, (119, 127, 130))):
                ox, oy = -uy * offset, ux * offset
                rails.append((point(x + ox, y + oy), point(end_x + ox, end_y + oy), ink))
            dist += length
    for a, b, ink in rails:
        d.line((a, b), fill=ink, width=1)
    for path in ground_survey('ground_detail')['platforms']:
        if len(path) > 3 and path[0] == path[-1]:
            m.polygon([point(x, y) for x, y in path], fill=0)

    # Keep the colour of the local illumination on the finer track bed. The
    # steel rails and sleepers still occupy their surveyed positions.
    ax, ay, step = scene.meta['ground']
    bounds = tuple(int((v - origin) / step) for v, origin in
                   zip(RAIL_TILE, (ax, ay, ax, ay)))
    l, t, r, b = bounds
    light = Image.fromarray(scene.atlas[t:b, l:r]).filter(ImageFilter.GaussianBlur(3 / step))
    if scene.meta.get('edition') == 'waterfront-night':
        illum = np.asarray(light.resize(size, Image.Resampling.BILINEAR))
        material = np.asarray(tile).copy()
        for row in range(0, len(illum), 120):
            band = material[row:row + 120]
            band[:] = np.minimum(255, band.astype(np.uint16) * illum[row:row + 120] // 77)
        tile = Image.fromarray(material)
    else:
        tone = np.asarray(light.convert('L').resize(size, Image.Resampling.BILINEAR), dtype=np.uint16)
        factor = np.clip(tone + 25, 59, 100)
        tile = Image.fromarray((np.asarray(tile).astype(np.uint16) * factor[..., None] // 100).astype(np.uint8))
    cut = Image.fromarray(scene.cut[t:b, l:r]).resize(size, Image.Resampling.NEAREST)
    tile.putalpha(Image.fromarray(np.minimum(np.asarray(mask), np.asarray(cut))))
    return tile


class TrackScene(Scene):
    def __init__(self, path):
        super().__init__(path)
        self.detail = detailed_ballast(self)

    def base(self, cam):
        ground = Image.fromarray(super().base(cam))
        west, north = RAIL_TILE[:2]
        height = cam.squash * cam.zoom
        a, b = cam.c / cam.zoom, cam.s / height
        d, e = -cam.s / cam.zoom, cam.c / height
        c = -a * cam.offx - b * cam.offy - west
        f = -d * cam.offx - e * cam.offy - north
        coeff = tuple(v * RAIL_SCALE for v in (a, b, c, d, e, f))
        layer = self.detail.transform(cam.size, Image.Transform.AFFINE, coeff, Image.Resampling.NEAREST)
        ground.paste(layer, mask=layer.getchannel('A'))
        return np.array(ground)


@dataclass(frozen=True)
class Shot:
    service: str
    caption: str
    target: str
    reference_x: float
    yaw: float
    zoom: float
    slope: float
    follow: float
    along: float
    still: float
    accent: str


# The scene clock crosses the orbit loop seamlessly in the opening shot.
SHOTS = (
    Shot('GO Transit', 'Eastbound bilevel train', 'go-cab', 142,
         181, 5.05, 1.28, .69, -35, 2.8, '#aacf93'),
    Shot('UP Express', 'Union-bound airport train', 'up-centre', 230,
         27, 5.4, 1.86, .72, 0, 5.9, '#d0c49b'),
    Shot('VIA Rail', 'Westbound Corridor train', 'via-locomotive', 0,
         214, 5.2, 1.67, .60, 30, 3.4, '#f5c76a'),
)


def time_at(index, seconds):
    return (SCENE_START + index * SHOT_LENGTH + seconds) % 60


def subject(scene, index, seconds):
    shot = SHOTS[index]
    cars = (o for o in scene.actors(time_at(index, seconds)) if o[0] == shot.target)
    return min(cars, key=lambda o: abs(o[1] - shot.reference_x))


@lru_cache(maxsize=9)
def midpoint(scene, index):
    car = subject(scene, index, SHOT_LENGTH / 2)
    return car[1], car[2]


def camera(scene, index, car):
    shot = SHOTS[index]
    mid_x, mid_y = midpoint(scene, index)
    # A partial follow keeps the motion of the buildings slower than the train.
    x = mid_x + (car[1] - mid_x) * shot.follow + shot.along
    y = mid_y + (car[2] - mid_y) * shot.follow - shot.along * .27
    return tracking_camera(x, y, shot.yaw, shot.zoom, shot.slope, SIZE, .55)


def train_frame(scene, index, local, diagnostic=False):
    car = subject(scene, index, local)
    return scene.frame(time_at(index, local), camera(scene, index, car), diagnostic)


@lru_cache(maxsize=3)
def caption(index):
    shot = SHOTS[index]
    underlay = Image.new('RGBA', (260, 61))
    d = ImageDraw.Draw(underlay)
    d.rounded_rectangle((0, 0, 255, 59), radius=6, fill=(14, 25, 35, 226))
    d.rounded_rectangle((12, 13, 15, 46), radius=2, fill=shot.accent)
    d.text((25, 4), shot.service, fill='#f6f0df', font=font(23, 'bold'))
    d.text((26, 34), shot.caption, fill='#c7d2cf', font=font(15))
    return underlay


def label(image, index, local):
    opacity = max(0, min(1, (local - .08) / .30, (3.7 - local) / .5))
    if opacity:
        card = caption(index)
        alpha = card.getchannel('A')
        if opacity < 1:
            alpha = alpha.point(lambda a: round(a * opacity))
        image.paste(card, (22, SIZE[1] - card.height - 17), alpha)
    return image


def still_sheet(scene, output):
    w, h = SIZE[0] + 64, 1140
    night = scene.meta.get('edition') == 'waterfront-night'
    paper, ink, muted, line = (
        ('#111d2b', '#ecebdc', '#aabec0', '#344553') if night else (PAPER, INK, MUTED, LINE)
    )
    image = Image.new('RGB', (w, h), paper)
    d = ImageDraw.Draw(image)
    d.text((31, 20), 'TORONTO   /   RAILWAY LANDS', font=font(16, 'bold'), fill=muted)
    d.text((28, 40), 'Union rail traffic', font=font(51, 'title'), fill=ink)
    for i, shot in enumerate(SHOTS):
        y = 111 + i * 340
        still_time = round(shot.still * FPS) / FPS
        frame, owners, actors = train_frame(scene, i, still_time, True)
        service = shot.target.partition('-')[0] + '-'
        ids = [a[8] for a in actors if a[0].startswith(service)]
        rows = np.nonzero(np.isin(owners, ids))[0]
        if not len(rows):
            raise ValueError(f'{shot.service} is hidden')
        crop_height = 266
        # Center the photograph around the actual train pixels left after occlusion.
        car = subject(scene, i, still_time)
        car_rows = np.nonzero(owners == car[8])[0]
        position = round(np.median(rows)) - crop_height // 2
        if len(car_rows):
            position = int(np.clip(position, car_rows.max() + 19 - crop_height, car_rows.min() - 18))
        top = min(SIZE[1] - crop_height, max(0, position))
        image.paste(frame.crop((0, top, SIZE[0], top + crop_height)), (32, y))
        d.text((31, y + crop_height + 9), shot.service, font=font(27, 'bold'), fill=ink)
        _, _, text_end, _ = d.textbbox((31, 0), shot.service, font=font(27, 'bold'))
        d.text((text_end + 18, y + crop_height + 15), shot.caption,
               font=font(19), fill=muted)
        clip_time = i * SHOT_LENGTH + still_time
        seconds, frames = divmod(round(clip_time * FPS), FPS)
        code = f'00:{seconds:02d}:{frames:02d}'
        d.text((w - 33, y + crop_height + 18), code, anchor='ra', font=font(16, 'mono'), fill=muted)
        if i + 1 < len(SHOTS):
            d.line((32, y + 321, w - 32, y + 321), fill=line)
    image.save(output, optimize=True)


def check_visibility(scene):
    """Confirm that the subject and a train-length group survive in every shot."""
    for i, shot in enumerate(SHOTS):
        prefix = shot.target.partition('-')[0] + '-'
        visible = []
        for local in np.linspace(0, SHOT_LENGTH - 1 / FPS, 15):
            _, owners, roster = train_frame(scene, i, local, True)
            car = subject(scene, i, local)
            ids = [o[8] for o in roster if o[0].startswith(prefix)]
            visible.append((np.count_nonzero(owners == car[8]), np.isin(owners, ids).sum()))
        minimum_car, minimum_service = np.min(visible, axis=0)
        print(f'{shot.service}: min {minimum_car} pixels of featured car; '
              f'{minimum_service} pixels of service', flush=True)
        if minimum_service < 2200:
            raise RuntimeError(f'{shot.service} has a hidden frame')


def draw_section(args):
    path, directory, index = args
    scene = TrackScene(path)
    dest = Path(directory) / f'{index}.mp4'
    w, h = SIZE
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-y',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(FPS),
           '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
           '-threads', '1', '-preset', 'veryfast', '-crf', '16',
           '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
           '-vf', 'scale=out_color_matrix=bt709', str(dest)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        try:
            for n in range(FPS * SHOT_LENGTH):
                local = n / FPS
                image = label(train_frame(scene, index, local), index, local)
                enc.stdin.write(image.tobytes())
        finally:
            enc.stdin.close()
        if enc.wait():
            raise RuntimeError(f'Video encoding failed for {SHOTS[index].service}')
    return dest


def deliver(movie, destination):
    # Share the rail film directly as a regular attachment as well.
    # Use the lossless concatenation whenever it already fits.
    if movie.stat().st_size <= 9_500_000:
        os.replace(movie, destination)
        return
    smaller = movie.with_name('share.mp4')
    subprocess.run([
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', '-i', str(movie),
        '-map', '0:v:0', '-an', '-c:v', 'libx264', '-preset', 'medium', '-threads', '2',
        '-pix_fmt', 'yuv420p', '-crf', '19', '-maxrate', '3350k', '-bufsize', '3500k',
        '-movflags', '+faststart', str(smaller),
    ], check=True)
    if smaller.stat().st_size > 9_500_000:
        raise RuntimeError('Rail film exceeds the attachment budget')
    os.replace(smaller, destination)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('bake', type=Path, help='Folder containing district.json and the baked models')
    ap.add_argument('--output', type=Path, default=OUTPUT)
    ap.add_argument('--workers', type=int, choices=(1, 2), default=2)
    ap.add_argument('--proof-only', action='store_true')
    args = ap.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    scene = TrackScene(args.bake)
    check_visibility(scene)
    still_sheet(scene, args.output / 'Union rail traffic.png')
    if args.proof_only:
        return
    with tempfile.TemporaryDirectory(prefix='union-film-', dir=args.output) as directory:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            segments = list(pool.map(draw_section, ((args.bake, directory, i) for i in range(3))))
        dest = Path(directory) / 'movie.mp4'
        manifest = Path(directory) / 'segments.txt'
        manifest.write_text(''.join(f"file '{p.name}'\n" for p in segments))
        cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-y',
               '-f', 'concat', '-safe', '1', '-i', str(manifest), '-c', 'copy',
               '-movflags', '+faststart', str(dest)]
        subprocess.run(cmd, check=True)
        deliver(dest, args.output / 'At track level.mp4')


if __name__ == '__main__':
    main()

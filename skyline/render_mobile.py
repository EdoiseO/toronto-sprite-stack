"""Rebuild the mobile skyline stills, 16.5 s MP4 and 12 s Figma GIF.

Uses the original Railway Lands renderer and survey. See source/README.md for
dependencies and source/Sources and credits.md for attribution. Contains
information licensed under the Open Government Licence – Toronto. Additional
geometry © OpenStreetMap contributors, ODbL.
"""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "source" / "toronto-railway-lands"
FFMPEG = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y"]
FPS = 16
FRAMES = 264
FILES = ("day.png", "night.png", "motion.mp4", "lights.gif")


def bake_plates(city, tmp):
    for night, name in ((True, "night"), (False, "day")):
        print(f"Baking {name}", flush=True)
        folder = tmp / name
        if night:
            base = tmp / "base"
            city.bake(base, night=True, reviewed=True, legacy_street_pools=False)
            city.prepare_bake(base, folder)
            shutil.rmtree(base)
        else:
            city.bake(folder, night=False, reviewed=True)
        scene, _ = city.setup(folder)
        if any(actor[6] == "train" for actor in scene.actors(city.START)):
            raise ValueError(f"Unexpected train in {name} still")
        city.frame(folder, 0).save(tmp / f"{name}.png", compress_level=4)
        city.setup.cache_clear()
        del scene
        if not night:
            shutil.rmtree(folder)


def render_motion(city, tmp):
    from PIL import Image

    scene, _ = city.setup(tmp / "night")
    actors = scene.actors
    traffic = []

    def checked_actors(t):
        records = list(actors(t))
        if any(a[6] == "train" or a[0].startswith(("up-", "via-", "go-")) for a in records):
            raise ValueError(f"Unexpected train at {t} s")
        traffic.append(sum(a[6] == "road" for a in records))
        return iter(records)

    # Produce the MP4 and a smaller lossless source for the GIF in one pass.
    video = tmp / "motion.mp4"
    command = FFMPEG + [
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "2320x1316",
        "-framerate", str(FPS), "-i", "pipe:0", "-an", "-filter_threads", "2",
        "-vf", "scale=iw:ih:out_color_matrix=bt709,setsar=1",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "fast",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-threads", "4", "-movflags", "+faststart", video,
        "-vf", "select='not(mod(n,2))',setpts=N/(8*TB),scale=1312:744:flags=lanczos,setsar=1",
        "-frames:v", "96", "-r", "8", "-c:v", "libx264rgb", "-crf", "0",
        "-preset", "ultrafast", "-threads", "2", tmp / "small.mkv",
    ]
    with patch.object(scene, "actors", checked_actors), subprocess.Popen(
        command, stdin=subprocess.PIPE
    ) as encoder:
        for index in range(FRAMES):
            frame = city.frame(tmp / "night", index * city.FPS / FPS)
            if index == 0:
                with Image.open(tmp / "night.png") as poster:
                    if poster.tobytes() != frame.tobytes():
                        raise ValueError("Opening frame differs from night.png")
                # Static meshes are now baked into the fixed camera buffers.
                keep = set(scene.keys.values()) | {o[5] for o in scene.objects if o[0] == "tower"}
                scene.vol = {k: v for k, v in scene.vol.items() if k in keep}
            encoder.stdin.write(frame.tobytes())
            if index % FPS == 0:
                print(f"Frame {index + 1} of {FRAMES}", flush=True)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg could not encode the mobile animation")
    if len(traffic) != FRAMES or min(traffic) == 0:
        raise ValueError("Expected road traffic in every frame")
    print(f"{FRAMES} frames, no trains, {min(traffic)}–{max(traffic)} road actors")
    subprocess.run(FFMPEG + ["-xerror", "-i", video, "-f", "null", "-"], check=True)


def render_gif(tmp):
    from PIL import Image

    palette = tmp / "palette.png"
    gif = tmp / "lights.gif"
    common = FFMPEG + ["-filter_complex_threads", "2", "-threads", "2", "-i", tmp / "small.mkv"]
    subprocess.run(common + [
        "-vf", "format=rgb24,palettegen=stats_mode=full:reserve_transparent=1",
        "-frames:v", "1", palette,
    ], check=True)
    for fps in (8, 6):
        graph = (
            f"[0:v]trim=duration=12,fps={fps},format=gbrp,settb=1/{fps}[clip];"
            f"[1:v]scale=1312:744:flags=lanczos,setsar=1,fps={fps},format=gbrp,settb=1/{fps}[still];"
            "[clip][still]xfade=transition=fade:duration=0.75:offset=11.125,"
            f"trim=end_frame={12 * fps},format=rgb24[loop];"
            "[loop][2:v]paletteuse=dither=none:diff_mode=rectangle[seq]"
        )
        # GIF delays are in centiseconds. Finish exactly at 12 seconds.
        final_delay = 1200 - round((12 * fps - 1) * 100 / fps)
        subprocess.run(common + [
            "-loop", "1", "-framerate", str(fps), "-i", tmp / "night.png", "-i", palette,
            "-filter_complex", graph, "-map", "[seq]", "-loop", "0",
            "-final_delay", str(final_delay), "-gifflags", "+offsetting+transdiff", gif,
        ], check=True)
        if gif.stat().st_size >= 9_800_000:
            continue
        with Image.open(gif) as image:
            if image.size != (1312, 744) or image.n_frames != 12 * fps or image.info.get("loop") != 0:
                raise ValueError("Unexpected GIF dimensions, frame count or loop setting")
            duration = 0
            for i in range(image.n_frames):
                image.seek(i)
                duration += image.info["duration"]
            if duration != 12_000:
                raise ValueError(f"Unexpected GIF duration of {duration} ms")
        return
    raise ValueError("GIF exceeds the Figma upload budget")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "mobile",
                        help="Directory for the four assets (default skyline/mobile)")
    output = parser.parse_args().output.resolve()
    if not shutil.which("ffmpeg"):
        parser.error("FFmpeg with libx264 and libx264rgb is required")
    sys.path.insert(0, str(SOURCE))
    import city_motion as city
    import district_scene

    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".skyline-", dir=output) as folder:
        tmp = Path(folder)
        # Keep even the compiled rasterizer in this run's scratch directory.
        with patch.object(tempfile, "tempdir", folder), patch.object(
            district_scene, "train_poses", lambda t: iter(())
        ):
            try:
                bake_plates(city, tmp)
                render_motion(city, tmp)
            finally:
                city.setup.cache_clear()
            render_gif(tmp)
        for name in FILES:
            (tmp / name).replace(output / name)
    print(f"Mobile skyline assets written to {output}")


if __name__ == "__main__":
    main()

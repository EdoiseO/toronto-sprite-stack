"""Build both README WebP loops in a new directory using the bundled clock data."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import tempfile
import sys


def encode(image, path, quality):
    image.save(path, format="WEBP", quality=quality, method=4, exact=False)
    return path


def compress(folder, weather):
    import numpy as np
    from PIL import Image

    previous = None
    for i, source in enumerate(sorted(folder.glob("*.png"))):
        with Image.open(source) as frame:
            rgb = frame.convert("RGB")
        pixels = np.asarray(rgb, dtype=np.int16)
        # The weather sequence starts with its fourth frame after looping.
        if previous is None or (weather and i == 3):
            previous = pixels.copy()
        else:
            diff = abs(pixels - previous).max(axis=2)
            tiles = diff.reshape(508 // 4, 4, 896 // 4, 4)
            changed = (tiles.max(axis=(1, 3)) >= 10) | (tiles.mean(axis=(1, 3)) > 2.3)
            if changed.mean() < .5:
                mask = changed.repeat(4, axis=0).repeat(4, axis=1)
                rgb.putalpha(Image.fromarray(mask.astype("uint8") * 255))
                np.copyto(previous, pixels, where=mask[:, :, None])
            else:
                previous = pixels.copy()
        yield rgb, source.with_suffix(".webp")


def build(kind, root, output):
    from PIL import Image

    folder = root / kind
    script = Path(__file__).with_name("render.cjs").resolve()
    subprocess.run(["node", str(script), kind, str(folder), str(root / "web")], check=True)
    weather = kind == "weather"
    fps, count = (8, 288) if weather else (12, 240)
    # Keep the README lightweight without sacrificing animation timing.
    # Recompress the lossless frames only when a detailed scene needs it.
    for quality in (54, 46, 38):
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(encode, image, path, quality) for image, path in compress(folder, weather)]
            frames = [job.result() for job in jobs]
        if len(frames) != count:
            raise ValueError(f"Expected {count} frames for {kind}, received {len(frames)}")
        if weather:
            frames = frames[3:] + frames[:3]
        target = output / f"Toronto-{kind}.webp"
        args = ["webpmux"]
        for i, frame in enumerate(frames):
            ms = round((i + 1) * 1000 / fps) - round(i * 1000 / fps)
            args.extend(["-frame", frame.name, f"+{ms}+0+0+0+b"])
        subprocess.run(args + ["-loop", "0", "-o", str(target)], cwd=folder, check=True)
        if target.stat().st_size < 10_000_000:
            break
    with Image.open(target) as loop:
        if loop.n_frames != count or loop.info["loop"] != 0 or loop.size != (896, 508):
            raise ValueError(f"Invalid loop for {kind}")
        duration = 0
        for i in range(loop.n_frames):
            loop.seek(i)
            loop.load()
            duration += loop.info["duration"]
        if duration != count * 1000 // fps:
            raise ValueError(f"Unexpected {kind} duration of {duration} ms")
    shutil.rmtree(folder)


def film(root, output):
    script = Path(__file__).with_name("render.cjs").resolve()
    notice = ("Map data © OpenStreetMap contributors. Open Government Licence – Toronto. "
              "VIA Rail Canada. Data used in this product or service is provided with the "
              "permission of Metrolinx. Metrolinx makes no representations or warranties of "
              "any kind, express or implied, with respect to the Data and assumes no "
              "responsibility for the accuracy or currency of the data used in this product or service.")
    with subprocess.Popen(["node", str(script), "film", "-", str(root / "web")],
                          stdout=subprocess.PIPE) as renderer:
        try:
            subprocess.run([
                "ffmpeg", "-v", "error", "-n", "-f", "image2pipe", "-framerate", "24", "-i", "pipe:0",
                "-vf", "scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                "-c:v", "libx264", "-threads", "2", "-pix_fmt", "yuv420p", "-crf", "18",
                "-preset", "fast", "-maxrate", "9M", "-bufsize", "14M", "-metadata", "comment=" + notice,
                "-movflags", "+faststart", str(output / "Toronto-weather.mp4"),
            ], stdin=renderer.stdout, check=True)
        finally:
            renderer.stdout.close()
        if renderer.wait():
            raise RuntimeError("Weather renderer failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new output directory")
    parser.add_argument("--film", action="store_true", help="also render the 54-second weather MP4")
    args = parser.parse_args()
    destination = args.destination.absolute()
    if destination.exists() or destination.is_symlink():
        parser.error("Choose a new destination directory")
    for tool in (["node", "webpmux"] + (["ffmpeg"] if args.film else [])):
        if not shutil.which(tool):
            parser.error(f"Missing {tool} on PATH")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        root = Path(temp)
        output = root / "loops"
        output.mkdir()
        builder = Path(__file__).resolve().parents[2] / "clock/build.py"
        subprocess.run([sys.executable, str(builder), "--web", str(root / "web")], check=True)
        for kind in ("cycle", "weather"):
            build(kind, root, output)
        if args.film:
            film(root, output)
        output.rename(destination)
    print(destination)


if __name__ == "__main__":
    main()

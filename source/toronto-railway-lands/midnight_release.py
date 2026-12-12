"""Render the reviewed Toronto district from its voxel models and surveyed terrain."""
import argparse
from contextlib import ExitStack
from pathlib import Path
import tempfile

from PIL import Image

from assemble_district import film, master_frame, share
from district_scene import Scene, bake


def release(night_path, day_path, output, review, workers, proofs_only, movie_only):
    output.mkdir(parents=True, exist_ok=True)
    review.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        def edition(path, night):
            if path is None:
                path = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="toronto-reviewed-")))
                bake(path, night=night, reviewed=True)
            return path

        night_path = edition(night_path, True)
        if not movie_only:
            day_path = edition(day_path, False)
            for name, path in (("Toronto at midnight", night_path), ("Toronto in daylight", day_path)):
                frame = master_frame(Scene(path), 47)
                frame.save(review / f"{name}.png")
                size = tuple(n * 2 for n in frame.size)
                frame.resize(size, Image.Resampling.NEAREST).save(output / f"{name}.png")
        if not proofs_only:
            master = output / "Toronto at midnight.mp4"
            film(night_path, workers, master)
            share(master, output / "Toronto at midnight - Discord.mp4")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--night-bake", type=Path)
    parser.add_argument("--day-bake", type=Path)
    parser.add_argument("--output", type=Path, default=root / "midnight-review")
    parser.add_argument("--review", type=Path, default=root / "review" / "round3")
    parser.add_argument("--workers", type=int, default=4)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--proofs-only", action="store_true")
    mode.add_argument("--movie-only", action="store_true")
    args = parser.parse_args()
    release(args.night_bake, args.day_bake, args.output, args.review, args.workers, args.proofs_only, args.movie_only)

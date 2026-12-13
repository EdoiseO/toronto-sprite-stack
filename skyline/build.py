"""Bundle the desktop and phone skyline previews into self-contained HTML files."""

import argparse
from base64 import b64encode
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
TYPES = {".png": "image/png", ".mp4": "video/mp4"}
PAGES = {"desktop": "Explore-the-skyline.html", "mobile": "Explore-the-skyline-mobile.html"}


def bundle(page):
    def embed(match):
        source = (HERE / match[1]).resolve()
        source.relative_to(HERE.parent)
        mime = TYPES[source.suffix]
        encoded = b64encode(source.read_bytes()).decode("ascii")
        return f'src="data:{mime};base64,{encoded}"'

    html = (HERE / f"{page}.html").read_text(encoding="utf-8")
    motion = (HERE / "motion.js").read_text(encoding="utf-8")
    html = html.replace('<script src="motion.js"></script>', f'<script>{motion}</script>')
    return re.sub(r'\bsrc="([^"]+)"', embed, html)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "dist")
    directory = parser.parse_args().output
    directory.mkdir(parents=True, exist_ok=True)
    for page, filename in PAGES.items():
        target = directory / filename
        target.write_bytes(bundle(page).encode("utf-8"))
        print(target)


if __name__ == "__main__":
    main()

"""Export the Grand Crossing still and truck details from the movie renderer."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from avenue_camera import Camera
from grand_render import GrandCrossing, OUTPUT_DIR, SIZE
from grand_traffic import FPS, FRAME_COUNT
from grand_trucks import SEMI_FRONT, SEMI_REAR
from orbit_avenue import START_ANGLE, project_object


MOMENTS = (
    ("semi", "Tractor-trailer", "Right turn", 138),
    ("farm-truck", "Farm truck", "Left turn", 128),
    ("moving-truck", "Moving truck", "Through the junction", 322),
    ("mixer", "Concrete mixer", "Left turn", 1048),
    ("recovery", "Recovery truck", "Right turn", 1041),
    ("tipper", "Dump truck", "Through the junction", 1140),
)
HERO_FRAME = 138
DETAIL_SIZE = (158, 94)
ZOOM = 3
NEAREST = Image.Resampling.NEAREST


def font(size, bold=False):
    filename = "Trebuchet MS Bold.ttf" if bold else "Trebuchet MS.ttf"
    try:
        return ImageFont.truetype(filename, size)
    except OSError:
        return ImageFont.load_default(size=size)


def focal_point(scene, frame, kind):
    cam = Camera(START_ANGLE + 360 * frame / FRAME_COUNT, *SIZE)
    names = {SEMI_FRONT, SEMI_REAR} if kind == "semi" else {kind}
    bounds = []
    for (key, sx, sy, yaw, scale), phase in scene.vehicle_poses(cam, frame):
        if key in names:
            part = project_object(key, (), scale, yaw, (sx, sy), phase)
            x, y = part.xy
            h, w = part.z.shape
            bounds.append((x, y, x + w, y + h))
    if len(bounds) != len(names):
        raise ValueError(f"{kind} is outside the movie frame at {frame}")
    return ((min(b[0] for b in bounds) + max(b[2] for b in bounds)) / 2,
            (min(b[1] for b in bounds) + max(b[3] for b in bounds)) / 2)


def closeup(image, center):
    w, h = DETAIL_SIZE
    x = max(0, min(image.width - w, round(center[0] - w / 2)))
    y = max(0, min(image.height - h, round(center[1] - h / 2)))
    return image.crop((x, y, x + w, y + h)).resize((w * ZOOM, h * ZOOM), NEAREST)


def timestamp(frame):
    seconds = frame / FPS
    return f"{int(seconds // 60):02}:{seconds % 60:05.2f}"


def proof(baked=None):
    scene = GrandCrossing(baked)
    w, h = (v * ZOOM for v in DETAIL_SIZE)
    margin, gutter, header, caption = 38, 24, 103, 82
    paper, white, muted, amber = "#171d29", "#ecebe3", "#acb7c5", "#edbf87"
    sheet = Image.new("RGB", (2 * (margin + w) + gutter, header + 3 * (h + caption)), paper)
    draw = ImageDraw.Draw(sheet)
    draw.text((margin, 28), "Grand Crossing", fill=white, font=font(39, True), anchor="lt")
    draw.text((sheet.width - margin, 40), "Trucks in traffic", fill=muted, font=font(23), anchor="rt")
    draw.line((margin, 79, sheet.width - margin, 79), fill="#465261")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for i, (kind, name, maneuver, frame) in enumerate(MOMENTS):
        still = scene.frame(frame, size=SIZE)
        detail = closeup(still, focal_point(scene, frame, kind))
        x = margin + (i % 2) * (w + gutter)
        y = header + (i // 2) * (h + caption)
        sheet.paste(detail, (x, y))
        draw.text((x, y + h + 13), name, font=font(25, True), fill=white, anchor="lt")
        draw.text((x + w, y + h + 14), timestamp(frame), font=font(20), fill=amber, anchor="rt")
        draw.text((x, y + h + 44), maneuver, font=font(18), fill=muted, anchor="lt")
        if frame == HERO_FRAME:
            save_hero(still)
    if HERO_FRAME not in [item[-1] for item in MOMENTS]:
        save_hero(scene.frame(HERO_FRAME, size=SIZE))
    sheet.save(OUTPUT_DIR / "Trucks in traffic.png", optimize=True)


def save_hero(image):
    image.resize((2 * SIZE[0], 2 * SIZE[1]), NEAREST).save(OUTPUT_DIR / "Grand Crossing.png", optimize=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baked", type=Path, help="Use the movie's baked ground atlas")
    proof(parser.parse_args().baked)

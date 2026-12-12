"""Make a printable sprite proof book from an existing Night Avenue export.

Run with Python, Pillow and ReportLab after build_sprites.py.
"""

import json
import tempfile
from pathlib import Path

from PIL import Image, ImageChops
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parent
PAGE_W, PAGE_H = 864, 652
PAPER = "#f2ece2"
NAVY = "#101729"
TEXT = "#262637"
MUTED = "#645e66"
RULE = "#c8bfb4"


def label(pdf, x, top, text, size=10, color=TEXT, bold=False, right=False):
    pdf.setFillColor(HexColor(color))
    pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    method = pdf.drawRightString if right else pdf.drawString
    method(x, PAGE_H - top, text)


def rule(pdf, x1, x2, top):
    pdf.setStrokeColor(HexColor(RULE))
    pdf.setLineWidth(0.55)
    pdf.line(x1, PAGE_H - top, x2, PAGE_H - top)


def tight_crop(image, background, threshold=0):
    plain = Image.new("RGB", image.size, background)
    difference = ImageChops.difference(image, plain)
    if threshold:
        difference = difference.point(lambda value: 255 if value > threshold else 0)
    bounds = difference.getbbox()
    return image.crop(bounds) if bounds else image


def panels(path, columns, rows):
    """Retrieve the painted panels; the PDF will typeset its own labels."""
    with Image.open(path) as figure:
        sheet = figure.convert("RGB")
    w, h = sheet.width // columns, sheet.height // rows
    background = sheet.getpixel((0, 0))
    result = []
    for j in range(rows):
        for i in range(columns):
            x, y = i*w, j*h
            # The existing approval sheets reserve a 28-pixel bottom caption band.
            art = sheet.crop((x, y, x+w, y+h-28))
            result.append(tight_crop(art, background))
    return result


def night_image(slug):
    night = ROOT / "review" / "night-cutouts" / f"{slug}.png"
    if night.exists():
        with Image.open(night) as file:
            art = file.convert("RGB")
        return tight_crop(art, NAVY, threshold=2)
    with Image.open(ROOT / "sprites" / "cutouts" / f"{slug}.png") as file:
        sprite = file.convert("RGBA")
    background = Image.new("RGB", sprite.size, NAVY)
    background.paste(sprite, mask=sprite.getchannel("A"))
    return tight_crop(background, NAVY)


def centered_image(pdf, image, left, top, width, height, scale=None):
    if scale is None:
        scale = min(width/image.width, height/image.height)
    w, h = image.width*scale, image.height*scale
    x = left + (width-w)/2
    y = PAGE_H - top - (height+h)/2
    pdf.drawImage(ImageReader(image), x, y, w, h)


def panel_grid(pdf, gallery, captions, cols, left, top, width, cell_height):
    cell_width = width / cols
    art_height = cell_height - 20
    # Give every angle the same magnification, including narrow end-on views.
    scale = min((cell_width-16)/max(p.width for p in gallery),
                (art_height-7)/max(p.height for p in gallery))
    for n, (picture, caption) in enumerate(zip(gallery, captions)):
        x = left + n%cols*cell_width
        y = top + n//cols*cell_height
        centered_image(pdf, picture, x, y, cell_width, art_height, scale)
        pdf.setFont("Helvetica", 9.2)
        pdf.setFillColor(HexColor(MUTED))
        pdf.drawCentredString(x+cell_width/2, PAGE_H-y-art_height-12, caption)


def asset_page(pdf, slug, info, index, total, yaw):
    name = info["label"]
    pdf.bookmarkPage(slug)
    pdf.addOutlineEntry(name, slug)
    pdf.setFillColor(HexColor(PAPER))
    pdf.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    label(pdf, 29, 22, "NIGHT AVENUE", 10, bold=True)
    label(pdf, 119, 22, "Sprite proofs", 10, MUTED)
    label(pdf, 834, 22, f"{index:02d} / {total:02d}", 10, MUTED, right=True)
    rule(pdf, 29, 835, 31)
    label(pdf, 28, 68, name, 31, bold=True)
    w, d, h = info["modelSizeXYZ"]
    label(pdf, 835, 65, f"{w} W  ×  {d} D  ×  {h} H  voxels", 11, MUTED, right=True)

    hero_left, hero_top, hero_w, hero_h = 29, 83, 376, 254
    pdf.setFillColor(HexColor(NAVY))
    pdf.rect(hero_left, PAGE_H-hero_top-hero_h, hero_w, hero_h, fill=1, stroke=0)
    label(pdf, hero_left+15, hero_top+19, "Night preview", 10, "#c9d9e2", bold=True)
    hero = night_image(slug)
    # Some PDF viewers smooth low-resolution image objects during magnification.
    # Replicate the native cells before embedding to preserve the pixel edges.
    hero = hero.resize((hero.width*6, hero.height*6), Image.Resampling.NEAREST)
    centered_image(pdf, hero, hero_left+19, hero_top+33, hero_w-38, hero_h-48)

    label(pdf, 428, 99, "Orthographic views", 14, bold=True)
    straight = panels(ROOT / "review" / "four-views" / f"{slug}.png", 2, 2)
    panel_grid(pdf, straight, ["Top", "Side", "Front", "Back"], 2,
               426, 110, 410, 112)

    rule(pdf, 29, 835, 351)
    label(pdf, 29, 373, "Rotation", 16, bold=True)
    label(pdf, 835, 372, "45° increments", 10, MUTED, right=True)
    angles = panels(ROOT / "review" / "eight-angles" / f"{slug}.png", 4, 2)
    headings = [f"{(yaw+45*j)%360:g}°" for j in range(8)]
    panel_grid(pdf, angles, headings, 4, 29, 380, 806, 128)
    pdf.showPage()


def main():
    manifest = json.loads((ROOT / "sprites" / "manifest.json").read_text())
    assets = manifest["assets"]
    target = ROOT / "review" / "sprite-proof-book.pdf"
    with tempfile.NamedTemporaryFile(dir=ROOT, delete=False, suffix=".tmp") as file:
        temporary = Path(file.name)
    try:
        pdf = canvas.Canvas(str(temporary), pagesize=(PAGE_W,PAGE_H),
                            pageCompression=1, invariant=1)
        pdf.setTitle("Night Avenue | Sprite proofs")
        pdf.setAuthor("Night Avenue")
        pdf.setSubject("Standalone sprite geometry and lighting review")
        for i, (slug, info) in enumerate(assets.items(), 1):
            asset_page(pdf, slug, info, i, len(assets), manifest["previewYawDegrees"])
        pdf.save()
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"{len(assets)} sprite pages written to {target}")


if __name__ == "__main__":
    main()

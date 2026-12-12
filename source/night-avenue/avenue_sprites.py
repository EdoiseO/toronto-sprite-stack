"""Street-compositing layers derived from the approved, ground-first slice sheets."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageFilter

from avenue_materials import finish_architecture
from avenue_parking import METER_EMITTERS, meter_model, parked_volume
from avenue_skyline import NEW_BUILDINGS
from junction_signals import SIGNAL_COLORS, SIGNAL_SIZES, signal_volume
from buildings import BUILDING_EMITTERS
from details import DETAILS, DETAIL_EMITTERS
from grand_trucks import TRUCK_SIZES, truck_emitters, truck_volume
from props import PROP_EMITTERS
from studio import CREAM, MIDNIGHT, cast_volume, project
from vehicles import CARS, VEHICLE_EMITTERS


ROOT = Path(__file__).resolve().parent
ASSETS = json.loads((ROOT / "sprites/manifest.json").read_text())["assets"]
SHOPHOUSE_SIZES={"bookshop":(32,39,40),"grocer-flats":(34,39,47)}
ARCHITECTURE = {"apartments", "bathhouse", "rowhouse", "shop", "tankhouse", "theater", "warehouse"} | set(NEW_BUILDINGS) | set(SHOPHOUSE_SIZES)


# Scene fixtures and unlit parked variants use the same model interface as
# packed assets. Their source solids live alongside the parking layout.
for alias,source in [('parked-teal','teal'),('parked-coupe','coupe')]:
    ASSETS[alias] = dict(ASSETS[source],label='Parked '+ASSETS[source]['label'].lower())
ASSETS['pay-station']={'label':'Parking pay station','modelSizeXYZ':list(meter_model().shape[2::-1])}
for name,dimensions in (SIGNAL_SIZES | SHOPHOUSE_SIZES | TRUCK_SIZES).items():
    ASSETS[name]={'label':name.replace('-',' '),'modelSizeXYZ':list(dimensions)}


@dataclass(frozen=True)
class StreetSprite:
    body: Image.Image
    light: Image.Image
    shadow: Image.Image
    pivot: tuple[int, int]
    elevation: Image.Image


@lru_cache(maxsize=None)
def load_stack(kind):
    """Remove packing margins before projecting so every orientation shares a ground pivot."""
    if kind in TRUCK_SIZES:
        return truck_volume(kind)
    if kind in SHOPHOUSE_SIZES:
        from junction_shophouses import MODELS
        return MODELS[kind]()
    if kind in SIGNAL_SIZES:
        return signal_volume(kind,'red')
    if kind=='pay-station':
        return meter_model()
    if kind.startswith('parked-'):
        return parked_volume(kind)
    spec = ASSETS[kind]
    width, depth, height = spec["modelSizeXYZ"]
    with Image.open(ROOT / "sprites/stacks" / f"{kind}.png") as source:
        strip = np.array(source.convert("RGBA"))
    side = spec["width"]
    layers = strip.reshape(side, height, side, 4).transpose(1, 0, 2, 3)
    x, y = spec["leftPadding"], spec["topPadding"]
    return np.ascontiguousarray(layers[:, y:y+depth, x:x+width])


@lru_cache(maxsize=None)
def _scene_volume(kind):
    model = load_stack(kind)
    if kind=='bike':
        # A galvanized Sheffield stand meets the bicycle at its frame. The
        # feet bolt down on the private frontage, clear of the walking strip.
        model=model.copy()
        steel=(96,116,121,255)
        for x in (5,18):
            model[0:1,6:9,x-1:x+3]=(61,73,82,255)
            model[1:8,7:9,x:x+2]=steel
        model[8:10,7:9,6:19]=steel
        model[9,7:9,7:18]=(163,175,168,255)
        return model
    return finish_architecture(kind, model) if kind in ARCHITECTURE and kind not in NEW_BUILDINGS and kind not in SHOPHOUSE_SIZES else model


def _palette(kind):
    if kind in TRUCK_SIZES:
        return truck_emitters(kind)
    if kind in SIGNAL_SIZES:
        return SIGNAL_COLORS
    if kind=='pay-station':
        return METER_EMITTERS
    if kind.startswith('parked-'):
        return ()
    if kind in CARS:
        return VEHICLE_EMITTERS
    if kind in ARCHITECTURE:
        return BUILDING_EMITTERS
    if kind in DETAILS:
        return tuple(tuple(bytes.fromhex(c[1:])) for c in DETAIL_EMITTERS)
    return PROP_EMITTERS


def _wet_reflection(volume, angle, emitters):
    """Mirror the geometry about the pavement and keep just the visible emitting faces."""
    image, *_ = cast_volume(volume[::-1], angle)
    rgb = image[:, :, :3]
    luminous = np.zeros(rgb.shape[:2], bool)
    for color in emitters:
        luminous |= (rgb == color).all(2)
    luminous &= image[:, :, 3] > 0
    reflection = np.where(luminous[:, :, None], rgb, 0).astype(np.uint8)
    rows = np.arange(len(reflection))
    # Broken horizontal streaks suggest wet joints and shallow surface ripples.
    ripple = np.round(np.sin(rows * 1.7) + .7*np.sin(rows * .39)).astype(int)
    shifted = np.empty_like(reflection)
    for y, offset in enumerate(ripple):
        shifted[y] = np.roll(reflection[y], offset, axis=0)
    level = np.array([.34, .20, .06, .29, .12, .03, .23, .18])[rows % 8]
    result = Image.fromarray((shifted * level[:, None, None]).astype(np.uint8))
    return result, (round(image.shape[1]/2), round(image.shape[0]/2+.33*len(volume))-len(volume))


def _render_volume(volume, angle, emitters, car=False):
    rendered = project(volume, angle, emitters, car=car)
    alpha = rendered.sprite.getchannel("A")
    rgba = rendered.night.convert("RGBA")
    rgba.putalpha(alpha)
    # The approval renderer provides the exact lit surface paint and a separately
    # identifiable shadow swatch on its paper proof. Decompose those channels.
    visible = np.asarray(alpha) > 0
    paper = np.asarray(rendered.paper)
    cast_shadow = (paper != CREAM).any(2) & ~visible
    environment = np.full(paper.shape, MIDNIGHT, dtype=np.int16)
    environment[cast_shadow] = (12, 18, 32)
    emission = np.maximum(0, np.asarray(rendered.night).astype(np.int16) - environment)
    emission[visible] = 0

    # Use a tight, soft contact shadow and retain the model's silhouette in its umbra.
    dark = Image.fromarray((cast_shadow * 77).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8))
    volume_height = len(volume)
    margin = volume_height + 7
    size = (rgba.width+margin*2, rgba.height+margin*2)
    pivot = (rendered.pivot[0]+margin, rendered.pivot[1]+margin)
    body = Image.new("RGBA", size)
    body.paste(rgba, (margin,margin))
    elevation = Image.new("F", size, -1)
    elevation.paste(rendered.elevation, (margin,margin))
    shadow = Image.new("L", size)
    shadow.paste(dark, (margin,margin))
    lighting = Image.new("RGB", size)
    if emission.any():
        reflected, mirror_pivot = _wet_reflection(volume, angle, emitters)
        lighting.paste(reflected, (pivot[0]-mirror_pivot[0],pivot[1]-mirror_pivot[1]))
    additive = np.array(lighting, dtype=np.int16)
    region = additive[margin:margin+rgba.height, margin:margin+rgba.width]
    region += emission
    lighting = Image.fromarray(np.clip(additive, 0, 255).astype(np.uint8))

    # A single art pixel of clearance avoids clipping at fractional display scales.
    occupied = (np.asarray(body)[:,:,3] > 0) | (np.asarray(shadow) > 0) | (np.asarray(lighting).max(2) > 0)
    y,x = np.where(occupied)
    box = (max(0,int(x.min())-1), max(0,int(y.min())-1),
           min(size[0],int(x.max())+2), min(size[1],int(y.max())+2))
    return StreetSprite(body.crop(box), lighting.crop(box), shadow.crop(box),
                        (pivot[0]-box[0], pivot[1]-box[1]), elevation.crop(box))


@lru_cache(maxsize=None)
def _native(kind, angle):
    return _render_volume(_scene_volume(kind), angle, _palette(kind), car=kind in CARS)


def _rescale(sprite, scale):
    if scale <= 0:
        raise ValueError("Sprite scale must be positive")
    if scale == 1:
        return sprite
    w, h = sprite.body.size
    size = (max(1,round(w*scale)), max(1,round(h*scale)))
    pivot = (round(sprite.pivot[0]*size[0]/w), round(sprite.pivot[1]*size[1]/h))
    images = (sprite.body, sprite.light, sprite.shadow)
    body, light, shadow = (im.resize(size, Image.Resampling.NEAREST) for im in images)
    elevation = np.asarray(sprite.elevation.resize(size, Image.Resampling.NEAREST))
    elevation = Image.fromarray(np.where(elevation < 0, -1, elevation*scale).astype(np.float32))
    return StreetSprite(body, light, shadow, pivot, elevation)


@lru_cache(maxsize=None)
def get_sprite(kind, angle=0, scale=1.0):
    """Return cached body, light, shadow and ray-hit elevation with one shared pivot.

    Place each layer at (world_ground_x - pivot_x, world_ground_y - pivot_y).
    Source model +Y points downscreen at yaw 0 and upscreen at yaw 180.
    Elevation is a float image in scaled voxel heights, with -1 for transparent pixels.
    """
    return _rescale(_native(kind, round(angle % 360, 6)), scale)


def _resize_volume(model, factor):
    if factor <= 0:
        raise ValueError("Attachment scale must be positive")
    result = model
    for axis, length in enumerate(model.shape[:3]):
        target = max(1, round(length*factor))
        if length != target:
            src = np.floor((np.arange(target)+.5)*length/target).astype(int)
            result = np.take(result,src,axis=axis)
    return result


@lru_cache(maxsize=None)
def scene_model(kind, attachments=()):
    """Compose attached voxel solids before rendering, preserving the base ground center.

    Each attachment is (asset_name, center_x, center_y, base_z, relative_scale),
    measured in the base model's unpadded voxel coordinates; +Y is its front.
    """
    if not attachments:
        return _scene_volume(kind), _palette(kind)
    base = _scene_volume(kind)
    base_h, base_d, base_w = base.shape[:3]
    pad_x, pad_y, h = 0, 0, base_h
    items = []
    emitters = set(_palette(kind))
    for name, cx, cy, z, factor in attachments:
        model = _resize_volume(load_stack(name), factor)
        mh, md, mw = model.shape[:3]
        x, y, z = round(cx-mw/2), round(cy-md/2), round(z)
        if z < 0:
            raise ValueError("Attachment base cannot be below ground")
        pad_x = max(pad_x,-x,x+mw-base_w)
        pad_y = max(pad_y,-y,y+md-base_d)
        h = max(h, z+mh)
        emitters.update(_palette(name))
        items.append((x,y,z,model))
    unified = np.zeros((h,base_d+2*pad_y,base_w+2*pad_x,4),np.uint8)
    unified[:base_h,pad_y:pad_y+base_d,pad_x:pad_x+base_w] = base
    for x,y,z,model in items:
        mh,md,mw=model.shape[:3]
        region=unified[z:z+mh,pad_y+y:pad_y+y+md,pad_x+x:pad_x+x+mw]
        np.copyto(region,model,where=model[...,3,None]>0)
    return unified, tuple(sorted(emitters))


@lru_cache(maxsize=None)
def get_roof_sprite(kind, angle, scale, attachments):
    if not attachments:
        return get_sprite(kind, angle, scale)
    volume, emitters = scene_model(kind, attachments)
    return _rescale(_render_volume(volume, angle%360, emitters), scale)

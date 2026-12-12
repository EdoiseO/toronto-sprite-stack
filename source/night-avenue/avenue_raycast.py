"""Fast first-hit voxel projection used for the continuous avenue camera."""
import ctypes
from functools import lru_cache
import hashlib
import math
import os
from pathlib import Path
import platform
import subprocess
import tempfile

import numpy as np

from studio import SQUASH


@lru_cache(maxsize=1)
def _projector():
    source = Path(__file__).with_suffix(".cpp")
    signature = hashlib.sha256(source.read_bytes()).hexdigest()[:16]
    cache = Path(tempfile.gettempdir()) / f"night-avenue-renderer-{os.getuid()}"
    cache.mkdir(mode=0o700, exist_ok=True)
    binary = cache / f"{platform.system()}-{platform.machine()}-{signature}.so"
    if not binary.exists():
        with tempfile.TemporaryDirectory(dir=cache) as temporary:
            built = Path(temporary) / "avenue.so"
            subprocess.run(["c++", "-std=c++17", "-O3", "-ffp-contract=off",
                            "-fPIC", "-shared", str(source), "-o", str(built)], check=True)
            built.replace(binary)
    project = ctypes.CDLL(str(binary)).avenue_cast
    pointer = ctypes.c_void_p
    integer = ctypes.c_int
    number = ctypes.c_double
    project.argtypes = [pointer, integer, integer, integer, number, number,
                        number, number, number, number, integer, integer,
                        pointer, pointer, pointer]
    project.restype = None
    return project


def cast(v, deg, squash=SQUASH, *, scale=1., offset=None):
    """Return uncropped RGBA, hit face, voxel altitude and the ground-center pivot.

    Array axes are z/y/x in the input, row/column in the outputs. Empty pixels
    have alpha 0, face 2 and elevation -1. Face indexes 0, 1, 2 denote x, y, z.
    Heights are in scaled art pixels. With an explicit offset (fx,fy), the model
    is sampled around (pivot_x+fx,pivot_y+fy). Place the pivot at floor(x,y)
    and pass the fractional remainders to keep every frame on the world grid.
    The default unit-scale, offset-free projection matches the sprite proofs.
    """
    volume = np.ascontiguousarray(v, dtype=np.uint8)
    if volume.ndim != 4 or volume.shape[-1] != 4 or min(volume.shape[:3]) <= 0:
        raise ValueError("Expected a nonempty z/y/x/RGBA volume")
    if not math.isfinite(squash) or squash <= 0:
        raise ValueError("Ground squash must be finite and positive")
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("Scale must be finite and positive")
    h, d, w = volume.shape[:3]
    radius = math.hypot(w, d)
    width = math.ceil((math.ceil(radius+h*.95)+20)*scale)
    height = math.ceil((math.ceil(radius*squash+h*1.8)+28)*scale)
    center_x, baseline = width/2, height/2+h*.33*scale
    pivot = round(center_x), round(baseline)
    if offset is not None or scale != 1:
        fx, fy = offset if offset is not None else (0.,0.)
        if not math.isfinite(fx) or not math.isfinite(fy):
            raise ValueError("Offset must be finite")
        center_x, baseline = pivot[0]+fx, pivot[1]+fy
    rgba = np.zeros((height,width,4), np.uint8)
    face = np.full((height,width), 2, np.uint8)
    elevation = np.full((height,width), -1, np.float32)
    angle = math.radians(deg)
    _projector()(volume.ctypes.data, w, d, h, math.cos(angle), math.sin(angle),
                 squash, scale, center_x, baseline, width, height, rgba.ctypes.data,
                 face.ctypes.data, elevation.ctypes.data)
    return rgba, face, elevation, pivot

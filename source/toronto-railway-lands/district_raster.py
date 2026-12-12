"""C++ projection onto one shared per-pixel elevation and emission buffer."""
import ctypes as ct
from functools import lru_cache
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import tempfile

@lru_cache(None)
def library():
    source=Path(__file__).resolve().with_suffix('.cpp')
    core=source.parent.parent/'night-avenue/avenue_raycast.cpp'
    signature=hashlib.sha256(source.read_bytes()+core.read_bytes()).hexdigest()[:20]
    directory=Path(tempfile.gettempdir())/f'toronto-district-{os.getuid()}'
    directory.mkdir(mode=0o700,exist_ok=True)
    lib=directory/(platform.machine()+'-'+signature+'.so')
    if not lib.exists():
        with tempfile.TemporaryDirectory(dir=directory) as t:
            out=Path(t)/'render.so'
            subprocess.run(['c++','-O3','-std=c++17','-ffp-contract=off','-fPIC','-shared',str(source),'-o',str(out)],check=True)
            out.replace(lib)
    obj=ct.CDLL(str(lib)); P=ct.c_void_p; I=ct.c_int; D=ct.c_double
    obj.district_floor.argtypes=[P,I,I,P,P,I,I]+[D]*9
    obj.harbour_glints.argtypes=[P,I,I,P,I,I]+[D]*9+[P,I]
    obj.harbour_glints.restype=None
    obj.harbour_ripples.argtypes=obj.harbour_glints.argtypes
    obj.harbour_ripples.restype=None
    obj.street_fixtures.argtypes=[P,P,P,I,I,P,I]+[D]*6+[P]
    obj.street_fixtures.restype=None
    obj.district_sprite.argtypes=[P,P,P,P,I,I,P,I,I,I]+[D]*11+[I,I,P,I,I]+[D]*8+[I,P,I,P]
    obj.district_floor.restype=obj.district_sprite.restype=None
    return obj

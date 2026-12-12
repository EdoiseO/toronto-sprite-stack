"""Far-side traffic signals for the four-lane Night Avenue junction.

Source volumes use [z, y, x, RGBA]. The doors of the lens housings face +Y.
Ground positions and road stations use the same map coordinates as the avenue.
"""
from functools import lru_cache
import math

from buildings import Blocks
from studio import SQUASH


SIGNAL_SIZES = {"main-signal": (90,14,54), "cross-signal": (36,14,54)}
_HEAD_CENTERS = {"main-signal": (50.5,84.5), "cross-signal": (30.5,)}
_BASE_CENTER = (5.5,5.5)
_LENSES = {
    "red":   (45, "482c3c", "fb574f", "ff9880"),
    "amber": (40, "514839", "ffad39", "ffdc79"),
    "green": (35, "264640", "35d88b", "8cf9b5"),
}
SIGNAL_COLORS = frozenset(tuple(bytes.fromhex(c))
                          for _,_,core,highlight in _LENSES.values()
                          for c in (core,highlight))

# Fixture base in legacy map coordinates and clockwise model yaw. On each
# bank, the short arm and long arm have separate post foundations.
_BASES = (
    ("main-signal",96,257,0),
    ("main-signal",288,319,180),
    ("cross-signal",288,257,90),
    ("cross-signal",96,319,-90),
)


def signal_sites():
    from assemble_avenue import Site
    result=[]
    for kind,bx,by,angle in _BASES:
        w,d,_=SIGNAL_SIZES[kind]
        dx,dy=_BASE_CENTER[0]-w/2,_BASE_CENTER[1]-d/2
        a=math.radians(angle)
        x=bx-(math.cos(a)*dx-math.sin(a)*dy)
        y=by-SQUASH*(math.sin(a)*dx+math.cos(a)*dy)
        result.append(Site(kind,x,y,angle,1.))
    return result


def signal_head_points(kind,state):
    """Active lens face center(s), in local voxel coordinates before yaw."""
    if state in ("off","dark"):return ()
    z=_LENSES[state][0]
    return tuple((x,10.,z+.5) for x in _HEAD_CENTERS[kind])


def _head(m,cx,state):
    """Recess each lens in a dark cast housing under its own projecting hood."""
    # Mounting strap and stem are behind the solid backplate.
    m.box(cx-1,3,46,3,4,4,"526471")
    m.box(cx-3,5,33,7,3,15,"27323b")
    m.box(cx-2,5,32,5,3,17,"52616b")
    m.box(cx-3,7,33,7,2,15,"586265")
    m.box(cx-2,8,33,5,2,15,"263039")
    # On the back, two restrained mounting bosses read even during the orbit.
    for z in (36,44):
        m.box(cx-1,4,z,3,2,2,"485563")
    for name,(z,dim,bright,glint) in _LENSES.items():
        # Chamfer the glass disk by one voxel at each corner. The visor
        # projects forward over the top edge but keeps the lower lens exposed.
        paint=bright if name==state else dim
        m.box(cx-2,9,z,5,1,1,paint)
        m.box(cx-1,9,z-1,3,1,3,paint)
        if name==state:
            m.box(cx-1,9,z+1,2,1,1,glint)
        m.box(cx-3,8,z+2,7,3,1,"293940")
        m.box(cx-2,10,z+2,5,1,1,"46545b")
        for x in (cx-3,cx+3):
            m.box(x,8,z+1,1,3,2,"34424a")


@lru_cache(maxsize=None)
def signal_volume(kind,state):
    """One material-swapped signal fixture, where state is red/amber/green/off."""
    if state not in (*_LENSES,"off","dark"):
        raise ValueError(f"Unknown signal state {state!r}")
    w,d,h=SIGNAL_SIZES[kind]
    m=Blocks(w,d,h,124)
    # Galvanized pole, bolted plinth, access door, and capped cable cabinet.
    m.box(2,2,0,7,7,2,"666873")
    m.box(3,3,2,5,5,3,"424e5b")
    m.box(4,4,5,3,3,45,"596874")
    m.box(4,4,5,1,3,44,"778490")
    m.box(4,4,49,3,3,2,"76848b")
    m.box(2,4,7,3,3,6,"56606b")
    m.box(2,3,12,3,4,1,"7d8383")
    m.box(3,4,17,5,3,2,"657480")
    last=int(_HEAD_CENTERS[kind][-1])
    # A rising tapered truss follows the road-facing side of the pole.
    # A pair of inclined ties brace the long arm without crossing a lens.
    m.beam((5,4,42),(last-1,4,48),"657682")
    m.beam((5,4,49),(17 if kind=="cross-signal" else 30,4,46),"77838a")
    if kind=="main-signal":
        m.beam((9,4,49),(42,4,46),"4b5d6b")
    m.box(3,3,40,5,5,3,"4d5e6b")
    for center in _HEAD_CENTERS[kind]:
        _head(m,int(center),state)
    return m.volume

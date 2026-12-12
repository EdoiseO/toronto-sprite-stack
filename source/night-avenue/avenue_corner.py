"""A rounded, stepped avenue hotel. Its entrance faces local +Y."""
import numpy as np

from buildings import Blocks, rgba, vent


WIDTH, DEPTH, HEIGHT = 52, 43, 74
Y, X = np.indices((DEPTH, WIDTH))
STONE = "a39989"
SILL = "c2ac91"
BRASS = "b68f62"
ENAMEL = "315b5c"
GLASS = "416271"
NIGHT = "263b4b"


def footprint(left, right, rear, front, radius):
    """A rectangular service side and two quarter-round street corners."""
    across = np.maximum(np.maximum(left + radius - X, X - right + radius), 0)
    forward = np.maximum(Y - (front - radius), 0)
    return ((X >= left) & (X <= right) & (Y >= rear) & (Y <= front)
            & (forward**2 + across**2 <= (radius + .25)**2))


def surface(mask):
    """Four-connected perimeter includes faces at each stair-step in a curved wall."""
    return mask & ~(np.roll(mask, 1, 0) & np.roll(mask, -1, 0)
                    & np.roll(mask, 1, 1) & np.roll(mask, -1, 1))


def hotel():
    m = Blocks(WIDTH, DEPTH, HEIGHT, 461)

    def slab(mask, bottom, top, color):
        m.volume[bottom:top, mask] = rgba(color)

    # A two-step granite threshold extends beneath the porch and around the lounge.
    slab(footprint(1,50,2,41,10), 0,1,"6e7478")
    slab(footprint(2,49,2,40,10), 1,2,"ad9f8a")
    lobby = footprint(5,46,5,35,10)
    slab(lobby,2,15,ENAMEL)
    lobby_skin = surface(lobby) & (Y > 10)
    slab(lobby_skin,4,11,"e7a76a")
    for x in (8,14,36,42):
        slab(lobby_skin & (X>=x) & (X<x+2),3,12,"526060")
    for y in (11,18,24):
        slab(lobby_skin & (Y==y),3,12,"48595c")
    # Deeply set paired doors, brass pulls, and individual milk-glass sconces.
    m.box(17,32,2,18,4,11,"303944")
    m.box(19,35,3,14,1,8,"795f52")
    for x in (20,27):
        m.box(x,35,4,5,1,6,"ffcb7f")
    m.box(24,36,4,1,1,3,BRASS)
    m.box(27,36,4,1,1,3,BRASS)
    for x in (16,34):
        m.box(x,35,4,2,2,8,BRASS)
        m.box(x,36,7,2,2,3,"ffe9af")
    # The cantilever sweeps in a continuous horseshoe around the two corner bays.
    canopy = footprint(1,50,5,40,12)
    canopy_edge = surface(canopy) & (Y>10)
    slab(canopy,12,16,"293b46")
    slab(canopy_edge,13,14,BRASS)
    slab(canopy,15,16,"407273")
    slab(footprint(2,49,6,39,11),16,17,"678486")

    # Guest-room bands follow the arc length of the wall. Each curved corner
    # therefore gets panes and mullions of the same width as its flat neighbors.
    tiers = ((3,48,5,36,11), (3,48,5,36,11), (3,48,5,36,11),
             (5,46,6,34,10), (8,43,7,31,8))
    for floor,(left,right,rear,front,r) in enumerate(tiers):
        z = 17 + floor*8
        form = footprint(left,right,rear,front,r)
        edge = surface(form)
        slab(form,z,z+8,STONE)
        ledge = footprint(left-1,right+1,rear-1,front+1,r+1)
        slab(ledge,z,z+1,"596a70")
        slab(ledge,z+1,z+2,SILL)
        center = (left+right)/2
        straight = (right-left)/2-r
        around = np.maximum(abs(X-center)-straight,0)
        advance = np.maximum(Y-(front-r),0)
        arc = straight + r*np.arctan2(around,advance)
        side_distance = straight + r*np.pi/2 + np.maximum(front-r-Y,0)
        distance = np.where(abs(X-center)<=straight, abs(X-center),
                            np.where(Y<front-r, side_distance, arc))
        u = np.sign(X-center)*distance
        bays = np.floor((u+4.5)/9).astype(int)
        phase = np.mod(u+4.5,9)
        street = edge & (Y>rear+3)
        slab(street,z+2,z+7,ENAMEL)
        pane = street & (phase>=1.1) & (phase<8)
        slab(pane,z+3,z+6,GLASS)
        lights=("ab815d","d8a675","e7a76a","bf916c")
        for n in range(-9,10):
            index=(n*7+floor*11+n*floor)%13
            glazing = lights[index%4] if index<6 else (NIGHT if index>8 else GLASS)
            slab(pane & (bays==n),z+3,z+6,glazing)
            if index in (2,4,7):
                slab(pane & (bays==n) & (phase>5.6),z+3,z+6,"6a685f")
        # Long jambs and darker rooms wrap to the two service sides.
        rear_skin = edge & (Y==rear)
        for ix in range(left+4,right-3,9):
            pane = rear_skin & (X>=ix) & (X<ix+5)
            slab(pane,z+2,z+6,"31414d")
            slab(pane & (X>ix),z+3,z+6,"ab815d" if (ix+floor)%4==1 else GLASS)
    roof = footprint(7,44,6,32,9)
    slab(roof,57,59,"464b60")
    slab(surface(roof),58,60,"8e9292")
    # A service riser and loading door are visible when the camera goes behind.
    m.box(12,3,2,9,3,11,"515c64")
    m.box(13,2,3,7,2,9,"394856")
    m.box(14,2,8,5,1,2,GLASS)
    m.box(11,2,12,11,4,1,"879094")
    m.box(41,3,2,2,2,38,"56666b")
    for z in (7,19,29,37):
        m.box(40,3,z,4,2,1,"8a8980")
    # An asymmetric rooftop lantern and its brass-and-jade wing crest.
    penthouse=footprint(18,38,10,27,5)
    slab(penthouse,59,66,"436265")
    slab(surface(penthouse)&(Y>12),61,64,"577882")
    slab(footprint(17,39,9,28,6),66,67,"927b65")
    slab(footprint(18,38,10,27,5),67,68,"5d6f72")
    for x,w,h in ((20,4,1),(23,4,3),(26,5,5),(31,3,3),(34,3,1)):
        m.box(x,22,67,w,4,h,"987758")
        m.box(x,25,67,w,1,h,"89d9cf")
    m.box(27,21,68,3,4,6,BRASS)
    m.box(28,24,69,1,2,4,"ffcf78")
    vent(m,10,11,59,6)
    return m.volume


MODELS = {"corner-hotel": hotel}

"""Small, independently turnable night-city props. Axes are [height, depth, width]."""
import math
import random
import numpy as np


# Three hand-selected tones for each material, from shade to light.
RAMPS = {
    "iron": ("192839", "374a59", "687782"),
    "steel": ("334755", "657b84", "9db1ad"),
    "stone": ("323e50", "586071", "85838b"),
    "soil": ("302b36", "483c41", "615047"),
    "bark": ("3b3034", "684947", "93705a"),
    "leaf": ("19313a", "345245", "647e54"),
    "leaf_lit": ("2a423e", "47634a", "819160"),
    "flower": ("6d435b", "b97584", "e6ada4"),
    "flower_lit": ("895566", "d58e94", "f5c5b4"),
    "bud": ("573749", "995d76", "c4848c"),
    "brass": ("594743", "a07952", "d7a264"),
    "amber": ("ef9856", "ffc679", "fff0bc"),
    "jade": ("204453", "356575", "64a5a3"),
    "glass": ("18394d", "356276", "698c9a"),
    "mint": ("8ab4b2", "ade2cd", "d9f5df"),
    "rust": ("683c47", "a35a60", "ce8280"),
    "tyre": ("161e2b", "303a45", "495764"),
    "plank": ("483a40", "796052", "b28a68"),
    "plank_light": ("604a46", "957454", "bb986b"),
    "flagstone": ("505462", "8d8d91", "b9b3a4"),
    "flagstone_cool": ("474f61", "818c95", "aab2b6"),
    "moss": ("273d42", "435746", "617454"),
    "moss_lit": ("3b4f44", "546a4d", "83935d"),
}
MATERIAL = {name: i for i, name in enumerate(RAMPS, start=1)}
PALETTE = np.array([[(0, 0, 0)] * 3] + [
    [tuple(bytes.fromhex(value)) for value in ramp] for ramp in RAMPS.values()
], dtype=np.uint8)
PROP_EMITTERS = tuple(tuple(bytes.fromhex(value)) for name in ("amber", "mint")
                      for value in RAMPS[name])


class Model:
    def __init__(self, width, depth, height):
        self.mat = np.zeros((height, depth, width), np.uint8)
        self.z, self.y, self.x = np.ogrid[:height, :depth, :width]
        self.x, self.y, self.z = self.x + .5, self.y + .5, self.z + .5

    def box(self, x0, y0, z0, x1, y1, z1, material):
        self.mat[z0:z1, y0:y1, x0:x1] = MATERIAL.get(material, 0)

    def oval(self, center, radii, material):
        dx = (self.x - center[0]) / radii[0]
        dy = (self.y - center[1]) / radii[1]
        dz = (self.z - center[2]) / radii[2]
        self.mat[dx*dx + dy*dy + dz*dz <= 1] = MATERIAL[material]

    def rod(self, start, end, radius, material):
        a, b, c = np.subtract(end, start)
        xx, yy, zz = self.x-start[0], self.y-start[1], self.z-start[2]
        along = np.clip((xx*a + yy*b + zz*c) / (a*a + b*b + c*c), 0, 1)
        distance = (xx-a*along)**2 + (yy-b*along)**2 + (zz-c*along)**2
        self.mat[distance <= radius**2] = MATERIAL[material]

    def rgba(self):
        solid = self.mat != 0
        pad = np.pad(solid, 1)
        top = ~pad[2:, 1:-1, 1:-1]
        lit_side = ~pad[1:-1, 1:-1, :-2] | ~pad[1:-1, 2:, 1:-1]
        tone = np.where(top, 2, np.where(lit_side, 1, 0))
        botanical = np.isin(self.mat, [MATERIAL[k] for k in
                             ("leaf", "leaf_lit", "flower", "flower_lit", "bud")])
        if botanical.any():
            # A small tent filter gives the lobes a common surface normal at their joins.
            shape = np.pad(solid.astype(float), 2)
            for axis in range(3):
                shape = (np.roll(shape, -1, axis) + 2*shape + np.roll(shape, 1, axis))/4
            nz, ny, nx = (-a[2:-2, 2:-2, 2:-2] for a in np.gradient(shape))
            light = (.8*nz + .44*ny - .38*nx) / np.maximum(np.sqrt(nx*nx+ny*ny+nz*nz), .001)
            tone[botanical] = np.where(light[botanical]>.55, 2, np.where(light[botanical]>.02, 1, 0))
        result = np.empty((*self.mat.shape, 4), np.uint8)
        result[..., :3] = PALETTE[self.mat, tone]
        result[..., 3] = solid * 255
        return result


def _tree(blossom, seed):
    rng = random.Random(seed)
    m = Model(27, 27, 33)
    m.box(7, 8, 0, 20, 19, 2, "stone")
    m.box(8, 7, 0, 19, 20, 2, "stone")
    m.box(9, 9, 1, 18, 18, 2, "soil")
    root, fork = (13, 14, 2), (13.8, 13.3, 12)
    m.rod(root, (12.8, 13, 7.7), 1.75, "bark")
    m.rod((12.8, 13, 7.7), fork, 1.53, "bark")
    # The crown is an uneven vase: a lower, longer lateral arm, two high central
    # leaders and a ring of outward forks. Each terminal twig supports its own clump.
    arms = [(14, 8.7, 20), (70, 7.8, 22.5), (133, 8.3, 19),
            (190, 8.4, 22), (248, 7.6, 24), (306, 8.4, 21.8),
            (100, 3.5, 26.8), (268, 3.0, 28.3)]
    phase = rng.uniform(-22,22)
    foliage = []
    for i,(angle, reach, height) in enumerate(arms):
        a = math.radians(angle + phase + rng.uniform(-8,8))
        n = np.array([math.cos(a), math.sin(a)])
        tangent = np.array([-n[1], n[0]])
        center = np.array([13.5,13.5])
        # Flowering cherries spread a little lower; the green tree reaches upwards.
        crown_xy = center + n*(reach + (0.8 if blossom else -0.5))
        crown_z = height + rng.uniform(-.8,.8)
        if blossom:
            crown_z -= 3.6 if i in (0, 3) else 1.4
        junction_xy = center + n*reach*.49 + tangent*rng.uniform(-1.1,1.1)
        junction = (*junction_xy, crown_z-5)
        attach = (13.8, 13.3, 9.3+i*.61)
        m.rod(attach,junction,1.30,"bark")
        m.rod(junction,(*crown_xy,crown_z),1.05,"bark")
        foliage.append(((*crown_xy,crown_z+1.25), (3.8,3.9,3.5), i))
        for sign in (-1,1):
            tip = crown_xy + tangent*sign*rng.uniform(2.0,3.0) - n*.55
            tip_z = crown_z + rng.uniform(-1.1,.75)
            m.rod(junction,(*tip,tip_z),.86,"bark")
            foliage.append(((*tip,tip_z+1.25), (2.65,2.8,2.7), i))
    for c,r,i in foliage:
        base = ("bud" if i in (0,3) else "flower") if blossom else "leaf"
        m.oval(c,r,base)
    # Smaller, lit masses rhyme with larger lobes while leaving dark branch windows.
    for c,r,i in foliage[::3]:
        x,y,z = c
        fruit = "flower_lit" if blossom else "leaf_lit"
        m.oval((x-1.15,y+1.0,z+2.05), (2.8,2.65,2.25), fruit)
        if blossom:
            m.oval((x+1.3,y+1.7,z+1.2), (1.65,1.55,1.85), "flower")
    return m


def _lantern():
    m = Model(13, 7, 25)
    m.box(1,1,0,6,6,2,"iron")
    m.box(2,2,2,5,5,5,"iron")
    m.box(2,2,5,4,4,22,"iron")
    m.rod((3,3,18),(7,3,22),1.0,"brass")
    m.rod((3,3,22),(9,3,22.5),1.0,"iron")
    m.box(8,2,21,10,4,24,"brass")
    m.box(7,1,16,12,6,21,"amber")
    m.box(8,2,15,11,5,16,"brass")
    m.box(6,0,20,13,7,21,"iron")
    m.box(7,1,21,12,6,22,"iron")
    for x in (7,11):
        for y in (1,5):
            m.box(x,y,16,x+1,y+1,20,"brass")
    return m


def _pole():
    m = Model(16,8,28)
    m.box(6,2,0,9,5,26,"bark")
    m.box(2,2,21,14,5,23,"bark")
    for x in (2,7,12):
        m.box(x,2,23,x+2,4,26,"steel")
        m.box(x,2,24,x+2,4,25,"glass")
    m.rod((3,3,21),(7.5,3,16),.84,"iron")
    m.rod((12,3,21),(7.5,3,16),.84,"iron")
    # Galvanised junction box and a down-running conduit.
    m.box(4,4,11,8,7,16,"steel")
    m.box(6,4,3,7,6,11,"iron")
    return m


def _vending():
    m = Model(13,9,22)
    m.box(1,1,0,12,8,1,"iron")
    m.box(0,0,1,13,8,22,"jade")
    m.box(1,7,9,10,9,20,"glass")
    for z in (10,13,16):
        m.box(1,8,z,10,9,z+1,"steel")
        for x,col in zip((2,5,8),("amber","mint","rust")):
            m.box(x,8,z+1,x+1,9,z+3,col)
    m.box(1,7,19,12,9,21,"mint")
    m.box(10,7,8,13,9,13,"iron")
    m.box(11,8,11,13,9,12,"amber")
    m.box(2,7,3,10,9,6,"iron")
    m.box(2,8,5,10,9,6,"steel")
    for z in (3,5,7):
        m.box(3,0,z,10,1,z+1,"iron")
    return m


def _bike():
    m = Model(27, 9, 16)
    for cx in (5, 22):
        radius2 = (m.x-cx)**2 + (m.z-5)**2
        tyre = (m.y >= 3) & (m.y < 5) & (radius2 <= 5.1**2) & (radius2 >= 3.8**2)
        m.mat[tyre] = MATERIAL["tyre"]
        m.mat[tyre & (radius2 < 4.58**2)] = MATERIAL["steel"]
        # A single radial contact supports the hub without filling its opening.
        m.rod((cx,4,5), (cx-3,4,1.8), .89, "iron")
    for a,b in [((5,4,5),(12,4,4.8)), ((5,4,5),(10,4,10.5)),
                ((10,4,10.5),(12,4,4.8)), ((12,4,4.8),(18.5,4,10.5)),
                ((10,4,10.5),(18.5,4,10.5)), ((18.5,4,10.5),(22,4,5))]:
        m.rod(a, b, .88, "rust")
    m.rod((10,4,10), (9.2,4,12.2), .84, "steel")
    m.box(6, 3, 12, 13, 6, 14, "bark")
    m.rod((18.5,4,10), (19.5,4,14), .88, "steel")
    m.box(19, 1, 13, 21, 8, 15, "steel")
    for y in (1, 7):
        m.box(17, y, 13, 20, y+1, 15, "tyre")
    return m


def _crates():
    m=Model(17,14,12)
    def crate(x,y,z,w,d,h):
        m.box(x,y,z,x+w,y+d,z+1,"plank")
        for dx in (0,w-2):
            for dy in (0,d-2):
                m.box(x+dx,y+dy,z,x+dx+2,y+dy+2,z+h,"plank_light")
        for dz in range(1,h,3):
            high = z+min(h,dz+2)
            for off in (0,d-1):
                m.box(x,y+off,z+dz,x+w,y+off+1,high,"plank")
            for off in (0,w-1):
                m.box(x+off,y,z+dz,x+off+1,y+d,high,"plank_light")
    crate(0,1,0,9,8,6)
    crate(8,4,0,9,10,6)
    crate(2,1,6,8,7,6)
    return m


def _courtyard():
    m = Model(27, 20, 7)
    # A chamfered bed with the moss slightly below the stone curb.
    m.box(1, 0, 0, 26, 20, 3, "stone")
    m.box(0, 1, 0, 27, 19, 3, "stone")
    m.box(2, 2, 2, 25, 18, 3, "moss")
    for x,y,rx,ry in [(6,7,3.7,2.4), (13,13,4.0,2.5), (20,8,4.5,2.5),
                      (19,15,3.7,1.8), (10,4,2.6,1.8), (5,15,2.7,1.9)]:
        m.oval((x, y, 2.8), (rx, ry, 1.1), "moss_lit")
    # Individual stones are flattened, bevelled octagons with a varied drift
    # across the garden. Their inset feet let the front edge catch a shadow.
    for x,y,rx,ry,angle,mat in [(5.6,13.8,3.0,2.6,.36,"flagstone"),
                                (13.4,8.8,3.3,2.7,-.26,"flagstone_cool"),
                                (21.5,5.4,3.3,2.4,.18,"flagstone")]:
        dx,dy = m.x-x, m.y-y
        u = np.abs(dx*math.cos(angle) + dy*math.sin(angle)) / rx
        v = np.abs(-dx*math.sin(angle) + dy*math.cos(angle)) / ry
        shape = np.maximum(np.maximum(u,v), (u+v)*.64)
        m.mat[(shape <= .88) & (m.z >= 2) & (m.z < 4)] = MATERIAL["stone"]
        m.mat[(shape <= 1) & (m.z >= 3) & (m.z < 5)] = MATERIAL[mat]
    for x,y in [(4,5), (17,14), (23,13)]:
        m.rod((x,y,3.1), (x-.75,y,5.2), .7, "moss_lit")
        m.rod((x+.5,y,3.1), (x+1.7,y+.7,5.4), .75, "moss")
    return m


def _balcony():
    m = Model(26, 11, 15)
    # Rear mounting shoes and triangular supporting brackets under the floor.
    for x in (3, 21):
        m.box(x, 0, 0, x+3, 2, 6, "iron")
        m.rod((x+1.5,1,1), (x+1.5,9,6), 1, "iron")
    m.box(0, 0, 5, 26, 11, 7, "iron")
    for x in range(1, 26, 4):
        m.box(x, 1, 6, min(x+3,25), 9, 7, "stone")
    for x in (0, 24):
        m.box(x, 0, 7, x+2, 2, 14, "iron")
        m.box(x, 0, 13, x+2, 11, 15, "steel")
        m.box(x, 5, 7, x+2, 6, 14, "iron")
    for x in (0, 5, 10, 15, 20, 24):
        m.box(x, 9, 7, x+2, 11, 14, "iron")
    m.box(0, 9, 13, 26, 11, 15, "steel")
    return m


def prop_model(kind, seed=0):
    """Return the complete coloured voxel solid, indexed [z, y, x, RGBA]."""
    if kind in ("tree", "blossom"):
        return _tree(kind=="blossom",seed).rgba()
    return {"bike":_bike, "lantern":_lantern, "pole":_pole, "vending":_vending,
            "crates":_crates, "courtyard":_courtyard, "balcony":_balcony}[kind]().rgba()

"""Build two clean plates and a shared minute of sparse voxel motion for the clock."""
import argparse
import gzip
import json
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageChops

import city_signals
from city_motion import Camera, Scene, SIZE, START, TOWER_X, TOWER_Y, ZOOM, bake, prepare_bake
from night_traffic import _circuits, night_motorway

FPS = 16
HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'clock' / 'data'


def density_slots():
    """Each repeated platoon has the same grades at the one-minute seam."""
    slots = {}
    for i in range(12):
        slots[26000+i] = [0, 84, 144, 209][i % 4]
    ident = 28000
    for route, (_, _, _, lap, _, fleet, _, gaps) in enumerate(_circuits()):
        per_minute = len(fleet) // (lap // 60)
        for i, gap in enumerate(gaps):
            # Preserve a few overnight leads. Followers always arrive after leads.
            seed = ((i % per_minute)*37 + route*29) % 105
            slots[ident] = seed if not gap else 112 + seed//2 + (60 if gap > 11 else 0)
            ident += 1
    ident = 31000
    for route, (*_, gaps, cars) in enumerate(city_signals._streets()[0]):
        for gap in gaps:
            slots[ident] = int(gap/7.8)*51 + route*5
            ident += 1
    return slots


def grade_map(t, actors, cam, slots):
    # The nearest road sprite owns its reflection and headlight halo as well.
    motorway = {24000+i: (slot*97 + lane*53 + side*29) % 231
                for i, (*_, side, lane, slot, stride) in enumerate(night_motorway(t, slots=True))}
    w, h = cam.size
    grades = np.zeros((h,w), np.uint8)
    dist = np.full((h,w), 255, np.uint8)
    y, x = np.ogrid[-15:16, -15:16]
    d = np.minimum(x*x+y*y, 255).astype(np.uint8)
    for _, east, south, _, _, _, role, z, ident in actors:
        if role != 'road':
            continue
        u,v = cam.at(east, south, z+1)
        u,v = int(u),int(v)
        if not (-15 < u < w+15 and -15 < v < h+15):
            continue
        x0,x1,y0,y1 = max(0,u-15),min(w,u+16),max(0,v-15),min(h,v+16)
        ds = d[y0-v+15:y1-v+15, x0-u+15:x1-u+15]
        region = np.s_[y0:y1,x0:x1]
        nearer = ds < dist[region]
        grades[region][nearer] = motorway[ident] if ident in motorway else slots[ident]
        dist[region][nearer] = ds[nearer]
    # Keep signal phases and the tower independent of traffic volume.
    for east, south, *_ in city_signals._streets()[1]:
        u,v = map(int,cam.at(east,south,6))
        grades[max(0,v-5):max(0,v+6),max(0,u-5):max(0,u+6)] = 0
    grades[190:1040,340:400] = 0
    return grades


def camera(scene):
    pose = scene.camera(START)
    return Camera(SIZE,pose.yaw,2*ZOOM,pose.squash,2*TOWER_X,2*TOWER_Y)


def plate(scene, cam, out):
    city_signals.install(scene)
    actors = scene.actors
    scene.actors = lambda t: ()
    # Bake no movable vehicles or signal lenses into the still.
    still = scene.frame(START,cam,fixed=True)
    still.save(out / ('night.png' if scene.night else 'day.png'))
    scene.actors = actors
    keep = set(scene.keys.values()) | {o[5] for o in scene.objects if o[0]=='tower'}
    scene.vol = {k:v for k,v in scene.vol.items() if k in keep}
    return still


def strongest(a, b):
    r,g,b = ImageChops.difference(a,b).split()
    return np.asarray(ImageChops.lighter(r,ImageChops.lighter(g,b)))


def motion(root, out):
    night = Scene(root/'night')
    cam = camera(night)
    base_n = plate(night, cam, out)
    day = Scene(root/'day')
    base_d = plate(day, cam, out)
    slots = density_slots()
    delta = np.zeros((SIZE[1],SIZE[0]), np.uint8)
    record = np.dtype([('pixel','<u4'),('day','u1',3),('night','u1',3)])
    with (root/'motion.gz').open('wb') as raw, gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0,compresslevel=5) as stream:
        stream.write(struct.pack('<4I',*SIZE,FPS,60*FPS))
        for i in range(60*FPS):
            t = (START+i/FPS)%60
            n = night.frame(t,cam,fixed=True)
            d = day.frame(t,cam,fixed=True)
            # Include small coloured lights but skip invisible sub-byte bloom.
            np.maximum(strongest(n,base_n),
                       strongest(d,base_d), out=delta)
            idx = np.flatnonzero(delta.ravel()>=3)
            grades = grade_map(t,night.actors(t),cam,slots).ravel()[idx]
            buf = np.empty(len(idx),record)
            buf['pixel'] = idx | (grades.astype(np.uint32)<<24)
            buf['day'] = np.asarray(d).reshape(-1,3)[idx]
            buf['night'] = np.asarray(n).reshape(-1,3)[idx]
            stream.write(struct.pack('<I',len(idx)))
            stream.write(buf.tobytes())
            if i%FPS == 0:
                print(i//FPS, 's', len(idx), 'pixels', raw.tell(), 'bytes',flush=True)


def pack_tower_height(packed, height, face):
    """The antenna exceeds the 510 m limit of the ordinary surface map.
    Tower pixels have no office zone, so use both bytes for 1/64 m units.
    """
    tower = packed[:, :, 0] == 186
    # Code 189 marks horizontal, non-emissive faces on the observation deck.
    ledge = tower & (face == 3) & (height >= 320) & (height <= 375)
    packed[ledge, 0] = 189
    units = np.rint(height[tower] * 64)
    assert np.all((units >= 0) & (units <= 65535))
    fixed = units.astype(np.uint16)
    packed[tower, 1] = fixed >> 8
    packed[tower, 2] = fixed & 255


def masks(root, out):
    import city_shadows
    from reviewed_ground import planting_mask
    from district_waterfront import WEST, NORTH
    scene = Scene(root/'night')
    cam = camera(scene)
    scene.actors = lambda t: ()
    face = np.zeros(SIZE[::-1], np.uint8)
    _, owner, _ = scene.frame(START,cam,diagnostic=True,surfaces=face)
    height = scene.surface_heights
    # Normal stored in 180 two-degree bins. Reserved material codes above 180.
    codes = np.zeros((65536,5),np.uint8)
    for key,_,_,yaw,_,_,role,_,ident,*_ in scene.objects:
        if key == 'tower':
            codes[ident] = 186
        elif key == 'stadium':
            codes[ident] = 187
        elif 'canopy' in key or 'tree' in key:
            codes[ident] = 184
        elif role in ('block','landmark') and not key.startswith('Gardiner'):
            angle = np.deg2rad(yaw + cam.yaw)
            x = yaw + (180 if np.sin(angle)<0 else 0)
            y = yaw + (270 if np.cos(angle)<0 else 90)
            codes[ident] = [0, 1+round(x/2)%180, 1+round(y/2)%180, 181, 182]
    code = codes[owner,face]
    code[owner==65000] = 185
    # Project surveyed planting and railway paths into the camera, clipped
    # against the visible voxels. Never bleach the field, tracks or asphalt.
    from PIL import ImageDraw
    from district_ground import read
    from district_waterfront import path_px
    park = planting_mask()
    rail = Image.new('L',park.size)
    brush = ImageDraw.Draw(rail)
    for path in read('ground_detail')['rails']:
        brush.line(path_px(path),fill=255,width=11)
    ground = np.zeros((*face.shape,3),np.uint8)
    atlas = np.zeros((park.height,park.width,3),np.uint8)
    atlas[:,:,0],atlas[:,:,1] = np.asarray(park),np.asarray(rail)
    assert scene.meta['ground']==[WEST,NORTH,1] and atlas.shape[:2]==scene.cut.shape
    scene.engine.district_floor(ground.ctypes.data,*cam.size,atlas.ctypes.data,scene.cut.ctypes.data,
        *park.size,WEST,NORTH,1,cam.offx,cam.offy,cam.zoom,cam.squash,cam.c,cam.s)
    code[(ground[:,:,0]>0)&(owner==0)] = 183
    code[(ground[:,:,1]>0)&(owner==0)] = 188
    # Large building groups, then smaller floor bands. Fixed in space and time.
    zone = (owner.astype(np.int32)*73 + np.floor(height/10)*17) % 256
    packed = np.stack((code,np.clip(np.rint(height/2),0,255),zone),axis=2).astype(np.uint8)
    pack_tower_height(packed, height, face)
    Image.fromarray(packed).save(out/'surface.png')
    heights = city_shadows._canopy(scene)
    Image.fromarray(np.clip(np.rint(heights/2),0,255).astype(np.uint8)).save(out/'heights.png')
    (out/'camera.json').write_text(json.dumps(dict(origin=[cam.offx,cam.offy], zoom=cam.zoom,
        rotation=[cam.c,cam.s], squash=cam.squash, atlas=[WEST,NORTH], pitch=city_shadows.PITCH))+'\n')


def neutral(root, out):
    bake(root/'neutral',night=False,reviewed=True,solar_ground=True)
    day = Scene(root/'neutral')
    day.actors = lambda t: ()
    day.frame(START,camera(day),fixed=True).save(out/'ambient.png')


def pack(source, out, parts=12):
    """Five-second gzip members. Delta pixels are relative to the clean plates."""
    day, night, ambient = [
        np.asarray(Image.open(out/(name+'.png'))).reshape(-1,3)
        for name in ('day','night','ambient')]
    with gzip.open(source,'rb') as frames:
        assert struct.unpack('<4I',frames.read(16)) == (*SIZE,FPS,FPS*60)
        for part in range(parts):
            path = out/f'part-{part:02}.gz'
            with path.open('wb') as f, gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as packet:
                for _ in range(5*FPS):
                    n, = struct.unpack('<I',frames.read(4))
                    raw = frames.read(n*10)
                    p = np.frombuffer(raw,dtype=[('index','<u4'),('day','u1',3),('night','u1',3)])
                    idx = p['index'] & 0xffffff
                    gap = np.diff(idx,prepend=0).astype('<u4')
                    # Rebase the moving day pixels on the unshadowed ground.
                    # Leave the original model paint untouched on moving bodies.
                    delta = p['day']-day[idx]
                    changed = (delta!=0).any(axis=1)
                    delta[changed] = p['day'][changed]-ambient[idx[changed]]
                    colors = np.column_stack((delta,p['night']-night[idx]))
                    # Decorrelate RGB channels, retain all eight bits.
                    colors[:,::3] -= colors[:,1::3]
                    colors[:,2::3] -= colors[:,1::3]
                    packet.write(struct.pack('<I',n))
                    packet.write(gap.view('u1').reshape(-1,4).T[:3].tobytes())
                    packet.write((p['index']>>24).astype('u1').tobytes())
                    packet.write(colors.T.tobytes())


def build(root, out):
    out.mkdir(exist_ok=True,parents=True)
    bake(root/'base',night=True,reviewed=True,legacy_street_pools=False)
    prepare_bake(root/'base',root/'night')
    bake(root/'day',night=False,reviewed=True)
    import solar_roof
    solar_roof.build(root,out)
    masks(root,out)
    neutral(root,out)
    motion(root,out)
    pack(root/"motion.gz",out)
    (out/"day.png").unlink()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=OUT)
    with TemporaryDirectory() as folder:
        build(Path(folder),parser.parse_args().output)

"""Source-based façade lighting for the fourth Toronto night edition."""
from functools import lru_cache
import math
import zlib

import numpy as np

from midnight_lighting import RESIDENTIAL, _hash

# Two towers share the Royal Bank Plaza circuit. Commerce Court West supplies
# the third bank of late-working floors. Other sites have individual tenants.
LATE_OFFICES = {'Royal Bank Plaza south / Royal Bank Plaza north', 'Commerce Court West','Scotia Plaza','Bay Adelaide West','Bay Adelaide East'}
COOL_OFFICES = {'Commerce Court West', 'TD North Tower'}


@lru_cache(maxsize=1)
def _lamp_grid():
    from round4_streets import lamps
    bins = {}
    for lamp in lamps():
        cell = (math.floor(lamp.x / 48), math.floor(lamp.y / 48))
        bins.setdefault(cell, []).append(lamp)
    return bins


def _kerb_wash(volume, unit, east, south, yaw):
    """Low masonry facing a nearby lantern receives its warm or neutral wash."""
    from round4_streets import pool_gain
    depth, width = volume.shape[1:3]
    radius = .5 * math.hypot(width, depth) * unit + 29
    minx, maxx = math.floor((east-radius)/48), math.floor((east+radius)/48)
    miny, maxy = math.floor((south-radius)/48), math.floor((south+radius)/48)
    grid = _lamp_grid()
    lights = [item for row in range(miny, maxy+1) for col in range(minx, maxx+1)
              for item in grid.get((col, row), ())]
    if not lights:
        return
    low = volume[:max(1, math.ceil(14/unit))]
    occupied = low[..., 3] > 0
    p = np.pad(occupied, 1)
    north, south_face = ~p[1:-1,:-2,1:-1], ~p[1:-1,2:,1:-1]
    west, east_face = ~p[1:-1,1:-1,:-2], ~p[1:-1,1:-1,2:]
    side = north | south_face | west | east_face
    # Mask the real roofs, even where this abbreviated height grid ends.
    roof = np.zeros_like(occupied)
    roof[:-1] = ~occupied[1:]
    roof[-1] = True if len(low)==len(volume) else volume[len(low),:,:,3]==0
    z,y,x = np.where(occupied & side & ~roof & (low[...,3]==255))
    if not len(x):
        return
    a = math.radians(yaw); c,s = math.cos(a),math.sin(a)
    lx=(x+.5-width/2)*unit; ly=(y+.5-depth/2)*unit
    wx=east+c*lx-s*ly; wy=south+s*lx+c*ly; height=(z+.5)*unit
    nx=east_face[z,y,x].astype(float)-west[z,y,x]
    ny=south_face[z,y,x].astype(float)-north[z,y,x]
    norm=np.maximum(1,np.hypot(nx,ny)); nx,ny=(c*nx-s*ny)/norm,(s*nx+c*ny)/norm
    rgb=np.zeros((len(x),3),np.float32)
    for lamp in lights:
        if lamp.base_z > 12:
            continue
        dx=lamp.x-wx; dy=lamp.y-wy
        hit=(np.abs(dx)<27)&(np.abs(dy)<27)&(dx*nx+dy*ny>0)
        if not np.any(hit):continue
        idx=np.flatnonzero(hit)
        reach=np.hypot(dx[idx],dy[idx]); zsource=lamp.height+lamp.base_z
        facing=(dx[idx]*nx[idx]+dy[idx]*ny[idx])/np.maximum(reach,.5)
        pool=np.maximum(0,1-(reach/27.)**2)**1.9
        # A shielded street light sends most of its illuminance below the head.
        spread=1/(1+(np.abs(height[idx]-(zsource-3))/6.)**2)
        fade=np.clip((14.-height[idx])/6.,0,1)
        amount=np.clip(facing,0,1)*pool*spread*fade*pool_gain(lamp.kind)
        tint=np.array((59.,58.,53.) if lamp.led else (86.,55.,27.))
        rgb[idx]=np.maximum(rgb[idx],amount[:,None]*tint)
    low[z,y,x,:3]=np.clip(low[z,y,x,:3].astype(float)+rgb,0,255).astype(np.uint8)


def _interiors(vol, prior, key, unit, east, south):
    """Keep office suites connected and concentrate long floors at three towers."""
    z,y,x=np.nonzero(prior[...,3]==254)
    if not len(z):return
    seed=zlib.crc32(key.encode())
    room=_hash(np.floor((x*unit)/9.).astype(int)+9*np.floor((y*unit)/10.).astype(int),
               np.floor(z*unit/3.9).astype(int),seed)
    level=(z//max(1,round(3.9/unit))).astype(int)
    tint=_hash(np.floor((x*unit)/13.).astype(int)+31*np.floor((y*unit)/11.).astype(int),level,seed^370127)
    rbc=key.startswith('Royal Bank Plaza')
    res=any(word in key.lower() for word in RESIDENTIAL)
    far=min(1.,math.hypot(east-235,south+220)/1250)
    if key in ('Scotia Plaza','Bay Adelaide West','Bay Adelaide East'):
        on=room < (.78 if key=='Scotia Plaza' else .60)
    elif key in LATE_OFFICES:
        # The R3 mask already follows the actual glazed storeys and mullions.
        on=np.ones(len(z),bool)
    elif res:
        on=room<.82
    else:
        # Previously every fifth site had large stretches of lit floor.
        # Select short tenant groups within those positions and retain lobbies.
        on=(room < (.56-.22*far)) | ((z*unit<8)&(room<.76))
    z,y,x=z[on],y[on],x[on]; tint=tint[on]
    if not len(z):return
    if rbc:
        palette=(255,219,143)
    elif key.startswith('Bay Adelaide'):
        palette=(187,218,233)
    elif key in COOL_OFFICES:
        palette=(228,244,239)
    elif res:
        palette=(255,205,134)
    else:
        palette=(255,232,183)
    # A suite's luminous intensity is fixed in model space throughout the orbit.
    energy=.935+.065*tint
    rgb=energy[:,None]*np.asarray(palette)
    vol[z,y,x,:3]=np.rint(rgb).astype(np.uint8)
    vol[z,y,x,3]=254


def _moonlight(vol, prior, key, unit, east, south, landmark=False):
    """Separate the roof, glass and shadow sides on the original building grid."""
    # Preserve open arcades on landmarks. Only the highest surface of a
    # column catches skylight, including low roofs between towers on a podium.
    solid = vol[...,3] > 0
    height = len(vol) - np.argmax(solid[::-1], axis=0)
    height[~solid.any(axis=0)] = 0
    p = np.pad(height, 2)
    edge = np.minimum.reduce([p[2:-2,1:-3], p[2:-2,3:-1],
                              p[1:-3,2:-2], p[3:-1,2:-2]])
    layer = np.arange(len(vol))[:,None,None]
    z,y,x = np.where(solid & (layer >= np.minimum(edge, height-1)))
    roof = z == height[y,x]-1
    rim = roof & (z > edge[y,x])

    # Sample a short stretch of wall to resolve the direction of diagonal
    # facades instead of lighting every stair in a footprint individually.
    def face(dx,dy):
        return (p[y+2+dy, x+2+dx] > z).astype(np.int8)
    nx = sum(face(-2,j)-face(2,j) for j in (-1,0,1))
    ny = sum(face(j,-2)-face(j,2) for j in (-1,0,1))
    facing = (.85*nx - .53*ny) / np.maximum(1., np.hypot(nx,ny))
    incidence = np.digitize(facing, (-.3,.38,.78)) / 3.
    sky = np.clip((z+1)*unit / 105., 0, 1)
    distance = np.clip((math.hypot(east-165,south+120)-620)/800, 0, 1)
    source = prior[z,y,x,:3].astype(float)
    # Suppress the old lamp colours on unoccupied floors. Leave the glass
    # behind them in the same blue range as its neighbours.
    source[prior[z,y,x,3]==254] = (30,39,56)
    material = np.clip((source[:,1]-32)/52., 0, 1)
    seed = zlib.crc32(key.encode())
    strength = (4 + 6*sky + 23*incidence + 16*material) * (.6 + .4*sky)
    strength[roof] = (10 + 13*sky + 23*material + rim*(4 + 15*incidence))[roof]
    # Slight shifts between slate, blue glass and violet in adjoining parcels.
    strength *= .91 + (seed % 7)*.03
    strength = 3*np.rint(strength * (1-.48*distance) / 3)
    hue = ((.62,.88,1.08),(.71,.82,1.10),(.75,.88,1.05),(.59,.82,1.13))
    ink = np.array((11,17,30)) + strength[:,None]*hue[seed % 4]
    ink[:,0] += np.clip((source[:,0] - source[:,1] + 10)*.5,0,12)
    if key.startswith('Royal Bank Plaza'):
        ink *= (1.38,1.,.69)
    vol[z,y,x,:3] = np.rint(ink).astype(np.uint8)
    if landmark:
        return

    # These are the dormant window cells left by midnight_lighting._windows.
    # Light a few whole bays on quieter buildings, keeping the office peaks.
    sleepers = np.all(source == (16,23,34), axis=1) & ~roof & (z*unit > 6)
    if not np.any(sleepers) or key in LATE_OFFICES:
        return
    z,y,x = z[sleepers],y[sleepers],x[sleepers]
    occupied = np.count_nonzero(prior[...,3]==254)
    home = any(s in key.lower() for s in (*RESIDENTIAL,'300 front','matrix','optima'))
    chance = (.34 if home else .17) * (1.-.8*distance) / (1.+occupied/len(z))
    suite = (x*unit//7).astype(int) + 131*(y*unit//7).astype(int)
    on = _hash(suite,z,seed ^ 19307) < chance
    tint = _hash(suite[on],z[on],seed ^ 65912)
    tones = np.array([(129,93,65),(176,123,79),(222,170,111),(183,155,127)])
    vol[z[on],y[on],x[on],:3] = tones[(tint*4).astype(int)]
    vol[z[on],y[on],x[on],3] = 254


def _beacons(vol,key,unit):
    if len(vol)*unit<160:return
    solid=vol[...,3]>0
    # One isolated red fixture on a high surveyed cap; its red core is two
    # voxels across on dense models, one cell on the coarser 4m grid.
    ys,xs=np.where(solid[-1])
    if len(xs)==0:return
    i=np.argmin((xs-xs.mean())**2+(ys-ys.mean())**2)
    y,x=ys[i],xs[i]
    vol[-1,y,x]=(247,38,38,254)
    if unit<=2.1:
        for dy,dx in ((0,1),(1,0),(0,-1),(-1,0)):
            if 0<=y+dy<solid.shape[1] and 0<=x+dx<solid.shape[2] and solid[-1,y+dy,x+dx]:
                vol[-1,y+dy,x+dx]=(233,32,32,254)
                break


def _fixture_spill(vol,unit):
    """Accumulate the reflected light from actual occupied windows on their own façade."""
    occupied=vol[...,3]>0
    emit=vol[...,3]==254
    if not emit.any():return
    pad=np.pad(occupied,1)
    # Both source and receiving surface must face the same free space. This
    # prevents a lamp in one wing from painting a hidden wall across a corner.
    sides=(~pad[1:-1,:-2,1:-1],~pad[1:-1,2:,1:-1],
           ~pad[1:-1,1:-1,:-2],~pad[1:-1,1:-1,2:])
    shape=vol.shape[:3];rgb=vol[...,:3]
    spill=np.zeros_like(rgb,dtype=np.float32)
    along=max(1,round(4./unit));below=max(1,round(3.2/unit))
    for n,side in enumerate(sides):
        lamps=emit&side
        if not lamps.any():continue
        z,y,x=np.where(lamps); colour=rgb[z,y,x].astype(np.float32)
        for dz,da,power in ((1,0,.25),(-1,0,.38),(0,-1,.33),(0,1,.33),
                             (-below,-1,.20),(-below,1,.20),(1,-1,.16),(1,1,.16),
                             (0,-along,.16),(0,along,.16),(-2,0,.12)):
            zz=z+dz;yy=y+(da if n>=2 else 0);xx=x+(da if n<2 else 0)
            hit=(zz>=0)&(zz<shape[0])&(yy>=0)&(yy<shape[1])&(xx>=0)&(xx<shape[2])
            idx=np.flatnonzero(hit); a,b,c=zz[idx],yy[idx],xx[idx]
            show=side[a,b,c]&(vol[a,b,c,3]==255)
            idx=idx[show];a,b,c=zz[idx],yy[idx],xx[idx]
            spill[a,b,c]=np.maximum(spill[a,b,c],colour[idx]*(power*.94))
    np.add(rgb,spill,out=spill);rgb[:]=np.minimum(255,spill).astype(np.uint8)


def _roof_spill(vol):
    """Light the stadium's leading truss and separate the nested roof panels."""
    import ballpark
    from midnight_models import refine
    raw, _ = refine('stadium', ballpark.model())
    # Restrict the pass to these actual roof materials. Gaps between chords,
    # surrounding gates, the hotel and the existing field retain their shading.
    membrane = {0x8b9daa:'172234', 0x9aabb8:'202f46', 0xaebdca:'2d405c',
                0xbccbd1:'384e69', 0x8b9ca9:'1e2c43', 0xcfdae0:'24334a'}
    framing = {0x708699:'151e2e', 0x42556b:'1c2c43', 0x3d526a:'162538',
               0x80939c:'537391', 0x708790:'364f6c'}
    palette = {**membrane, **framing}
    r, g, b = raw[...,:3].astype(np.int32).transpose(3,0,1,2)
    packed = (r << 16) | (g << 8) | b
    select = np.isin(packed, list(palette)) & (vol[...,3] == 255)
    select[:24] = False
    z, y, x = np.where(select)
    # Match the roof's local axes, panel limits and rib pitch in ballpark.roof.
    a = math.radians(ballpark.ORIENTATION)
    xx = x - (raw.shape[2]-1)/2
    yy = y - (raw.shape[1]-1)/2
    u = xx*math.cos(a) - yy*math.sin(a)
    d = xx*math.sin(a) + yy*math.cos(a)

    # Keep the panel breaks in the source sprite. The rear shell slips into
    # shadow under each of the two sliding leaves.
    ink = packed[z,y,x]
    rgb = np.zeros((len(z),3), dtype=np.int16)
    for material, shade in palette.items():
        rgb[ink == material] = ballpark.rgb(shade)
    panel = np.isin(ink, list(membrane))
    leading, trailing = -28, -46
    front = d >= leading
    rgb[panel & front] += (8,10,14)
    rgb[panel & (d < trailing)] -= (7,10,14)
    # A thin lit bevel above a broken contact shadow on each overlap.
    for edge in (leading, trailing):
        rgb[panel & (d >= edge) & (d < edge+1.2)] += (18,24,30)
        rgb[panel & (d < edge) & (d > edge-2.2)] -= (12,16,20)
    rib = (u+2)%14
    rgb[panel & (d >= trailing) & (rib >= 1.1) & (rib < 2.2)] += (9,13,18)

    # Seven pairs of lamps recessed into the leading arch. Only the cores emit.
    # The housing, cap and lower chord catch their light in short steps.
    offset = abs((u+9)%18-9)
    # The partly hidden arch at d = -17 uses the same two materials.
    cap = (ink == 0xcfdae0) & (d > -9)
    fascia = (ink == 0x42556b) & (d > -9)
    steel = front & np.isin(ink,[0x80939c,0x708790])
    bank = (offset < 4) & (abs(u)<59)
    rgb[panel & (d > -11)] += (10,14,18)
    rgb[panel & (d > -14) & bank] += (9,14,18)
    rgb[cap] = (94,124,152)
    rgb[cap & bank] = (139,176,203)
    rgb[fascia & bank] = (67,112,149)
    rgb[steel & bank] += (25,38,44)
    vol[z,y,x,:3] = np.clip(rgb,0,255)
    lamp = fascia & bank & (offset < 3) & (offset > .55)
    vol[z[lamp],y[lamp],x[lamp]] = (221,242,248,254)


def grade_model(previous, key, role, unit, east, south, yaw=0.):
    """Grade the R3 source once. Registered vehicles and the zoned CN Tower retain their paint."""
    if role in ('train','road') or key=='tower':
        return previous
    vol=previous.copy()
    solid=previous[...,3]>0
    emits=previous[...,3]==254
    if not solid.any():return vol
    r,g,b=previous[...,:3].transpose(3,0,1,2).astype(np.float32)
    # A narrow reflectance band prevents pale daytime concrete from behaving
    # as an emitter. The six-value range keeps mullions visible at native size.
    value=np.clip((.26*r+.61*g+.13*b-12)/93.,0,1)
    gold=key.startswith('Royal Bank Plaza')
    base=(16,24,38) if not gold else (25,23,23)
    dark=(9,15,30) if not gold else (13,15,24)
    if role=='prop':
        base=(12,20,30);dark=(8,14,25)
    roof=solid.copy(); roof[:-1]&=~solid[1:]
    for j in range(3):
        vol[...,j]=np.rint(base[j]+value*8).astype(np.uint8)
        vol[...,j][roof]=np.rint(dark[j]+value[roof]*4).astype(np.uint8)
    vol[...,3][solid]=255
    if key.startswith('Gardiner deck '):
        # Preserve the original stripe gaps and barrier on the raised deck.
        # The lamp pools from round4_streets are applied over this paint.
        road = solid[8]
        stripe = road & (previous[8,:,:,1] > 48)
        vol[8,road,:3] = (18,25,37)
        vol[8,stripe,:3] = (49,58,67)
        vol[9,solid[9],:3] = (36,43,55)
    elif role=='block':
        _moonlight(vol,previous,key,unit,east,south)
        _interiors(vol,previous,key,unit,east,south)
        _beacons(vol,key,unit)
        _fixture_spill(vol,unit)
    else:
        if role=='landmark' and key!='stadium':
            _moonlight(vol,previous,key,unit,east,south,landmark=True)
        vol[emits]=previous[emits]
        if key=='stadium':
            # Fixtures face the open bowl, washing turf and seating inside its
            # rim. The truss lamps and panel shading are applied separately.
            z,y,x=np.indices(solid.shape,sparse=True)
            footprint=np.hypot((x+.5-solid.shape[2]/2)/1.02,y+.5-solid.shape[1]/2)
            bowl=(footprint<=68.5)&(z<=27)&solid
            vol[bowl]=previous[bowl]
            _roof_spill(vol)
        if key=='station':
            # The glazed train shed transmits platform light. Read its actual
            # emissive glass and lit stone surround as a single illuminated structure.
            _fixture_spill(vol,unit)
    if role in ('block','landmark'):
        _kerb_wash(vol,unit,east,south,yaw)
    return vol

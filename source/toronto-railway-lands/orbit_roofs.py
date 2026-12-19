"""Separate roof plates and add original miniature rooftop models for the orbit.

The outline survey sometimes repeats a complex's highest elevation on the
entire podium, even on disconnected parts beyond the core survey boundary.
Resolve those duplicate envelopes before meshing. All plans are in local metres.
No satellite imagery is used as a texture or embedded in the exported model.
"""
import numpy as np
from zlib import crc32

# Local axes follow the downtown grid (16 degrees west of north).
def local(x,y,cx,cy):
    a,b=x-cx,y-cy
    return .96126*a-.27564*b,.27564*a+.96126*b


def resolve_heights(name,h,x,y):
    """Return metres at existing occupied cells only. Never fill the street."""
    def plate(cx,cy,width,depth,clip=0):
        u,v=map(np.abs,local(x,y,cx,cy))
        return (u<width/2)&(v<depth/2)&(u+v<(width+depth)/2-clip)
    def compound(base, towers):
        limit=np.full_like(h,base)
        for shape,z in towers:
            limit[shape]=z
        return np.minimum(limit,h)
    if name.startswith('Sun Life Financial Tower'):
        # Three separate masses on a four-storey common retail base.
        return compound(20,[(plate(551,124,61,41),160),
                            (plate(600,77,32,43,5),232),
                            (plate(651,79,32,40,5),240)])
    if name.startswith('Maple Leaf Square') or name=='Survey block 448332':
        return compound(38,[(plate(527,-26,32,36,5),188),
                            (plate(511,36,35,31,5),176)])
    if name in {'First Canadian Place','Survey block 953183','City tower 953183','City tower 461031'}:
        return compound(28,[(plate(438,-689,58,56,2),296),
                            (plate(313,-650,50,65),148),
                            (plate(349,-728,40,40),50)])
    if name in {'Scotia Plaza','Survey block 461264'}:
        u,v=map(np.abs,local(x,y,610,-770))
        # The folded faces meet at a shallow V, with the older stone bank
        # and shorter wings remaining visible at the foot of the red tower.
        crown=(u<25)&(v<42)&(u+v<58)&(v<32+u*.5)
        return compound(30,[(plate(573,-727,32,63),106), (crown,280)])
    if name.startswith('Royal Bank Plaza'):
        return compound(26,[(plate(546,-462,54,54,11),118),
                            (plate(593,-420,55,69,10),182)])
    if name.startswith('Commerce Court West'):
        # Exclude the tip of the aerial from the architectural roof.
        return np.minimum(h,240)
    if name in {'Survey block 461260','Toronto Dominion Bank Tower'}:
        return compound(20,[(plate(554,-578,34,56),138),
                            (plate(487,-551,80,49),226)])
    return h


def height_grid(volume):
    filled=volume[...,3]!=0
    return ((len(volume)-filled[::-1].argmax(axis=0))*filled.any(axis=0)*2).astype(np.int16)


def prepare_block(mesh,name,day,night,x,y,unit):
    """Repaint every newly exposed wall with the district's façade shader."""
    from district_blocks import LEFT,TOP,_render,SITES,LIT
    from district_scene import tag
    from daylight_materials import day_block
    from fourth_night import grade_model
    from midnight_lighting import grade_volume
    from night_lighting import illuminate_model
    if unit!=2:
        return day,night
    h=height_grid(night)
    iy,ix=np.indices(h.shape)
    west,north=x-h.shape[1],y-h.shape[0]
    xx,yy=ix*2+west+1,iy*2+north+1
    from orbit_map import survey_heights
    from orbit_landmarks import reserve
    cap=getattr(mesh,'survey_caps',{}).get(name,h)
    new=resolve_heights(name,cap,xx,yy)
    surveyed=survey_heights(name,new,xx,yy)
    new=reserve(mesh,name,surveyed,xx,yy)
    if not new.any():
        # A replacement hall owns the entire original volume.
        day,night=np.zeros_like(day[:1]),np.zeros_like(night[:1])
    elif not np.array_equal(new,h):
        props=[p for p in SITES if p[0] in name]
        if '953183' in name or '461031' in name:
            props=[('First Canadian Place',438,-689,'porcelain')]
        if '448332' in name:
            props=[('Maple Leaf Square',520,0,'condo')]
        if '461264' in name:
            props=[('Scotia Plaza',610,-770,'porphyry')]
        raw=_render(crc32(name.encode())%100000,new//2,round((west-LEFT)/2),round((north-TOP)/2),props)
        day=tag(raw,LIT)
        night=illuminate_model(day.copy(),name,'block')
        grade_volume(night,name,'block',2,x,y)
        night=grade_model(night,name,'block',2,x,y)
        day_block(day,name,x,y,2)
    if not hasattr(mesh,'roof_grid'):
        mesh.roof_grid=np.zeros((2000,2000),np.int16)
    # 2 m global cells eliminate false edges where two owners share a roof.
    i,j=((yy+2000)//2).astype(int),((xx+2000)//2).astype(int)
    valid=(i>=0)&(j>=0)&(i<2000)&(j<2000)
    np.maximum.at(mesh.roof_grid,(i[valid],j[valid]),surveyed[valid])
    return day,night


def add_roofs(mesh,day,night,anchors):
    from orbit_export import placement
    g=mesh.roof_grid
    def insert(v,x,y,z,night_rgb=None,key=None,role=1,unit=1.,yaw=-16):
        n=v.copy()
        n[...,:3]=np.rint(v[...,:3]*[.22,.265,.34]).astype(np.uint8)
        if night_rgb is not None:
            night_rgb(n)
        mesh.voxel(v,n,placement(x,y,z,yaw,unit),role,cache=key,underside=False)
    arena(mesh,insert,anchors)
    anchors['beacons']=[[0,0,553.33]]
    def mast(x,y,z,h):
        anchors['beacons'].append([x,y,z+h])
        # Narrow white and red lattice segments with a single emissive tip.
        v=np.zeros((h,4,4,4),np.uint8)
        v[:,1:3,1:3]=[195,197,201,255]
        v[:h//3]=[112,124,137,255]
        v[np.arange(h)%10<4,1:3,1:3]=[184,59,54,255]
        v[1:h:6]=[133,142,152,255]
        v[-1,1:3,1:3]=[223,62,43,255]
        def night_lamps(n):
            n[-2:,1:3,1:3,:3]=[255,45,31]
            n[-3,1:3,1:3,:3]=[147,34,34]
        insert(v,x,y,z,night_lamps,('mast',h),role=7)
    def at(x,y):
        return int(g[int((y+2000)//2),int((x+2000)//2)])
    # Named masts sit on the surveyed plates, not in the middle of an
    # aggregate footprint. Height is the distance above the roof.
    for x,y,h in [(421,-696,44),(440,-677,59),(453,-705,40),(612,-623,23)]:
        z=at(x,y)
        if z>=230:mast(x,y,z,h)
    # The separate district study includes both canopies in orbit_southcore.
    if not mesh.district_study:
        # The ICE towers have perforated white crowns, not solid rooftop boxes.
        for x,y,w,d in [(444,64,31,35),(409,104,29,40)]:
            z=at(x,y)
            v=np.zeros((5,d,w,4),np.uint8)
            j,i=np.indices((d,w));u=i-w//2;t=j-d//2
            shell=(abs(u)/(w*.51))**3+(abs(t)/(d*.51))**3<1
            for dx,dy,r in [(-6,-10,3),(4,-9,4),(-4,0,5),(7,1,3),(-6,10,3),(3,10,4)]:
                shell&=(u-dx)**2+(t-dy)**2>r*r
            v[3:,shell]=[229,232,227,255]
            v[:3,(abs(u)==9)&(abs(t)==6)]=[105,112,124,255]
            insert(v,x,y,z,lambda n:n.__setitem__((4,shell,slice(None,3)),[81,102,128]))
    # Small rooftop structures on flat terraces, filtered by a full support
    # test so no vent, fan, bulkhead or lamp straddles a setback or street.
    j,i=np.nonzero((g>=28)&(g<300))
    rng=np.random.default_rng(11440)
    free=np.ones_like(g,dtype=bool)
    signature=getattr(mesh,'signature_roofs',None)
    count=0
    for p in rng.permutation(len(i)):
        row,col=j[p],i[p]
        if not free[row,col] or min(row,col,1999-row,1999-col)<5:continue
        x,y,z=int(col)*2-1999,int(row)*2-1999,int(g[row,col])
        if not (-940<x<1260 and -1220<y<700):continue
        if (375<x<470 and 33<y<138) or (564<x<722 and -174<y<-20):continue
        if not (g[row-3:row+4,col-3:col+4]==z).all():continue
        family=int(rng.integers(0,5))
        if family==0 and z<66:family=2
        free[row-11:row+12,col-11:col+12]=False
        # Consume the random choice first so other rooftops stay put.
        if signature is not None and signature[row-3:row+4,col-3:col+4].any():continue
        count+=1
        h=[6,3,2,2,4][family]
        v=np.zeros((h,7,10,4),np.uint8)
        v[:-1]=[118,130,139,255]
        v[-1]=[173,178,178,255]
        if family in (1,2):
            v[-1,1:6,1:9]=[62,74,88,255]
            for centre in (2,7):
                v[-1,2:5,centre-1:centre+2]=[115,127,137,255]
                v[-1,3,centre]=[41,53,69,255]
        elif family==3:
            v[-1,1:6,::2]=[75,91,108,255]
        else:
            v[1:-1,:,::3]=[80,95,105,255]
        def lit(n):
            if family==0:n[2:4,6,2:5,:3]=[214,169,98]
            if family==4:n[1:3,0,7:9,:3]=[130,174,193]
        insert(v,x,y,z,lit,('plant',family))
    print('Supported rooftop models:',count,flush=True)

def arena(mesh, insert, anchors):
    """Small extra structures on the 48 m surveyed arena roof and west plaza.

    The rink sits about ten degrees across the downtown grid. Clip each
    new roof texel to the underlying 2 m plate, leaving the office and the
    covered entrance alone. Signage uses a separate event-dependent material.
    """
    x, y, yaw = 646, -96, -26.4
    c, s = np.cos(np.deg2rad(yaw)), np.sin(np.deg2rad(yaw))

    def site(u,v):
        return x+c*u-s*v, y+s*u+c*v

    anchors['arena'] = [x,y,52]
    j,i = np.indices((92,114))
    u,v = i-56.5,j-45.5
    xx,yy = site(u,v)
    grid = mesh.roof_grid
    base = grid[((yy+2000)//2).astype(int),((xx+2000)//2).astype(int)]
    safe = base==48
    # Nested membranes step up from the original perimeter. The upper
    # surface has standing seams, a catwalk and two rows of vent housings.
    roof = np.zeros((5,*j.shape,4),np.uint8)
    for k,half in enumerate((46,36,22)):
        band = safe & (abs(v)<half) & (abs(u-3)<54-k)
        roof[k,band] = [187,193,194,255]
        roof[k,band & (i%8==1)] = [165,177,182,255]
        roof[k,band & (j%19==7)] = [174,181,183,255]
    roof[3,(abs(u)<1)&(abs(v)<22)] = [118,139,150,255]
    roof[2,(abs(u)<1)&(abs(v)>21)&(abs(v)<36)] = [140,152,159,255]
    for a in (-36,-17,17,36):
        for b in (-30,30):
            # The northeast corner is occupied by a taller office.
            plant = (abs(u-a)<5)&(abs(v-b)<3)
            if not safe[plant].all():continue
            roof[2:5,plant] = [132,143,151,255]
            roof[4,plant] = [207,211,207,255]
            roof[4,plant&(abs(v-b)<2)&(abs(u-a)<4)] = [63,79,89,255]
            roof[4,plant&(abs(v-b)<1)&(abs(abs(u-a)-2)<1)] = [151,163,165,255]
    # Two original pixel S motifs. The marks are part of the roof surface
    # so shadows, snow and occlusion affect them like the painted panels.
    def motif(dx,dy):
        radius = np.hypot(dx,dy)
        arc = (radius<11.5)&(radius>7.25)&(dx<0)&(dy<.82*dx+8.)
        wing = (dx>=0)&(dy< -7.)&(dy>=-11.5)&(dx-dy<23.)&(dx+dy<1.)
        return arc|wing
    ink = np.zeros_like(safe)
    halo = np.zeros_like(v)
    for dx in (u+22,u-28):
        radius = np.hypot(dx,v)
        ink |= motif(dx,v)|motif(-dx,-v)|(radius<5.75)
        halo += np.exp(-(radius/13.)**2)
    assert np.all(roof[2,ink,3])
    roof[2,ink] = [222,39,39,255]
    roof[:,~safe] = 0
    assert not ((roof[1:,:,:,3]>0)&(roof[:-1,:,:,3]==0)).any()
    def night(n):
        n[...,:3] = np.rint(roof[...,:3]*[.176,.209,.274]).astype(np.uint8)
        n[2,:,:,:3] += np.rint(halo[...,None]*[48,3,6]).astype(np.uint8)
        n[2,ink,:3] = [237,27,39]
        n[4,(j%3==0)&(i%5==1)&(n[4,:,:,3]>0),:3] = [171,197,211]
    insert(roof,x,y,48,night,yaw=yaw)

    # Coloured texels are LEDs. The unlit surrounds, footing and braces
    # stay independent of the scoreboard and reflect with the building.
    def sign(width, height, point, z, angle, video):
        panel = np.zeros((height,10,width,4),np.uint8)
        panel[:,8:] = [39,53,66,255]
        panel[1:-1,9,1:-1] = [200,16 if video else 80,31,255]
        panel[1:-1,:8,2::6] = [58,74,82,255]
        if video:
            panel[-1,8:,::4] = [151,161,168,255]
        insert(panel,*point,z,role=9,yaw=angle)
    sign(22,13,site(-53,2),23,yaw+90,True)
    sign(74,6,site(2,52),35,yaw,False)
    sign(63,5,site(-52,0),40,yaw+90,False)

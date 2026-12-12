"""The surveyed district, baked once and reprojected from its world coordinates."""
from dataclasses import dataclass
from functools import lru_cache
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from district_raster import library
from building_outlines import load_regions
from district_sites import Object, OUTLINE, inside, landmarks, road_traffic, vehicles
from district_streets import street_poses
from district_blocks import blocks, LIT
from district_ground import ground, props
from district_trains import train_models, train_poses, EMITTERS as TRAIN_LIGHTS
from landmark_proofs import SITES, data
from vehicles import VEHICLE_EMITTERS
import night_lighting
from rail_lighting import draw_train_pools

SIZE=(1000,1000)
FPS=30
SECONDS=60
OUTPUT=Path(__file__).resolve().parent/'district'
SLAB=17.
DEG=math.pi/180
_EDGES=np.roll(OUTLINE,-1,axis=0)-OUTLINE
_NORMALS=np.stack((-_EDGES[:,1],_EDGES[:,0]),axis=1)/np.linalg.norm(_EDGES,axis=1)[:,None]
_CONSTANT=np.sum(_NORMALS*OUTLINE,axis=1)

def border(x,y):
    return (_NORMALS[:,0]*x+_NORMALS[:,1]*y-_CONSTANT).min()

def context_inside(obj):
    # Owner-defined cut. Keep buildings whole at the fringe of the exhibition model.
    occupied=np.any(obj.volume[...,3],axis=0)
    rows,cols=np.nonzero(occupied)
    if not len(rows): return False
    rows,cols=rows[::4],cols[::4]
    a=obj.yaw*DEG; dx=(cols+.5-occupied.shape[1]/2)*obj.unit; dy=(rows+.5-occupied.shape[0]/2)*obj.unit
    xx=obj.x+math.cos(a)*dx-math.sin(a)*dy
    yy=obj.y+math.sin(a)*dx+math.cos(a)*dy
    for (nx,ny),offset in zip(_NORMALS,_CONSTANT):
        if np.min(nx*xx+ny*yy-offset)<-2: return False
    return True

def shadow_tile(obj, origin, step, target, direction=(.34,.27)):
    """Flatten the actual voxel layers along a fixed world light ray onto the atlas."""
    vol=obj.volume
    h,d,w=vol.shape[:3]
    a=obj.yaw*DEG; c,s=math.cos(a),math.sin(a)
    ex,ey=direction
    dx,dy=c*ex+s*ey,-s*ex+c*ey
    shifts=np.rint(np.stack((np.arange(h)*dx,np.arange(h)*dy),axis=1)).astype(int)
    low=shifts.min(0); high=shifts.max(0)
    ink=np.zeros((d+high[1]-low[1],w+high[0]-low[0]),np.uint8)
    stride=max(1,round(2.6/obj.unit))
    for z in sorted(set(range(0,h,stride))|{h-1}):
        ox,oy=shifts[z]-low
        window=ink[oy:oy+d,ox:ox+w]
        np.maximum(window,(vol[z,:,:,3]>0)*np.uint8(255),out=window)
    # Corners of the expanded local field projected into the north-up atlas.
    lx,ly=(low[0]-w/2)*obj.unit,(low[1]-d/2)*obj.unit
    corners=np.array([(lx,ly),(lx+ink.shape[1]*obj.unit,ly),(lx,ly+ink.shape[0]*obj.unit),
                      (lx+ink.shape[1]*obj.unit,ly+ink.shape[0]*obj.unit)])
    pts=np.column_stack((c*corners[:,0]-s*corners[:,1]+obj.x,s*corners[:,0]+c*corners[:,1]+obj.y))
    pix=(pts-origin)/step
    x0,y0=np.maximum(0,np.floor(pix.min(0)).astype(int)-1)
    x1,y1=np.minimum(target.shape[::-1],np.ceil(pix.max(0)).astype(int)+1)
    if x1<=x0 or y1<=y0:return
    tx=origin[0]+x0*step-obj.x; ty=origin[1]+y0*step-obj.y
    transform=(c*step/obj.unit,s*step/obj.unit,(c*tx+s*ty-lx)/obj.unit,
               -s*step/obj.unit,c*step/obj.unit,(-s*tx+c*ty-ly)/obj.unit)
    patch=np.asarray(Image.fromarray(ink).transform((x1-x0,y1-y0),Image.Transform.AFFINE,
                         transform,Image.Resampling.NEAREST))
    band=target[y0:y1,x0:x1]; np.maximum(band,patch,out=band)

def tag(volume, lights):
    v=np.ascontiguousarray(volume).copy()
    if lights:
        cols=np.array([tuple(bytes.fromhex(c.strip('#'))) if isinstance(c,str) else c for c in lights],np.uint32)[:,:3]
        packed=(v[...,0].astype(np.uint32)<<16)|(v[...,1].astype(np.uint32)<<8)|v[...,2]
        keys=(cols[:,0]<<16)|(cols[:,1]<<8)|cols[:,2]
        v[...,3][(v[...,3]>0)&np.isin(packed,keys)]=254
    return v

def bake(path, night=False, preview=False, reviewed=False, *, legacy_street_pools=True, solar_ground=False):
    path=Path(path);path.mkdir(parents=True,exist_ok=True)
    wide=night or reviewed
    if wide and not preview:
        ground_rgb,west,north,step=ground(extended=True)
    else:
        ground_rgb,west,north,step=ground()
    atlas=np.array(ground_rgb.convert('RGB') if hasattr(ground_rgb,'convert') else ground_rgb)
    if reviewed:
        import reviewed_ground
        reviewed_ground.prepare_ground(atlas)
    base=np.array([west,north])
    boundary=Image.new('L',(atlas.shape[1],atlas.shape[0]),255 if wide else 0)
    if not wide:
        ImageDraw.Draw(boundary).polygon([tuple(v) for v in (OUTLINE-base)/step],fill=255)
    np.save(path/'cut.npy',np.asarray(boundary))
    del ground_rgb,boundary
    objects=landmarks()
    approved={s.key:data(s)[1] for s in SITES}
    if reviewed:
        from midnight_models import refine
        for o in objects:
            o.volume,extra=refine(o.key,o.volume)
            approved[o.key]=(*approved[o.key],*extra)
    context=blocks(extended=True) if wide and not preview else blocks()
    if reviewed:
        from district_blocks import reviewed_blocks
        context=reviewed_blocks(context)
    for key,x,y,yaw,unit,v in context:
        obj=Object(key,x,y,yaw,unit,v,'block')
        if wide or (border(x,y)>0 and context_inside(obj)): objects.append(obj)
    furnishings=props(extended=True) if wide and not preview else props()
    if reviewed:furnishings=[*furnishings,*reviewed_ground.park_trees(furnishings)]
    for key,x,y,yaw,unit,v in furnishings:
        obj=Object(key,x,y,yaw,unit,v,'prop')
        margin=unit*math.hypot(*v.shape[1:3])/2
        if wide or border(x,y)>-margin:objects.append(obj)
    models={}; registry={}; held=[]; instances=[]
    def model(key,vol,emit,role,unit=1.,x=0.,y=0.):
        token=id(vol)
        if token not in models:
            ident=str(len(models))
            pixels=tag(vol,emit)
            if night: night_lighting.illuminate_model(pixels,key,role)
            if reviewed and night:
                from midnight_lighting import grade_volume
                grade_volume(pixels,key,role,unit,x,y)
            elif reviewed and role=='block':
                from daylight_materials import day_block
                day_block(pixels,key,x,y,unit)
            np.save(path/(ident+'.npy'),pixels)
            models[token]=ident
            held.append(vol)
        return models[token]
    shade=np.zeros(atlas.shape[:2],np.uint8)
    if reviewed:contact=np.zeros_like(shade)
    for idx,o in enumerate(objects,1):
        if o.role=='landmark':emit=approved[o.key]
        elif o.role=='block':emit=LIT
        else:emit=[(246,199,133),(251,214,151),(255,214,141),(249,204,135)]
        if night and o.role=='prop':
            emit=['ffd093','e6bf85','b3a68b']
        ident=model(o.key,o.volume,emit,o.role,o.unit,o.x,o.y)
        radius=o.unit*math.hypot(*o.volume.shape[1:3])/2
        instances.append((o.key,o.x,o.y,o.yaw,o.unit,ident,o.role,o.z,idx,radius,not wide and bool(border(o.x,o.y)<radius)))
        if reviewed:
            from dataclasses import replace
            if not solar_ground:
                shadow_tile(o,base,step,shade,(.30,.24) if night else (1.02,.64))
            foot=replace(o,volume=o.volume[:max(2,round(8/o.unit))])
            shadow_tile(foot,base,step,contact,(0.,0.))
        else:shadow_tile(o,base,step,shade)
    lit=np.asarray(Image.fromarray(shade).filter(ImageFilter.GaussianBlur((4 if reviewed and night else 2.1)/step)))
    if reviewed:contact=np.asarray(Image.fromarray(contact).filter(ImageFilter.GaussianBlur(6.8/step)))
    for top in range(0,len(atlas),160):
        rgb=atlas[top:top+160]; alpha=lit[top:top+160,:,None].astype(np.float32)*((.55 if reviewed else .36)/255)
        if reviewed:alpha=np.minimum(.84,alpha+contact[top:top+160,:,None]*(.49/255))
        rgb[:]=rgb*(1-alpha)+np.array([13,22,36])*alpha
    if night:
        from district_ground import road_data
        night_lighting.grade_ground(atlas)
        if legacy_street_pools:night_lighting.street_pools(atlas,base,step,road_data())
        if not preview and not reviewed:
            from district_ground import light_waterfront
            atlas=np.asarray(light_waterfront(atlas,west,north,step))
        if reviewed:
            from midnight_lighting import grade_ground
            grade_ground(atlas)
    np.save(path/'atlas.npy',atlas)
    for key,v in train_models().items():registry[key]=model(key,v,TRAIN_LIGHTS,'train')
    for key,v in vehicles().items():registry[key]=model(key,v,VEHICLE_EMITTERS,'road')
    meta={'ground':[float(west),float(north),float(step)],'objects':instances,'vehicles':registry}
    if night:meta['edition']='waterfront-night'
    if night and not legacy_street_pools:meta['legacy_street_pools']=False
    if reviewed:meta.update(edition='waterfront-night' if night else 'waterfront-day',lighting='midnight' if night else 'daylight',review_round=3)
    (path/'district.json').write_text(json.dumps(meta))
    if reviewed and night:reviewed_ground.finish_harbour(path)
    if reviewed:reviewed_ground.harbour_water(path,night)
    print('Baked',len(objects),'sites and props.',flush=True)

@dataclass
class Camera:
    size:tuple
    yaw:float
    zoom:float
    squash:float
    offx:float
    offy:float

    def __post_init__(self):
        self.c=math.cos(self.yaw*DEG); self.s=math.sin(self.yaw*DEG)

    def at(self,east,south,z=0):
        return (self.offx+self.zoom*(self.c*east-self.s*south),
                self.offy+self.zoom*(self.squash*(self.s*east+self.c*south)-z))

def tracking_camera(x,y,yaw,zoom,squash,size=SIZE,vertical=.53):
    c=math.cos(yaw*DEG); s=math.sin(yaw*DEG)
    return Camera(size,yaw,zoom,squash,size[0]/2-zoom*(c*x-s*y),
                  size[1]*vertical-zoom*squash*(s*x+c*y))

@lru_cache(maxsize=6)
def background(size):
    w,h=size; yy,xx=np.ogrid[:h,:w]
    light=np.exp(-1.35*((xx/w-.53)/.63)**2-.95*((yy/h-.47)/.63)**2)
    dark=np.array((11,19,31)); bright=np.array((37,54,69))
    return Image.fromarray((dark+(bright-dark)*light[...,None]).astype(np.uint8))

class Scene:
    def __init__(self,path, *, city_detail=True):
        path=Path(path)
        self.meta=json.loads((path/'district.json').read_text())
        self.night=self.meta.get('edition')=='waterfront-night'
        self.fullframe=self.night or self.meta.get('edition')=='waterfront-day'
        self.reflectors=np.asarray(self.meta.get('reflections',[]),dtype=np.float64)
        self.midnight=self.meta.get('lighting')=='midnight'
        self.review_round=self.meta.get('review_round',2)
        self.atlas=np.load(path/'atlas.npy',mmap_mode='r')
        self.cut=np.load(path/'cut.npy',mmap_mode='r')
        self.objects=self.meta['objects']; self.keys=self.meta['vehicles']
        ids={o[5] for o in self.objects}|set(self.keys.values())
        self.vol={key:np.load(path/(key+'.npy'),mmap_mode='r') for key in ids}
        self.source_lit=self.midnight and self.review_round>=4
        self.tower_lights=None
        self.tower_detail=None
        self.street_lamps=None
        if self.source_lit:
            from tower_lighting import TowerLights
            from tower_detail import TowerDetail
            tower=next(o for o in self.objects if o[0]=='tower')
            self.tower_lights=TowerLights(self.vol[tower[5]])
            self.tower_detail=TowerDetail(self.tower_lights)
            self.street_lamps=np.load(path/'street_lamps.npy',mmap_mode='r')
        self.building_regions=(load_regions(path,self.objects,self.vol)
                               if self.meta.get('lighting')=='daylight' and self.review_round>=3 else {})
        self.engine=library()
        self.light_dims={}
        self.braking=set()
        if self.night:
            for key,index in self.keys.items():
                if key.startswith(('go-','up-','via-')):continue
                v=self.vol[index]
                ys,xs=np.nonzero(np.any(v[...,3]>0,axis=0))
                self.light_dims[key]=((ys.max()-ys.min()+1)*.128*.50,
                                      (xs.max()-xs.min()+1)*.128*.35,
                                      .92 if v.shape[1]>48 else .70)
        self.city_detail=bool(self.source_lit and city_detail)
        if self.city_detail:
            import city_shadows, city_windows, city_signals
            # Window bays and glass are materials. Resolve their lighting only
            # once those surfaces and the fixed light sources are in place.
            self.detailed_blocks=city_windows.enhance(self)
            city_shadows.enhance(self)
            city_signals.install(self)
        elif city_detail and self.meta.get('lighting')=='daylight' and self.review_round>=3:
            # Use identical collision tests and planting positions in both editions.
            import city_parks,city_shadows
            day_canopy=city_shadows._canopy(self)
            city_parks.enhance(self,day_canopy,city_shadows.PITCH)
        if self.fullframe:return
        bounds=[(*p,-SLAB) for p in OUTLINE]
        for o in self.objects:
            if o[6]=='prop': continue
            key,x,y,yaw,unit,kind=o[:6]
            vol=self.vol[kind]; height,depth,width=vol.shape[:3]
            # Frame actual roof corners. A tower's skyline can extend beyond the
            # projection of its pivot even when the entire ground parcel is visible.
            ys,xs=np.nonzero(np.any(vol[int(height*.80):,:,:,3],axis=0))
            if not xs.size:continue
            co,si=math.cos(yaw*DEG),math.sin(yaw*DEG)
            for px in (xs.min(),xs.max()):
                for py in (ys.min(),ys.max()):
                    xx=(px+.5-width/2)*unit; yy=(py+.5-depth/2)*unit
                    bounds.append((x+co*xx-si*yy,y+si*xx+co*yy,height*unit))
        self.frame_points=np.asarray(bounds)

    def camera(self,t,size=SIZE):
        if self.fullframe:
            phase=math.tau*(t%SECONDS)/SECONDS
            yaw=157.+360*(t%SECONDS)/SECONDS-4.5*math.sin(phase)
            c,s=math.cos(yaw*DEG),math.sin(yaw*DEG)
            zoom=(.90+.055*math.sin(phase-.45))*size[0]/1000
            q=.73+.055*math.cos(phase+.4)
            x=138.+45.*math.sin(phase-.3)
            y=94.+38.*math.cos(phase+.5)
            return Camera(size,yaw,zoom,q,size[0]*.51-zoom*(c*x-s*y),
                          size[1]*(.124+.033*math.cos(phase+.5))+553.33*zoom)
        yaw=-40+360*(t/SECONDS)-4*math.sin(math.tau*t/SECONDS)
        c,s=math.cos(yaw*DEG),math.sin(yaw*DEG)
        q=.67+.035*math.sin(math.tau*t/SECONDS)
        xx,yy,zz=self.frame_points.T
        h=c*xx-s*yy; v=q*(s*xx+c*yy)-zz
        l,r=h.min(),h.max(); top,bot=v.min(),v.max()
        zoom=min((size[0]-76)/(r-l),(size[1]-74)/(bot-top))
        return Camera(size,yaw,zoom,q,size[0]/2-zoom*(l+r)/2,size[1]/2-zoom*(top+bot)/2)

    def base(self,cam):
        w,h=cam.size
        if self.fullframe:
            rgb=np.zeros((h,w,3),np.uint8)
            west,north,step=self.meta['ground'];ah,aw=self.cut.shape
            self.engine.district_floor(rgb.ctypes.data,w,h,self.atlas.ctypes.data,self.cut.ctypes.data,
                   aw,ah,west,north,step,cam.offx,cam.offy,cam.zoom,cam.squash,cam.c,cam.s)
            if len(self.reflectors):
                ripples=self.engine.harbour_ripples if self.meta.get('review_round',2)>=3 else self.engine.harbour_glints
                ripples(rgb.ctypes.data,w,h,self.cut.ctypes.data,aw,ah,west,north,step,
                    cam.c,cam.s,cam.offx,cam.offy,cam.zoom,cam.squash,self.reflectors.ctypes.data,len(self.reflectors))
            return rgb
        pic=background(cam.size).copy()
        rim=[cam.at(*p) for p in OUTLINE]; bottom=[cam.at(*p,-SLAB) for p in OUTLINE]
        shadow=Image.new('L',cam.size); pen=ImageDraw.Draw(shadow)
        pen.polygon([(x+6*cam.zoom,y+12*cam.zoom) for x,y in bottom],fill=162)
        pic.paste((5,10,20),(0,0,w,h),shadow.filter(ImageFilter.GaussianBlur(8)))
        d=ImageDraw.Draw(pic)
        for i in range(len(rim)):
            j=(i+1)%len(rim)
            if rim[j][0]>=rim[i][0]: continue
            color=(46,61,73) if rim[j][1]>rim[i][1] else (56,69,78)
            d.polygon([rim[i],rim[j],bottom[j],bottom[i]],fill=color)
            d.line([bottom[i],bottom[j]],fill=(93,101,102),width=1)
        rgb=np.array(pic)
        west,north,step=self.meta['ground']; ah,aw=self.cut.shape
        self.engine.district_floor(rgb.ctypes.data,w,h,self.atlas.ctypes.data,self.cut.ctypes.data,
               aw,ah,west,north,step,cam.offx,cam.offy,cam.zoom,cam.squash,cam.c,cam.s)
        return rgb

    def actors(self,t):
        self.braking.clear()
        for i,(key,x,y,angle,unit) in enumerate(train_poses(t)):
            yield key,x,y,angle,unit,self.keys[key],'train',0.,20000+i
        if self.fullframe:
            from night_traffic import night_motorway,night_traffic
            for base,traffic in ((28000,night_traffic),(24000,night_motorway)):
                for i,(key,x,y,angle,unit,z,brake) in enumerate(traffic(t,brakes=True)):
                    if brake:self.braking.add(base+i)
                    yield key,x,y,angle,unit,self.keys[key],'road',z,base+i
        else:
            for i,(key,x,y,angle,unit,z) in enumerate(road_traffic(t)):
                yield key,x,y,angle,unit,self.keys[key],'road',z,24000+i
        for i,(key,x,y,angle,unit,z) in enumerate(street_poses(t)):
            yield key,x,y,angle,unit,self.keys[key],'road',z,26000+i

    def frame(self,t,cam=None,diagnostic=False,*,fixed=False,surfaces=None):
        cam=cam or self.camera(t)
        # With a locked camera the opaque city and its depth buffer can be shared
        # across the film. Draw the tower and vehicles afresh at every clock tick.
        w,h=cam.size
        if surfaces is not None and (surfaces.shape!=(h,w) or surfaces.dtype!=np.uint8
                or not surfaces.flags.c_contiguous or not surfaces.flags.writeable):
            raise ValueError("Expected a writable contiguous uint8 surface map matching the camera")
        freeze = fixed and self.fullframe and not diagnostic and surfaces is None
        cached = getattr(self, '_frozen', None) if freeze else None
        if cached and cached[0] == cam:
            _,base_rgb,base_glow,base_depth,ground,tower = cached
            rgb,glow,depth = base_rgb.copy(),base_glow.copy(),base_depth.copy()
        else:
            cached=None
            rgb=self.base(cam)
            glow=np.zeros_like(rgb)
            depth=np.full((h,w),-10000.,np.float32)
        owners=np.zeros((h,w),np.uint16) if diagnostic else None
        owner_ptr=owners.ctypes.data if diagnostic else None
        west,north,step=self.meta['ground']; ah,aw=self.cut.shape
        dyn=[]
        for o in self.actors(t):
            v=self.vol[o[5]]
            radius=o[4]*math.hypot(*v.shape[1:3])/2
            dist=border(o[1],o[2])
            if self.fullframe or dist>=-radius:dyn.append((*o,radius,not self.fullframe and dist<radius))
        if freeze:
            if cached is None:
                ground=rgb.copy()
                tower=next(o for o in self.objects if o[0]=='tower')
                scenery=[o for o in self.objects if o[0]!='tower']
            else:
                scenery=[]
            layers=(*scenery,None,tower,*dyn)
        else:
            if self.night:
                draw_train_pools(self,rgb,cam,dyn)
            layers=(*self.objects,*dyn)
        for item in layers:
            if item is None:
                if cached is None:
                    self._frozen=(cam,rgb.copy(),glow.copy(),depth.copy(),ground,tower)
                if not self.night:continue
                floor=ground.copy()
                draw_train_pools(self,floor,cam,dyn)
                np.copyto(rgb,floor,where=(depth==-10000.)[:,:,None])
                del floor
                continue
            key,x,y,yaw,unit,index,role,z,ident,radius,clip=item
            sx,sy=cam.at(x,y,z)
            v=self.vol[index]
            if key=='tower' and self.tower_lights is not None:
                if self.tower_detail is not None:
                    refined=self.tower_detail.at(t)
                    unit*=len(v)/len(refined)
                    v=refined
                else:
                    v=self.tower_lights.at(t)
            vh,vd,vw=v.shape[:3]; scale=cam.zoom*unit
            rx=radius*cam.zoom; ry=rx*cam.squash
            if sx+rx+2<0 or sx-rx-2>=w or sy+ry+2<0 or sy-ry-vh*scale-2>=h:continue
            angle=(yaw+cam.yaw)*DEG; ca,sa=math.cos(angle),math.sin(angle)
            # Roofs reflect cool sky. West and north faces catch the last side light.
            local=yaw*DEG; lx=-.79*math.cos(local)-.62*math.sin(local); ly=.79*math.sin(local)-.62*math.cos(local)
            fx=.765+.19*max(0,lx*(1 if sa>0 else -1))
            fy=.765+.19*max(0,ly*(1 if ca>0 else -1))
            bright=.83 if role=='block' else (.90 if role=='landmark' else .96)
            mist=(.014 if role=='block' else .008) if self.night else (.07 if role=='block' else .026)
            edge=int((role=='landmark' or role=='block') and min(vw,vd)*scale>19)
            if self.midnight and edge:edge=2
            if self.midnight and self.review_round>=3:
                edge=0
                if role in ('block','landmark'):
                    # The sky-facing surface and the two vertical faces have
                    # different exposures. Geometric edges darken naturally.
                    fx=.62+.42*max(0,lx*(1 if sa>0 else -1))
                    fy=.62+.42*max(0,ly*(1 if ca>0 else -1))
                    bright=1. if role=='block' else 1.025
                    if self.source_lit and key!='tower':
                        # Distinguish adjoining façades even on the two shaded
                        # sides of a block. This operates on the dark base material.
                        fx=.86+.025*lx*(1 if sa>0 else -1)
                        fy=1.005+.025*ly*(1 if ca>0 else -1)
                        bright=1.
                        if self.city_detail and role=='block':
                            # Wall direction is already resolved by city_shadows.
                            # Only a narrow edge contrast remains at the pixel level.
                            fx,fy=.978,.912
            regions=self.building_regions.get(index)
            self.engine.district_sprite(rgb.ctypes.data,glow.ctypes.data,depth.ctypes.data,owner_ptr,
              w,h,v.ctypes.data,vw,vd,vh,ca,sa,cam.squash,scale,sx,sy,z*cam.zoom,fx,fy,bright,mist,edge,ident,
              self.cut.ctypes.data,aw,ah,west,north,step,cam.c,cam.s,cam.offx,cam.offy,cam.zoom,int(clip),
              regions.ctypes.data if regions is not None else None,
              (2 if self.night else 1) if self.review_round>=3 and not self.source_lit else 0,
              surfaces.ctypes.data if surfaces is not None else None)
        if surfaces is not None:
            self.surface_heights = np.maximum(depth,0.)/cam.zoom
        if self.night:
            night_lighting.traffic_lights(self,cam,rgb,glow,depth,dyn)
            if self.street_lamps is not None:
                self.engine.street_fixtures(rgb.ctypes.data,glow.ctypes.data,depth.ctypes.data,w,h,
                    self.street_lamps.ctypes.data,len(self.street_lamps),cam.offx,cam.offy,cam.zoom,cam.squash,cam.c,cam.s,owner_ptr)
            if self.city_detail:
                import city_signals
                city_signals.draw(self,cam,rgb,glow,depth,t)
            emission=Image.fromarray(glow)
            # A small bloom around clustered office lights. Single street lamps retain their cores.
            near=np.asarray(emission.filter(ImageFilter.GaussianBlur(1.35)))
            far=np.asarray(emission.reduce(4).filter(ImageFilter.GaussianBlur(2.7)).resize(cam.size,Image.Resampling.BILINEAR))
            near_gain,far_gain=(.69,.42) if self.midnight else (.95,.72)
            if self.source_lit:far_gain=.21
            soft=np.minimum(255, near.astype(np.uint16)*near_gain+far.astype(np.uint16)*far_gain).astype(np.uint8)
            img=Image.fromarray((rgb+(255-rgb.astype(np.uint16))*soft//255).astype(np.uint8))
            return (img,owners,dyn) if diagnostic else img
        soft=np.asarray(Image.fromarray(glow).filter(ImageFilter.GaussianBlur(2.1)))
        # Screen blend only light that survived the shared depth test.
        img=Image.fromarray((rgb+(255-rgb.astype(np.uint16))*(soft.astype(np.uint16)//2)//255).astype(np.uint8))
        return (img,owners,dyn) if diagnostic else img

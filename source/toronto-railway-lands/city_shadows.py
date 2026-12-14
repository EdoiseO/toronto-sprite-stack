"""Directional night light and occlusion from the district's real voxel heights.

The existing lamp pools, emissive windows and dark contact shadows are
retained. This pass computes the light other buildings take away from a roof,
and the blue sky visible at the top of a street canyon. Bake before animation.
"""
import math
import numpy as np

PITCH = 2.
# In east/south space, matching fourth_night._moonlight.
KEY = (.85,-.53)


def _canopy(scene):
    west,north,step=scene.meta['ground']
    rows,cols=scene.cut.shape
    top=np.zeros((int(rows*step/PITCH)+2,int(cols*step/PITCH)+2),np.float32)
    # Map each grid point back to the source, including rotated landmarks.
    for _,x,y,yaw,unit,index,role,base,_,r,_ in scene.objects:
        if role not in ('block','landmark'):continue
        v=scene.vol[index]
        nz,ny,nx=v.shape[:3]
        solid=v[...,3]>0
        peak=nz-np.argmax(solid[::-1],axis=0)
        peak[~solid.any(axis=0)]=0
        u,vv=(x-west)/PITCH,(y-north)/PITCH
        a=math.radians(yaw);c,s=math.cos(a),math.sin(a)
        i0,i1=max(0,int(u-r/PITCH)),min(top.shape[1],math.ceil(u+r/PITCH))
        j0,j1=max(0,int(vv-r/PITCH)),min(top.shape[0],math.ceil(vv+r/PITCH))
        if i0>=i1 or j0>=j1:continue
        j,i=np.ogrid[j0:j1,i0:i1]
        dx=(i+.5-u)*PITCH/unit;dy=(j+.5-vv)*PITCH/unit
        sx=np.floor(c*dx+s*dy+nx*.5).astype(int)
        sy=np.floor(c*dy-s*dx+ny*.5).astype(int)
        sel=(sx>=0)&(sy>=0)&(sx<nx)&(sy<ny)
        patch=top[j0:j1,i0:i1]
        patch[sel]=np.maximum(patch[sel],peak[sy[sel],sx[sel]]*unit+base)
    return top


def _light_field(top):
    """Highest elevation blocked toward the moon at each two-metre sample."""
    # Blocks near street level need short, regular steps to pick up roof plant,
    # terraces and parapets. Tall, distant towers can be sampled farther apart.
    h,w=top.shape
    cover=np.zeros_like(top)
    for dist in (*range(2,84,2),*range(84,216,4),*range(216,480,8),*range(480,1200,12)):
        i=round(KEY[0]*dist/PITCH)
        j=round(-KEY[1]*dist/PITCH)
        a=cover[j:,:w-i]
        np.maximum(a,top[:h-j,i:]-.48*dist,out=a)
    return cover


def _shade_pavement(scene,cover):
    # Street lamps stay bright even when the neighbouring roof cuts off the sky.
    west,north,step=scene.meta['ground']
    atlas=np.array(scene.atlas,copy=True)
    xs=(np.arange(atlas.shape[1])*step/PITCH).astype(int)
    for first in range(0,len(atlas),128):
        slab=atlas[first:first+128]
        ys=(np.arange(first,first+len(slab))*step/PITCH).astype(int)
        cast=np.clip(cover[ys[:,None],xs]*.07,0,1)
        diffuse=1.-np.clip((slab[...,0].astype(np.float32)-18.)/41.,0,1)
        amount=(.07-cast*.24)*diffuse*(scene.cut[first:first+len(slab)]==255)
        change=amount[...,None]*np.array([19.,25.,31.],np.float32)
        slab[:]=np.clip(slab.astype(np.float32)+np.rint(change),0,255)
    scene.atlas=atlas


def enhance(scene):
    top=_canopy(scene)
    cover=_light_field(top)
    _shade_pavement(scene,cover)
    import city_parks
    city_parks.enhance(scene,top,PITCH)
    shade_buildings(scene,top,cover)


def shade_buildings(scene,top,cover):
    """Shade the requested buildings against a precomputed neighbourhood."""
    west,north,_=scene.meta['ground']
    # Build the wall lighting at the original art pitch. Sky and shadows
    # are stepped in four levels. Keep the tower and stadium's own circuits.
    for key,east,south,yaw,unit,index,role,base,*_ in scene.objects:
        if role not in ('block','landmark') or key in ('tower','stadium'):continue
        volume=scene.vol[index].copy()
        nz,ny,nx=volume.shape[:3]
        solid=volume[...,3]>0
        mask=np.pad(solid,1)
        hidden=(mask[1:-1,1:-1,:-2]&mask[1:-1,1:-1,2:]&
                mask[1:-1,:-2,1:-1]&mask[1:-1,2:,1:-1]&mask[2:,1:-1,1:-1])
        k,j,i=np.where((volume[...,3]==255)&~hidden)
        if not len(k):continue
        roof=~mask[k+2,j+1,i+1]
        nx0=mask[k+1,j+1,i].astype(np.float32)-mask[k+1,j+1,i+2]
        ny0=mask[k+1,j,i+1].astype(np.float32)-mask[k+1,j+2,i+1]
        norm=np.maximum(1.,np.hypot(nx0,ny0))
        a=math.radians(yaw);c,s=math.cos(a),math.sin(a)
        dx,dy=(i+.5-nx/2)*unit,(j+.5-ny/2)*unit
        wx=(east-west+dx*c-dy*s)/PITCH
        wy=(south-north+dx*s+dy*c)/PITCH
        fx,fy=(c*nx0-s*ny0)/norm,(s*nx0+c*ny0)/norm
        # Step just past the face for wall samples to prevent self-occlusion.
        x=(wx+fx*(~roof)*(unit*.5+1)/PITCH).astype(int)
        y=(wy+fy*(~roof)*(unit*.5+1)/PITCH).astype(int)
        x=np.clip(x,32,top.shape[1]-33);y=np.clip(y,32,top.shape[0]-33)
        height=(k+1)*unit+base
        # Mix stepped shadow levels at a narrow penumbra. Distant occluders can
        # shade a roof while the bright edge of a nearer parapet stays visible.
        shadow=np.rint(4*np.clip((cover[y,x]-height+.5)/6.,0,1))*.25
        incidence=fx*KEY[0]+fy*KEY[1]
        # Estimate visible sky at four scales. Walls sample their outward
        # hemisphere, so a tower does not occlude its own wall from inside.
        occlusion=np.zeros_like(height)
        weight=np.zeros_like(height)
        for u,v in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            length=math.hypot(u,v)
            occ=np.zeros_like(height)
            for step in (2,6,14,28):
                rise=np.maximum(0.,top[y+v*step,x+u*step]-height)
                np.maximum(occ,rise/(rise+step*PITCH*length),out=occ)
            gain=np.where(roof,1.,np.maximum(0.,(u*fx+v*fy)/length))
            occlusion+=gain*occ
            weight+=gain
        shade=np.rint(8*occlusion/np.maximum(1.,weight))*.125
        # Preserve local light spill in window reveals and near street lamps.
        # The light sources themselves (alpha 254) are outside this pass.
        ink=volume[k,j,i,:3].astype(np.float32)
        underneath=mask[k+2,j+1,i+1] & (volume[np.minimum(nz-1,k+1),j,i,3]==254)
        spill=np.where(underneath,.72,np.clip((ink[:,0]-46.)/54.,0,.85))
        if role=='block':
            # Pigment plus indirect sky in shadow, direct moonlight on exposed
            # faces. Keep a blue ambient floor for the deepest recesses.
            floor=np.array([6.,10.,19.])
            facing=np.clip((incidence+.18)/1.18,0.,1.)
            direct=(1.-shadow)*np.where(roof,1.,facing)
            bottom=np.clip(1.-height/22.,0.,1.)
            attenuation=np.where(roof,.57*shadow+.44*shade,
                .13+.25*(1.-facing)+.23*shadow+.33*shade+.14*bottom)
            attenuation=np.clip(attenuation,0,.78)*(1.-spill)
            ink-=np.maximum(0.,ink-floor)*attenuation[:,None]
            ink+=direct[:,None]*np.array([7.,10.,15.])
            # A narrow strip of sky catches the exposed parapet. Keep the
            # reverse edge and the strip beneath it in the building's shade.
            glint=roof*direct*np.maximum(incidence,0)
            ink+=glint[:,None]*np.array([3.,5.,8.])
        else:
            tone=np.where(roof,(1.-shadow)*.9+.20,.35+.7*incidence-.5*shadow)-shade*1.14
            light=np.rint(tone*4)*.25*np.clip((103-ink[:,0])/68.,.1,1.)
            ink+=light[:,None]*np.array([6.,9.,14.])
        volume[k,j,i,:3]=np.clip(np.rint(ink),[6,10,19],255)
        scene.vol[index]=volume

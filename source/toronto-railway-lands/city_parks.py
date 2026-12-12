"""Trees, contact shadows and light falling through the park footpaths."""
import random
import numpy as np
from district_ground import read, _tree
from reviewed_ground import planting_mask


def enhance(scene, top, pitch):
    west,north,step=scene.meta['ground']
    allowed=np.asarray(planting_mask())
    rng=random.Random(4637)
    existing=[(o[1],o[2]) for o in scene.objects if o[0].startswith('street canopy')]
    # Keep the original stepped crowns. Moon on top, blue-green within.
    for i in range(4):
        tree=_tree(i).copy()
        if scene.night:
            select=tree[...,3]>0
            lum=tree[select,1].astype(float)
            amount=np.clip((lum-82)/62,0,1)[:,None]
            tree[select,:3]=np.array([9,17,24])+amount*([18,36,31] if i!=3 else [38,27,13])
        scene.vol['park'+str(i)]=tree
    if scene.night:
        lamps=scene.street_lamps
    else:
        from round4_streets import fixture_array, lamps as street_sources
        lamps=fixture_array(street_sources())
        scene.atlas=scene.atlas.copy()
    lamps=lamps[(lamps[:,7]==1)&(lamps[:,1]<-630)&(lamps[:,1]>-1720)&(abs(lamps[:,0])<1140),:2]
    def pool(x,y,r,shade):
        i=round((x-west)/step);j=round((y-north)/step)
        off=np.arange(-r,r+1)
        strength=np.maximum(0,1-(off[:,None]**2+off**2)/r**2)**2
        patch=scene.atlas[j-r:j+r+1,i-r:i+r+1]
        patch[:]=np.clip(np.rint(patch+strength[...,None]*shade),0,255)
    if scene.night:
        for x,y in lamps:pool(x,y,11,np.array([32,21,10]))
    coords=list(read('ground_detail')['tree'])
    rng.shuffle(coords)
    # A few small groups in mapped lawns where the tree survey ends.
    for i in range(5600):
        coords.append((rng.randint(-1140,1140),rng.randint(-1720,-630)))
    n=0
    for x,y in coords:
        if not (-1140<x<1140 and -1720<y<-630):continue
        i,j=round((x-west)/step),round((y-north)/step)
        if not allowed[j,i] or scene.cut[j,i]!=255:continue
        u,v=int((x-west)/pitch),int((y-north)/pitch)
        if np.max(top[v-2:v+3,u-2:u+3])>0:continue
        if any((x-a)**2+(y-b)**2<89 for a,b in existing):continue
        if np.any(np.sum((lamps-[x,y])**2,axis=1)<38):continue
        existing.append((x,y))
        kind=rng.randrange(4)
        unit=rng.choice((.61,.67,.75,.8))
        scene.objects.append([f'street canopy {kind}',x,y,rng.choice((0,90,180,270)),
                              unit,'park'+str(kind),'prop',0.,4000+n,12*unit,False])
        if scene.night:
            pool(x-3,y+2,7,np.array([-5,-8,-10]))
        else:
            pool(x+6,y+4,7,np.array([-14,-21,-14]))
            pool(x,y,5,np.array([-9,-14,-9]))
        n+=1
    scene.park_trees=n

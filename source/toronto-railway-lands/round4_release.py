"""Build the source-lit Toronto night and its matched native-pixel inspection images."""
import argparse
from collections import Counter
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from assemble_district import film, master_frame, share
from district_scene import Scene, bake
from reviewed_ground import finish_harbour
from round4_streets import deck_pools, fixture_array, lamps, paint_pools

ROOT=Path(__file__).resolve().parent
REVIEW=ROOT/'review'/'round4'
CROP=(240,30,700,330)


def prepare_bake(source, destination):
    """Relight complete models and their receiving surfaces before rendering any frame."""
    from fourth_night import grade_model
    source=Path(source);destination=Path(destination)
    if source.resolve()==destination.resolve():
        raise ValueError('The source-lit edition needs its own output directory.')
    meta=json.loads((source/'district.json').read_text())
    if meta.get('review_round')!=3 or meta.get('lighting')!='midnight' or meta.get('legacy_street_pools',True):
        raise ValueError('Use a reviewed night base made with legacy_street_pools=False.')
    destination.mkdir(parents=True,exist_ok=True)
    fixtures=lamps()
    meta['objects']=[o for o in meta['objects'] if o[0]!='lamp']
    handled=set()
    for key,x,y,yaw,unit,ident,role,*_ in meta['objects']:
        if ident in handled:continue
        handled.add(ident)
        src=source/(ident+'.npy');dst=destination/src.name
        if key=='tower':
            copyfile(src,dst)
            continue
        vol=grade_model(np.load(src),key,role,unit,x,y,yaw)
        if key.startswith('Gardiner deck '):deck_pools(vol,x,y,fixtures)
        np.save(dst,vol)
    for ident in set(meta['vehicles'].values())-handled:
        copyfile(source/(ident+'.npy'),destination/(ident+'.npy'))
    for name in ('atlas.npy','cut.npy'):
        copyfile(source/name,destination/name)
    atlas=np.load(destination/'atlas.npy',mmap_mode='r+')
    cut=np.load(destination/'cut.npy',mmap_mode='r')
    west,north,step=meta['ground']
    if step!=1:raise ValueError('Street illumination requires the surveyed one-metre atlas.')
    paint_pools(atlas,west,north,[q for q in fixtures if not q.base_z],cut==255)
    atlas.flush()
    meta['review_round']=4
    meta['street_counts']=dict(Counter(q.kind for q in fixtures))
    meta['mapped_street_lamps']=sum(q.mapped for q in fixtures)
    meta['led_street_lamps']=sum(q.led for q in fixtures)
    np.save(destination/'street_lamps.npy',fixture_array(fixtures))
    manifest=destination/'district.json'
    manifest.write_text(json.dumps(meta))
    # Match shoreline reflections to the actual occupied windows of this edition.
    finish_harbour(destination)
    meta=json.loads(manifest.read_text())
    water_sources=meta['reflections']
    shores=[q for q in water_sources if q[6]==2]
    for i,q in enumerate(fixtures):
        if q.base_z or q.y<180 or not (-1550<q.x<1700):continue
        ix,iy=round(q.x-west),round(q.y-north)
        if min(ix,iy)<15 or ix+15>=cut.shape[1] or iy+15>=cut.shape[0]:continue
        if not np.any(cut[iy-10:iy+11:2,ix-10:ix+11:2]==128):continue
        if any((q.x-p[0])**2+(q.y-p[1])**2<15**2 for p in shores):continue
        colour=(238,243,232) if q.led else (255,224,168)
        row=[q.x,q.y,q.height,*colour,2,(i*.61803398875)%1]
        water_sources.append(row);shores.append(row)
    manifest.write_text(json.dumps(meta))
    return destination


def write_proofs(path,output=REVIEW):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    night=master_frame(Scene(path),47)
    night.save(output/'Toronto at midnight.png')
    with Image.open(ROOT/'review'/'round3'/'Toronto in daylight.png') as daylight:
        day=daylight.convert('RGB')
    day.crop(CROP).save(output/'Skyscrapers - daylight 1x.png')
    night.crop(CROP).save(output/'Skyscrapers - midnight 1x.png')
    comparison=Image.new('RGB',(920,332),'#19212a');draw=ImageDraw.Draw(comparison)
    font=ImageFont.load_default(size=18)
    for x,picture,label in ((0,day,'Daylight'),(460,night,'Midnight')):
        comparison.paste(picture.crop(CROP),(x,32));draw.text((x+10,5),label,font=font,fill='#eef0ec')
    comparison.save(output/'Skyscrapers - day and night.png')
    values=np.array(night.convert('L'));q=np.percentile(values,(50,90,99))
    print('47 s native luma P50, P90, P99:',q,flush=True)
    return q


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',type=Path,help='A reviewed night base with legacy_street_pools=False')
    parser.add_argument('--ready',type=Path,help='A calibrated round-four bake')
    parser.add_argument('--output',type=Path,default=REVIEW)
    parser.add_argument('--workers',type=int,default=5)
    parser.add_argument('--proofs-only',action='store_true')
    parser.add_argument('--master-only',action='store_true',help='Let a second process encode the share copy')
    a=parser.parse_args()
    with TemporaryDirectory(prefix='toronto-round4-') as work:
        root=Path(work)
        path=a.ready
        if path is None:
            source=a.base or root/'baseline'
            if a.base is None:bake(source,night=True,reviewed=True,legacy_street_pools=False)
            path=prepare_bake(source,root/'source-lit')
        if json.loads((path/'district.json').read_text()).get('review_round')!=4:parser.error('Round four requires its source-lit bake')
        write_proofs(path,a.output)
        if not a.proofs_only:
            master=a.output/'Toronto at midnight.mp4'
            film(path,a.workers,master)
            if not a.master_only:share(master,a.output/'Toronto at midnight - Discord.mp4',keyframe_interval=60)


if __name__=='__main__':main()

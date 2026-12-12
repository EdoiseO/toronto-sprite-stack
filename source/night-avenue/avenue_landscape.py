"""Ground-level tree surrounds and planted courts in the avenue's map coordinates."""
from functools import lru_cache
import math
import random

from PIL import Image, ImageDraw

from avenue_sprites import ARCHITECTURE, ASSETS, scene_model
from studio import SQUASH

WEST_COURT = (-12, 251, 109, 298)
MEWS = (-445, -230, -22, 404, 617, 836)
# Two neighboring rows have offset service yards. The short middle leg
# follows the gap between their back walls to keep the way through continuous.
MEWS_LINKS = (
    ((-445,266),(-323,266),(-323,264),(-230,264)),
    ((404,170),(499,170),(499,182),(617,182)),
)

# Centers of the actual first steps or door thresholds on the unpadded models.
DOORS = {
    'apartments': (36.5,44), 'bathhouse': (36.5,49), 'rowhouse': (44,50),
    'shop': (32.5,38), 'tankhouse': (29.5,43), 'theater': (36,47),
    'warehouse': (42.5,44), 'clock-tower': (24,41), 'market-hall': (49.5,31.5),
    'corner-hotel': (26,36), 'glass-tower': (40.5,39), 'mansion-tower': (23.5,42),
    'balcony-flats': (35.5,40.5),'bookshop':(16,36),'grocer-flats':(17,36),
}


def _door(site):
    w,d,_ = ASSETS[site.kind]['modelSizeXYZ']
    lx,ly = DOORS[site.kind]
    a = math.radians(site.angle)
    dx,dy = (lx-w/2)*site.scale,(ly-d/2)*site.scale
    return (site.x+math.cos(a)*dx-math.sin(a)*dy,
            site.y+SQUASH*(math.sin(a)*dx+math.cos(a)*dy))


def entry_y(site):
    """Map-space northing of a building's public entrance."""
    return _door(site)[1]


@lru_cache(maxsize=None)
def _occupied_rect(kind,attachments):
    volume,_ = scene_model(kind,attachments)
    depth,width = volume.shape[1:3]
    y,x = (volume[...,3]>0).any(0).nonzero()
    return (x.min()-width/2,y.min()-depth/2,x.max()+1-width/2,y.max()+1-depth/2)


def _ground_bounds(obj):
    l,t,r,b = _occupied_rect(obj.kind,obj.attachments)
    a = math.radians(obj.angle)
    c,s = math.cos(a)*obj.scale,math.sin(a)*obj.scale
    corners=[(obj.x+c*x-s*y,obj.y+SQUASH*(s*x+c*y)) for x,y in ((l,t),(l,b),(r,t),(r,b))]
    return (min(v[0] for v in corners),min(v[1] for v in corners),
            max(v[0] for v in corners),max(v[1] for v in corners))


def _passages(objects):
    """Cross only genuinely open gaps between the occupied lots of each block."""
    bounds=[_ground_bounds(obj) for obj in objects]
    bounds.append(WEST_COURT)
    for left,right in ((-445,-230),(-230,-22),(-22,114),(269,404),(404,617),(617,836)):
        occupied=sorted((t,b) for l,t,r,b in bounds if l<right and r>left)
        end=-206
        previous=-300
        for top,bottom in occupied+[(870,870)]:
            if top-end>=10:
                middle=round((end+top)/2)
                if middle-previous>=124:
                    yield left,right,middle
                    previous=middle
            end=max(end,bottom)


def _paved_access(atlas, objects, extent):
    west,north,east,south=extent
    pen=ImageDraw.Draw(atlas)

    def rect(left,top,right,bottom,color):
        if east>left and right>=west and south>top and bottom>=north:
            pen.rectangle((left-west,top-north,right-west,bottom-north), fill=color)

    # Service mews have small, dark blue setts. Down the avenue, the public
    # sidewalks use wider and lighter flags, keeping the two routes distinct.
    for cx in MEWS:
        if cx+5<west or cx-5>=east:
            continue
        rect(cx-5,north,cx+5,south,'#4b5359')
        rect(cx-4,north,cx+4,south,'#2c3643')
        for y in range((north//7)*7,south,7):
            for offset in (0,5):
                start=y+(3 if offset else 0)
                tone=('#414951','#3c4650','#3b444d')[(y//7+offset+cx)%3]
                rect(cx-4+offset,start,cx-1+offset,start+5,tone)
        for y in range(((north-9)//113)*113+9,south,113):
            rect(cx-4,y,cx-1,y+6,'#303d4b')
            for offset in (1,3,5):
                rect(cx-4,y+offset,cx-1,y+offset,'#546169')

    def walk(left,right,y,half_height,service=False):
        left,right,y=round(min(left,right)),round(max(left,right)),round(y)
        if right<west or left>=east or y+half_height<north or y-half_height>=south:
            return
        t,b=y-half_height,y+half_height
        edge,stone = ('#41494e','#3c454d') if service else ('#646164','#55565a')
        rect(left,t,right,b,edge)
        rect(left,t+1,right,b-1,stone)
        for x in range(left+5,right,9 if service else 7):
            rect(x,t+1,x,b-1,'#313b46' if service else '#42464e')
            if not service:
                rect(x+1,t+1,min(right,x+4),t+1,'#615e61')

    for left,right,y in _passages(objects):
        walk(left,right,y,2,service=True)
    for route in MEWS_LINKS:
        for (x0,y0),(x1,y1) in zip(route,route[1:]):
            if y0==y1:
                walk(x0,x1,y0,2,service=True)
            else:
                rect(x0-3,min(y0,y1)-2,x0+3,max(y0,y1)+2,'#41494e')
                rect(x0-2,min(y0,y1)-1,x0+2,max(y0,y1)+1,'#3c454d')
    for site in objects:
        if site.kind not in ARCHITECTURE or site.angle%180!=90:
            continue
        x,y=_door(site)
        west_bank=site.x<140
        primary=-18<site.x<410
        if primary:
            target=114 if west_bank else 269
        else:
            direction=1 if site.angle%360==270 else -1
            available=[cx for cx in MEWS if direction*(cx-x)>0]
            if not available:
                continue
            target=min(available, key=lambda cx:abs(cx-x))-4*direction
        if site.kind=='market-hall':
            # All four shop doors connect to the same paved terrace. A single
            # short approach crosses the planting strip.
            w=ASSETS[site.kind]['modelSizeXYZ'][0]
            reach=round((w/2-3)*site.scale*SQUASH)
            face=round(x)
            outside=face+(6 if target>x else -6)
            rect(min(face,outside),round(site.y)-reach,max(face,outside),round(site.y)+reach,'#505156')
            for row in range(round(site.y)-reach+6,round(site.y)+reach,8):
                rect(min(face,outside),row,max(face,outside),row,'#42474d')
        half_height=4 if site.kind in ('theater','clock-tower','glass-tower','market-hall') else 3
        walk(x,target,y,half_height,service=not primary)


def _court(width, height, seed, large):
    """A flush stone edge around a moss bed, with a paved entrance."""
    image = Image.new('RGBA', (width, height))
    pen = ImageDraw.Draw(image)
    rng = random.Random(seed)
    right, bottom = width-1, height-1
    corners = [(0,3),(3,0),(right-3,0),(right,3),(right,bottom-4),
               (right-4,bottom),(3,bottom),(0,bottom-3)]
    pen.polygon(corners, fill='#455054', outline='#222d39')
    pen.line([(1,3),(4,1),(right-4,1),(right-1,4)], fill='#646565')
    pen.line([(2,bottom-3),(4,bottom-1),(right-4,bottom-1)], fill='#3c4148')
    pen.polygon([(3,5),(5,3),(right-5,3),(right-3,5),(right-3,bottom-5),
                 (right-5,bottom-3),(5,bottom-3),(3,bottom-5)], fill='#2c3e3b')
    for _ in range(width*height//48):
        x,y = rng.randint(5,right-9),rng.randint(5,bottom-5)
        tone = rng.choice(('#30433d','#34453e','#37493f','#2a3838','#3d4e42'))
        span = rng.choice((1,2,3,4))
        pen.line((x,y,x+span,y),fill=tone)
        if span>2:
            pen.line((x+1,y-1,x+span-1,y-1),fill=tone)
    for x in range(9,right-5,13):
        pen.line((x,1,x,2),fill='#343d45')
        pen.line((x+4,bottom-2,x+4,bottom-1),fill='#282f37')
    for y in range(7,bottom-5,10):
        pen.point((1,y),fill='#364149')
        pen.point((right-1,y),fill='#323b43')
    if large:
        # A flush path along the south edge opens toward the sidewalk.
        top = bottom-12
        pen.rectangle((5,top,right,bottom-4), fill='#41464a')
        for row in range(2):
            y = top+row*4
            for x in range(6-row*4,right,9):
                a,b=max(5,x),min(right,x+7)
                if b>=a:
                    pen.rectangle((a,y,b,y+2),fill=rng.choice(('#535456','#585658','#5a5758')))
        pen.line((6,top-1,right-3,top-1),fill='#373e40')
    else:
        pen.line((0,bottom-7,3,bottom-7),fill='#5d5959',width=4)
        pen.line((0,bottom-5,3,bottom-5),fill='#3a4144')
    return image


def _tree_surround(site, in_court):
    # The tree model already includes its own stone collar. Fit a flat ring
    # of setts and dark soil around the existing collar to meet the paving.
    hw=max(8,round(10.0*site.scale))
    hh=max(6,round(hw*.72))
    image=Image.new('RGBA',(hw*2+1,hh*2+1))
    pen=ImageDraw.Draw(image)
    rng=random.Random(f'{site.kind}/{site.x}/{site.y}')
    w,h=2*hw,2*hh
    if not in_court:
        pen.polygon([(0,2),(2,0),(w-2,0),(w,2),(w,h-2),(w-2,h),
                     (2,h),(0,h-2)],fill='#44484b',outline='#252f39')
        pen.line([(1,2),(3,1),(w-3,1)],fill='#646163')
        pen.line([(w-1,3),(w-1,h-3)],fill='#3b4146')
        for x in range(4,w-2,5):
            pen.point((x,1),fill='#384046')
            pen.point((x+1,h-1),fill='#353a41')
    pen.rectangle((3,2,w-3,h-2),fill='#343735')
    for _ in range(hw+hh):
        x,y=rng.randint(3,w-4),rng.randint(2,h-2)
        pen.line((x,y,x+1,y),fill=rng.choice(('#45433d','#3b443c','#4b4c41')))
    if site.kind=='blossom':
        for x,y in [(3,h-4),(5,h-3),(w-5,3),(w-3,h-3),(4,3),(w-6,h-2)]:
            pen.point((x,y),fill=rng.choice(('#77616d','#9a7480','#785d67')))
    return image


def landscape_overlay(objects, extent):
    """Return transparent ground art for the given half-open world rectangle."""
    left,top,right,bottom = extent
    atlas = Image.new('RGBA',(right-left,bottom-top))
    _paved_access(atlas,objects,extent)

    def place(image,x,y):
        atlas.alpha_composite(image,(round(x)-left,round(y)-top))

    x,y,r,b = WEST_COURT
    place(_court(r-x,b-y,131,True),x,y)
    # Three sill stones connect the garden opening to the broad sidewalk flags.
    sill=Image.new('RGBA',(115-r,9),'#3d4044')
    sill_pen=ImageDraw.Draw(sill)
    for y0,shade in ((0,'#535255'),(3,'#4b4d50'),(6,'#555458')):
        sill_pen.rectangle((0,y0,sill.width-1,y0+1),fill=shade)
    place(sill,r,b-13)
    trees = [site for site in objects if site.kind in ('tree','blossom')]
    east_court = next((site for site in trees if site.kind=='blossom'
                       and 270<site.x<315 and 250<site.y<315),None)
    if east_court:
        place(_court(35,25,310,False),east_court.x-17,east_court.y-12)
    for tree in trees:
        if not (left-25<tree.x<right+25 and top-25<tree.y<bottom+25):
            continue
        in_court = tree is east_court or (x<=tree.x<r and y<=tree.y<b)
        pit=_tree_surround(tree,in_court)
        place(pit,tree.x-pit.width//2,tree.y-pit.height//2)
    return atlas

"""Original voxel traffic models for the night avenue.

Coordinates are [height, y, x], ground first, with the nose facing +y.
All variants share a pivot and a twenty-by-forty footprint.
"""

from dataclasses import dataclass

import numpy as np
from PIL import Image


@dataclass(frozen=True)
class Car:
    paint: tuple
    length: int
    half_width: float
    belt: float
    roof: float
    # Start of windshield, front and back of roof, base of rear glass.
    cabin: tuple


CARS = {
    "ivory": Car(("#e4dfc7","#b2b7ac","#7d8d93"), 39, 8, 7.4, 12.0, (11,17,24,31)),
    "taxi": Car(("#f1bf68","#cf9047","#99653d"), 39, 8, 7.8, 12.6, (10,15,25,31)),
    "coupe": Car(("#df7973","#b14f59","#783d52"), 38, 8.3, 6.8, 10.6, (12,18,22,31)),
    "wagon": Car(("#7795aa","#506581","#36465e"), 39, 8, 7.5, 12.5, (9,15,32,36)),
    "delivery": Car(("#c5d0c3","#9daea9","#6b8186"), 38, 8.8, 8.0, 14.5, (2,7,31.5,37)),
    "teal": Car(("#8dc9bd","#5fa39d","#3d757b"), 33, 7.7, 7.0, 11.6, (7,12,21,29)),
}

# Material IDs are kept until every cut and fitting is complete. Each colour
# ramp runs from the upper surface through a lit side to the side in shadow.
AIR, PAINT, GLASS, TRIM, TYRE, RIM, LAMP, TAIL, PLATE, GOLD, STRIPE, METAL = range(12)
RAMPS = {
    GLASS: ("#597789","#324b60","#213447"),
    TRIM: ("#424951","#2b343e","#1c2732"),
    TYRE: ("#3b424a","#2a303a","#1d2330"),
    RIM: ("#b8c5c7","#879aa3","#637788"),
    LAMP: ("#fff1c9","#eadba9","#c3bea1"),
    TAIL: ("#ff7b64","#e45456","#a0394d"),
    PLATE: ("#e4ddbd","#c9c5b4","#aaa9a1"),
    GOLD: ("#fff0ba","#edb459","#b77b39"),
    STRIPE: ("#88b9ac","#63948c","#477678"),
    METAL: ("#a3aaa6","#79898f","#546673"),
}
HEIGHT, LENGTH, WIDTH = 16, 40, 20
VEHICLE_EMITTERS = tuple(tuple(bytes.fromhex(color[1:])) for material in (LAMP, TAIL, GOLD)
                         for color in RAMPS[material])


def _shapes(car, kind, z, s, a, axle_distance):
    length, half = car.length, car.half_width
    front, first, last, back = car.cabin
    deck = np.interp(s,[0,3,9,length-5,length],
                     [car.belt-1.6,car.belt-.65,car.belt,car.belt-.25,car.belt-.9])
    taper = np.interp(s,[0,2,4,length-4,length-2,length],
                      [2.15,.9,0,0,.55,1.55])
    arch_top = 3.5 + np.sqrt(np.maximum(0,4.25**2-axle_distance**2)) + .9
    cap = deck + np.maximum(0,arch_top-deck) * np.clip((a-2.5)/1.45,0,1)
    rocker = np.clip((5-z)/2.3,0,1)*.8
    body = (s>=0)&(s<length)&(a<=half-taper-rocker)&(z>=2)&(z<=cap)

    roofline = np.interp(s,[front,first,last,back],
                         [car.belt-.3,car.roof,car.roof,car.belt-.15])
    crown = np.clip((a-(half-3.5))/2.5,0,1)*.72
    inset = np.interp(z,[car.belt,car.roof],[.45,1.7 if kind!='delivery' else 1])
    cabin = ((s>=front)&(s<=back)&(z>=car.belt-1.5)&(z<=roofline-crown)
             &(a<=half-inset))
    return body,cabin


def _windows(m, car, kind, body, cabin, z, s, a):
    front, first, last, back = car.cabin
    outer = np.max(np.where(cabin,a,-1),axis=2,keepdims=True)
    left = np.interp(z,[car.belt,car.roof],[front+2,first+.7])
    tail = np.interp(z,[car.belt,car.roof],[back-1.6,last-.6])
    if kind == 'delivery':
        tail = 13.5
    side = (cabin&~body&(s>=left)&(s<=tail)&(z>car.belt+.15)
            &(z<car.roof-1)&(a>=outer-1))
    m[side] = GLASS
    b_pillar = first + (last-first)*.47
    m[side & (abs(s-b_pillar)<.95)] = TRIM
    if kind == 'wagon':
        m[side & (abs(s-28)<1)] = TRIM
    highest = np.max(np.where(m!=AIR,z,-1),axis=0,keepdims=True)
    inset = car.half_width-2.5
    pane = ((s>=front+.4)&(s<=first-.6)) | ((s>=last+.45)&(s<=back-.6))
    pane &= (a<=inset)&(z>=highest-1.15)&(z>car.belt-.1)&cabin
    m[pane] = GLASS
    if kind == 'delivery':
        m[pane & (s>=last+.45) & (a<=1)] = PAINT


def _wheels(m, car, z, s, a):
    for axle in (7.0,car.length-7.0):
        radius = (s-axle)**2+(z-3.5)**2
        lip = car.half_width-3.1
        m[(radius<=4.25**2)&(a>=lip)] = AIR
        tyre = (radius<=3.6**2)&(a>=lip)&(a<car.half_width-.25)
        m[tyre] = TYRE
        face = tyre & (a>=car.half_width-2.0)
        m[face & (radius<=2.35**2)] = RIM
        m[face & (radius<.8**2)] = TRIM
        # Under the rocker panel, the hubs physically meet the axle beam.
        axle_bar = (abs(s-axle)<1.2)&(abs(z-3.5)<.65)&(a<car.half_width-2.2)
        m[axle_bar] = TRIM


def _fittings(m, car, kind, z, s, a):
    paint=m==PAINT
    near=np.min(np.where(paint,s,LENGTH+1),axis=1,keepdims=True)
    far=np.max(np.where(paint,s,-1),axis=1,keepdims=True)
    nose=paint&(s<=near+1)&(s<5)
    tail=paint&(s>=far-1)&(s>car.length-4)
    upper=np.max(np.where(paint,z,-1),axis=0,keepdims=True)
    m[nose&(z>=3)&(z<car.belt-.65)] = TRIM
    m[nose & (z>=car.belt-3.1) & (z<car.belt-.15) & (a>=3.2)] = LAMP
    # Two-pixel headlamp tops wrap over the shoulders and stay visible from above.
    m[paint&(s<2.3+.23*(a-3))&(a>=3.2)&(z>upper-2)] = LAMP
    m[paint&(s<1.7)&(a<3.2)&(z>upper-1.5)] = TRIM
    m[nose&(a<=1.5)&(z<4)] = PLATE
    m[tail&(z<4)] = TRIM
    m[tail&(z>=car.belt-2.7)&(z<car.belt-.4)&(a>=3)] = TAIL
    m[paint&(s>car.length-2.5)&(a>=4)&(z>=upper-1)&(z>car.belt-2)] = TAIL
    m[tail&(a<=1.5)&(z<car.belt-2)&(z>=3)] = PLATE
    front,first,last,_=car.cabin
    mirror=(s>=front+1)&(s<front+4)&(a>=car.half_width-1)
    m[mirror&(z>=car.belt)&(z<car.belt+1)] = TRIM
    m[mirror&(z>=car.belt+1)&(z<car.belt+2)] = PAINT
    if kind=='taxi':
        sign=(s>=18)&(s<22)&(a<=2.5)
        m[sign&(z>=car.roof-.6)&(z<=car.roof+1.7)] = GOLD
    elif kind=='wagon':
        rack=((abs(s-19)<1)|(abs(s-28)<1))&(a<=5.5)
        m[rack&(z>=car.roof-.2)&(z<=car.roof+1.1)] = METAL
    elif kind=='delivery':
        m[paint&(a>car.half_width-1.5)&(s>8)&(s<car.length-3)
          &(z>=5)&(z<7)] = STRIPE
        ribs=(abs(a-2.5)<.3)|(abs(a-4.5)<.3)
        m[paint&ribs&(s>=12)&(s<=29)&(z>car.roof-1)] = METAL
    elif kind=='coupe':
        blade=(s>car.length-4.5)&(s<car.length-2)&(a<=6.5)
        m[blade&(z>car.belt-.85)&(z<=car.belt+.6)] = PAINT
    # Handles sit beneath the sill, two lengthwise pixels each.
    handles=(abs(s-first-2)<1.1)
    if kind not in ('coupe','delivery'):
        handles|=abs(s-last+1)<1.1
    m[(m==PAINT)&handles&(a>=car.half_width-1.1)&(abs(z-car.belt+1)<.6)] = METAL


def vehicle_model(kind):
    """Return a fresh 16 × 40 × 20 RGBA volume in ground-first order."""
    car=CARS[kind]
    iz,iy,ix=np.indices((HEIGHT,LENGTH,WIDTH))
    z=iz+.5
    s=(LENGTH+car.length)/2-iy-.5
    lateral=ix+.5-WIDTH/2
    a=abs(lateral)
    nearest=np.minimum(abs(s-7),abs(s-car.length+7))
    body,cabin=_shapes(car,kind,z,s,a,nearest)
    m=np.where(body|cabin,PAINT,AIR).astype(np.uint8)
    _windows(m,car,kind,body,cabin,z,s,a)
    _wheels(m,car,z,s,a)
    _fittings(m,car,kind,z,s,a)

    padded=np.pad(m!=AIR,1)
    top=~padded[2:,1:-1,1:-1]
    lit=~padded[1:-1,1:-1,:-2] | ~padded[1:-1,2:,1:-1]
    tone=np.where(top,0,np.where(lit,1,2))
    # Broad panels keep their normal across the voxel staircase.
    front,first,last,back=car.cabin
    glass=m==GLASS
    tone[glass]=np.where(lateral[glass]<0,1,2)
    pane=glass & (a<=car.half_width-2.5)
    tone[pane]=1
    tone[pane&(s>=first-2.65)&(s<first)]=0
    tone[pane&(s>last)&(s<back)&(s>=back-2)]=2
    tone[(m==PAINT)&top&(lateral>=car.half_width-1.6)]=1
    rgba=np.zeros((*m.shape,4),dtype=np.uint8)
    for material,ramp in {**RAMPS,PAINT:car.paint}.items():
        palette=np.array([tuple(bytes.fromhex(color[1:])) for color in ramp],dtype=np.uint8)
        mask=m==material
        rgba[mask,:3]=palette[tone[mask]]
        rgba[mask,3]=255
    return rgba


def vehicle(kind):
    """Overhead check view of the same model, turned to face screen-up."""
    volume=vehicle_model(kind)[::-1]
    solid=volume[...,3]>0
    i=solid.argmax(0)
    y,x=np.indices(i.shape)
    pixels=volume[i,y,x].copy()
    pixels[~solid.any(0)]=0
    return Image.fromarray(pixels[::-1])

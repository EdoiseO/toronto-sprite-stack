"""Curb parking, roadside pay stations and parking paint in avenue-map coordinates."""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import ImageDraw

from buildings import Blocks
from vehicles import RAMPS, LAMP, TAIL, GOLD


RATE_LABEL = "$2/hour"
PARKING_HOURS = "8 AM–10 PM"
MAX_STAY = "2 hours"
OVERNIGHT_LABEL = "Free overnight"
METER_EMITTERS = tuple(tuple(bytes.fromhex(col)) for col in ('8ab4b2','ade2cd','d9f5df'))


@dataclass(frozen=True)
class Bay:
    bank: str
    left: int
    top: int
    right: int
    bottom: int

    @property
    def center(self):
        return (self.left+self.right)/2,(self.top+self.bottom)/2


# Half-open coordinates in the original art map. Each place is 21 world-voxel
# widths by 39 map rows, corresponding to just over 54 world voxels in length.
BAYS = (
    Bay('west',140,389,161,428), Bay('west',140,428,161,467),
    Bay('east',223,176,244,215), Bay('east',223,215,244,254),
)


def fixtures():
    from assemble_avenue import Site
    # The touchscreens face pedestrians, and the double-sided blades face traffic.
    return [Site('pay-station',134,429,90,.96),Site('pay-station',250,215,-90,.96)]


def parked():
    from assemble_avenue import Site
    return [Site('parked-teal',150,409,180,.90),Site('parked-coupe',234,235,0,.90)]


_P = ('1111','1001','1111','1000','1000')
_RATE = ('0100111','1110001','1100111','0110100','1100111','0100000')


@lru_cache(maxsize=1)
def meter_model():
    """A two-sided parking blade above a stainless kiosk with a sidewalk-facing UI."""
    grid=Blocks(12,8,28,0)
    box=grid.box
    # Plinth and bolted kick plate are narrower than the furnishing strip.
    box(1,1,0,10,6,1,'52616a')
    box(2,1,1,8,5,1,'728188')
    box(2,1,2,8,4,13,'3d565f')
    box(2,4,2,8,2,8,'4d6970')
    box(3,5,3,6,1,1,'62777b')
    # Enamel bezel, digital tariff, card reader, receipt slot and rain hood.
    box(1,1,8,10,5,9,'789193')
    box(2,5,9,8,1,7,'253f49')
    for row,letters in enumerate(_RATE):
        for col,ink in enumerate(letters):
            if ink=='1':
                box(2+col,6,15-row,1,1,1,'ade2cd')
    box(2,6,6,4,1,2,'263c43')
    box(3,6,7,3,1,1,'99a7a6')
    box(7,6,6,2,1,3,'354b52')
    box(8,6,8,1,1,1,'8ab4b2')
    box(2,5,4,6,1,1,'273b42')
    box(0,0,16,12,8,1,'344650')
    box(1,1,17,10,6,1,'849799')
    # The sign is rotated ninety degrees relative to the user interface. Its
    # paper-white P is upright from both approaches to the parked cars.
    box(5,3,18,2,2,3,'819298')
    box(4,0,20,4,8,8,'506675')
    box(4,0,21,4,8,6,'376375')
    for row,pixels in enumerate(_P):
        for col,ink in enumerate(pixels):
            if ink=='1':
                box(7,5-col,26-row,1,1,1,'d9f5df')
                box(4,2+col,26-row,1,1,1,'d9f5df')
    box(4,1,27,4,6,1,'91a4a5')
    # A locked service hatch on the rear.
    box(3,0,5,6,1,9,'4b6168')
    box(7,0,7,1,1,2,'879795')
    return grid.volume


@lru_cache(maxsize=2)
def parked_volume(kind):
    """The approved car body with unlit headlamp lenses and taillight reflectors."""
    from avenue_sprites import load_stack
    source={'parked-teal':'teal','parked-coupe':'coupe'}[kind]
    volume=load_stack(source).copy()
    rgb=volume[...,:3]
    original=rgb.copy()
    for material,dark in ((LAMP,('96a4a5','778b90','596e77')),
                          (TAIL,('884552','713e4a','563744')),
                          (GOLD,('ac946b','937a55','725f4d'))):
        for before,after in zip(RAMPS[material],dark):
            old_color=tuple(bytes.fromhex(before.lstrip('#')))
            rgb[np.all(original==old_color,axis=3)]=tuple(bytes.fromhex(after))
    return volume


def draw_bays(image,extent):
    """Add road paint inside the four bays on the transparent ground artwork."""
    left,top,_,_=extent
    draw=ImageDraw.Draw(image)
    # Aged concrete-white paint allows asphalt to show through its edges.
    stripe=(153,165,168,215)
    fade=(134,148,151,135)
    near_curb=(153,165,167,155)
    glyph=(156,171,173,205)
    for bay in BAYS:
        west=bay.bank=='west'
        inner=bay.right-2 if west else bay.left+1
        towards=-1 if west else 1
        curb=bay.left+2 if west else bay.right-3
        for mark in (bay.top+1,bay.bottom-2):
            dy=1 if mark==bay.top+1 else -1
            draw.line((inner-left,mark-top,inner+towards*6-left,mark-top),fill=stripe)
            draw.line((inner-left,mark-top,inner-left,mark+3*dy-top),fill=stripe)
            draw.point((inner+towards-left,mark+dy-top),fill=fade)
            draw.line((curb-left,mark-top,curb-towards*3-left,mark-top),fill=near_curb)
        # A small interrupted line delineates the travel-lane side of the bay.
        for y in (bay.top+13,bay.top+23):
            draw.line((inner-left,y-top,inner-left,y+3-top),fill=fade)
        cx,cy=bay.center
        # Render at twice the horizontal glyph scale and compensate the map's
        # vertical foreshortening; east-bank lettering faces the other way.
        for row,marks in enumerate(_P):
            for col,ink in enumerate(marks):
                if ink!='1':
                    continue
                x0=round(cx)-4+2*(col if west else 3-col)
                y0=round(cy)-4+round((row if west else 4-row)*1.6)
                draw.rectangle((x0-left,y0-top,x0+1-left,y0+1-top),fill=glyph)
    return image

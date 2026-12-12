"""Union Station and the Royal York at dusk, in local Front Street coordinates.

Volumes are uint8 [z, y, x, RGBA], ground at z=0. The station looks north (-y);
the hotel's main entrance looks south (+y). +x follows Front towards Bay.
The central 22-column portico and the hotel sign use a slightly enlarged
architectural scale so their rhythms survive a nearest-neighbour projection.

References
----------
Station block, moat, corner roofs and portico:
https://www.pc.gc.ca/apps/dfhd/page_hrs_eng.aspx?id=1984
230 m Front Street facade and 22 giant Doric columns:
https://www.toronto.ca/wp-content/uploads/2024/03/953c-G.2-Heritage-Impact-Assessment-Union-Stationreduced.pdf
Clear central atrium between the east and west Bush roofs:
https://zeidler.com/projects/union-station-train-shed-revitalization/
Hotel location and Front Street frontage:
https://www.fairmont.com/en/hotels/toronto/fairmont-royal-york/location-contact.html
Historic tower and origin opposite the railway station:
https://www.heritagetoronto.org/explore/toronto-rail-lands-history-tour/royal-york-hotel-history/
Modern hotel massing, copper roof, sign and south court, photograph on page 15:
https://www.toronto.ca/legdocs/mmis/2023/ec/bgrd/backgroundfile-239791.pdf
"""

from functools import lru_cache
from math import sin, pi
import numpy as np


STONE = 'a39787'
FACADE = 'c5ae92'
TRIM = 'e0c6a2'
UNDERSIDE = '766a69'
BRONZE = '4d4547'
LIGHT = 'f6c080'
LIGHT_LOW = 'cc966e'
LIGHT_PALE = 'f6daa0'
NEON = 'ff9d85'
GLASS = '4b5463'
STEEL = '607487'
GREEN = '456d73'
EMITTERS = tuple(tuple(bytes.fromhex(c)) for c in (LIGHT, LIGHT_LOW, LIGHT_PALE, NEON))


@lru_cache(maxsize=None)
def _rgba(code):
    return (*bytes.fromhex(code), 255)


def _box(v, x0, y0, z0, x1, y1, z1, material):
    v[z0:z1, y0:y1, x0:x1] = _rgba(material)


def _hip(v, x0, y0, x1, y1, z0, height, run, colors):
    """Stepped hipped roof, with sparse standing seams along the slope."""
    for rise in range(height):
        inset = (run * rise) // height
        a, b, c, d = x0 + inset, y0 + inset, x1 - inset, y1 - inset
        if a >= c or b >= d:
            break
        color = colors[min(len(colors)-1, rise * len(colors) // height)]
        _box(v, a, b, z0+rise, c, d, z0+rise+1, color)
        for x in range(x0+6, c-1, 8):
            if a + 1 < x:
                _box(v, x, b, z0+rise, x+1, min(b+2, d), z0+rise+1, colors[-1])
                _box(v, x, max(b, d-2), z0+rise, x+1, d, z0+rise+1, colors[-1])


def _warm_room(col, row, salt=0):
    phase = (col*7 + row*11 + (col//3)*5 + (row//3)*3 + salt) % 17
    if phase in (0, 1, 5, 13):
        return LIGHT_LOW
    if phase in (3, 7, 14):
        return LIGHT
    return ('526071', '455264', '626573')[(row + col + salt) % 3]


def _canopy(v, x0, x1, y, z):
    """Green copper-capped projecting canopy over a glazed entrance."""
    _box(v, x0, y, z-1, x1, y+5, z, BRONZE)
    _box(v, x0-1, y-1, z, x1+1, y+6, z+1, GREEN)
    _box(v, x0, y+5, z, x1, y+6, z+1, 'a09170')
    for x in (x0+1, x1-2):
        _box(v, x, y+3, 1, x+1, y+4, z-1, BRONZE)


def _station_shed(v):
    """Historic multi-bay roofs at both ends, contemporary glass strip in between."""
    x0, x1, y0, y1 = 1, 173, 46, 108
    _box(v, x0, y0, 0, x1, y1, 2, '494851')
    for y in range(y0+1, y1-1, 10):
        _box(v, x0, y, 2, x1, y+1, 3, '9b9a9b')
        _box(v, x0, y+3, 2, x1, y+4, 3, '9b9a9b')
        _box(v, x0, y+5, 2, x1, y+9, 4, '9d9c93')
        _box(v, x0, y+5, 4, x1, y+6, 5, 'd6b57d')
    # Bush roofs have low arched sections and continuous smoke slots over the rails.
    for left, right in ((3, 63), (111, 171)):
        for bay in range(6):
            y = y0 + 10*bay
            for x in range(left+1, right, 12):
                _box(v, x, y+6, 4, x+1, y+7, 11, '5d6c72')
                _box(v, x-1, y+4, 8, x+2, y+9, 9, '918c86')
            for off in range(10):
                z = 9 + int(round(2.5*sin(pi*off/9)))
                _box(v, left, y+off, z, right, y+off+1, z+1,
                     ('717f86','859199','899497','737f86','64707a')[min(off,9-off)])
            _box(v, left+2, y+4, 12, right-2, y+6, 13, '4b5965')
            for x in range(left+9, right-1, 13):
                _box(v, x, y+4, 12, x+2, y+6, 13, '9ba6a8')
    # The atrium glazing is drawn as solid panes: colour changes and a slender
    # roof frame carry the impression of illuminated glass at native resolution.
    for x in range(63,111,8):
        for y in range(y0, y1-1,8):
            color = ('698b98','839da0','91aaa8','7594a2')[
                ((x//8)*2+y//8+(y//16))%4]
            _box(v, x, y, 14, min(x+8,111), min(y+8,y1), 15, color)
    for x in range(63,112,8):
        _box(v, x, y0, 15, x+1, y1-1, 16, '475e6c')
        for y in (y0, y1-2):
            _box(v, x, y, 4, x+1, y+2, 15, '607a86')
    for y in range(y0, y1,8):
        _box(v, 63, y, 15, 112, y+1, 16, '536c78')
    for y in (y0, y1-2):
        _box(v, 63, y, 13, 111, y+1, 14, '8bb0af')
    for x in (63,110):
        for y in range(y0+7,y1-1,12):
            _box(v, x, y, 4, x+2, y+2, 15, '718a94')


@lru_cache(maxsize=1)
def model():
    """Return a 174 × 109 × 31 voxel architectural study, including the sheds."""
    v = np.zeros((31, 109, 174, 4), dtype=np.uint8)
    _station_shed(v)
    # The moat and its bridges hold the three formal entrances slightly above the drive.
    _box(v, 2, 2, 0, 172, 46, 1, '62636a')
    _box(v, 3, 2, 1, 171, 4, 2, 'bab2a3')
    _box(v, 7, 10, 1, 167, 45, 4, STONE)
    for x,w in ((8,12),(47,80),(154,12)):
        for step in range(4):
            _box(v, x, 2+step*2, 1, x+w, 11, 2+step, 'b9ab94')
    _box(v, 5, 13, 3, 169, 43, 18, FACADE)
    _box(v, 5, 13, 3, 169, 43, 5, 'aa9b88')
    for z, ink in ((8,'b4a390'),(13,'b6a794'),(17,'b8aa98')):
        _box(v, 5, 13, z, 169, 14, z+1, ink)
    for left, right in ((6,51),(123,168)):
        for i,x in enumerate(range(left+1,right-1,4)):
            for row,(z,h) in enumerate(((5,3),(10,3),(15,2))):
                _box(v, x, 12, z, x+2, 14, z+h, _warm_room(i,row,4))
        # Less prominent cornice on the wings, with a set-back slate roof.
        _box(v, left-1, 12, 18, right+1, 44, 19, TRIM)
        _box(v, left, 13, 19, right, 43, 20, STONE)
        _box(v, left+1, 14, 20, right-1, 42, 21, '626978')
    for left in (5,154):
        right = left+15
        _box(v, left, 10, 3, right, 40, 19, 'bca68b')
        # Portal with round transom and heavily rusticated stone jambs.
        c = left+7
        _box(v, c-3, 9, 5, c+4, 11, 13, '77685b')
        _box(v, c-2, 9, 5, c+3, 10, 12, '4e5661')
        _box(v, c-2, 9, 9, c+3, 10, 12, LIGHT_LOW)
        _box(v, c-1, 9, 12, c+2, 10, 14, LIGHT_PALE)
        _box(v, c, 9, 5, c+1, 10, 10, BRONZE)
        _box(v, c-3, 9, 8, c+4, 10, 9, BRONZE)
        _box(v, left-1, 9, 19, right+1, 41, 20, TRIM)
        _hip(v, left, 10, right, 40, 20, 3, 6, ('606777','787b84','83828a'))
    # The Great Hall attic stands above a deep entrance loggia. Its top is a
    # broad low hip, rather than a classical triangular pediment.
    _box(v, 47, 15, 4, 127, 40, 22, FACADE)
    _box(v, 49, 17, 22, 125, 39, 25, 'b2a28f')
    _box(v, 48, 16, 25, 126, 40, 26, TRIM)
    _hip(v, 49, 17, 125, 39, 26, 4, 10, ('68707b','789096','8b9397'))
    _box(v, 48, 14, 5, 126, 16, 18, '8c796b')
    for x in range(50,125,7):
        _box(v, x, 13, 5, x+5, 15, 15, '635856')
        _box(v, x+1, 13, 5, x+4, 14, 11, LIGHT_LOW)
        _box(v, x, 13, 12, x+5, 14, 15, LIGHT)
        _box(v, x+1, 13, 15, x+4, 14, 16, LIGHT_PALE)
        _box(v, x+2, 13, 5, x+3, 14, 11, BRONZE)
    # Projected capitals take three pixels, shafts alternate a bright edge and core.
    for i in range(22):
        x = round(48 + i * 75/21)
        _box(v, x-1, 8, 4, x+2, 11, 6, 'c1ae95')
        _box(v, x, 8, 6, x+2, 11, 17, FACADE)
        _box(v, x, 8, 6, x+1, 9, 17, TRIM)
        _box(v, x-1, 8, 17, x+2, 11, 18, TRIM)
    _box(v, 46, 7, 18, 127, 16, 19, UNDERSIDE)
    _box(v, 46, 7, 19, 127, 16, 21, 'c8b79e')
    _box(v, 45, 6, 21, 128, 16, 22, TRIM)
    # Back-service façade and the plainer teamways on York and Bay.
    for y in range(15,41,5):
        for x in (5,168):
            for z in (6,11,15):
                _box(v, x, y, z, x+1, y+2, z+2, '657079')
    for x in range(8,166,5):
        _box(v, x, 42, 8, x+2, 43, 11, GLASS)
        _box(v, x, 42, 14, x+2, 43, 16, '72808a')
    _box(v, 3, 43, 4, 171, 47, 8, '757783')
    _box(v, 3, 43, 8, 171, 47, 9, STEEL)
    v.flags.writeable = False
    return v


def _hotel_windows(v, x0, y0, x1, y1, low, high, step=5, salt=0):
    """Limestone piers and room lights on the four faces of one tower section."""
    for row,z in enumerate(range(low+1, high-1, step)):
        for col,x in enumerate(range(x0+3,x1-2,4)):
            for y,offset in ((y0,0),(y1-1,3)):
                _box(v, x,y,z, x+2,y+1,min(high,z+3), _warm_room(col,row,salt+offset))
        for col,y in enumerate(range(y0+2,y1-2,4)):
            for x,offset in ((x0,7),(x1-1,2)):
                _box(v, x,y,z, x+1,y+2,min(high,z+3), _warm_room(col,row,salt+offset))


def _hotel_wing(v, bounds, low, high, material, salt):
    x0,y0,x1,y1 = bounds
    _box(v, x0,y0,low, x1,y1,high, material)
    _hotel_windows(v,x0,y0,x1,y1,low,high,salt=salt)
    _box(v, x0-1,y0-1,high-2, x1+1,y1+1,high-1, '776e6b')
    _box(v, x0-1,y0-1,high-1, x1+1,y1+1,high, 'd1bea3')
    _box(v, x0,y0,high, x1,y1,high+1, 'a9a198')
    _box(v, x0+1,y0+1,high, x1-1,y1-1,high+1, '636775')


def _hotel_arch(v, x, y, z, height):
    _box(v,x,y,z,x+3,y+1,z+height, '776c64')
    _box(v,x,y,z+1,x+3,y+1,z+height-1, LIGHT_LOW)
    _box(v,x+1,y,z+height-1,x+2,y+1,z+height+1, LIGHT)
    _box(v,x+1,y,z+1,x+2,y+1,z+height-2, BRONZE)


_SIGN = {
    'R':('110','101','110','101','101'), 'O':('111','101','101','101','111'),
    'Y':('101','101','010','010','010'), 'A':('010','101','111','101','101'),
    'L':('100','100','100','100','111'), 'K':('101','110','100','110','101'),
    ' ':('0',)*5,
}


@lru_cache(maxsize=1)
def royal_york():
    """Return the south-facing copper-crowned hotel, 140 × 65 × 95 voxels."""
    v = np.zeros((95,65,140,4),np.uint8)
    _box(v, 2,3,0,138,62,1,'787b82')
    # Front Street podium, arcade and former terrace within the two forward arms.
    _hotel_wing(v,(4,4,136,60),1,16,'bcaa96',3)
    _box(v,4,58,2,136,60,4,'938982')
    for x in range(8,132,6):
        _hotel_arch(v,x,59,4,7)
    for x in range(40,75,4):
        _hotel_arch(v,x,59,9,5)
    _canopy(v,44,72,58,6)
    # East addition is broad, planar and lower. The original hotel reads as a
    # U from Front, with the central keep rising behind its southern terrace.
    _hotel_wing(v,(100,6,135,48),16,48,'a89e90',8)
    _hotel_wing(v,(104,10,134,45),48,51,'aca397',4)
    _hotel_wing(v,(9,7,31,56),16,56,'b9a995',2)
    _hotel_wing(v,(83,7,103,55),16,54,'beac96',6)
    _hotel_wing(v,(23,5,91,33),16,56,'b9a894',3)
    _hotel_wing(v,(32,9,86,36),55,70,'c2ad96',4)
    # Arched upper ballroom lights and corner piers are larger than the guestrooms.
    for x in range(36,83,5):
        _hotel_arch(v,x,35,59,6)
    _hotel_wing(v,(40,11,79,35),67,77,'c6b398',8)
    for x in (40,48,70,77):
        _box(v, x,33,66,x+2,36,77,'d6c1a0')
    # A stone balustrade and small pinnacles frame the oxidized copper crown.
    for x in range(40,80,6):
        for y in (11,34):
            _box(v,x,y,76,x+2,y+2,80,TRIM)
            _box(v,x,y,80,x+1,y+1,81,'d6c6aa')
    _hip(v,42,12,78,35,77,14,10,('47787b','598987','6c9990','8aada2'))
    for x in (47,55,64,72):
        _box(v,x,15,80,x+3,17,84,'687574')
        _box(v,x,29,80,x+3,31,84,'79918b')
        _box(v,x+1,29,84,x+2,31,85,TRIM)
    _box(v,56,20,86,62,24,93,'b5a895')
    _box(v,55,20,93,63,24,94,TRIM)
    # Just the historic building name is legible on the diminutive red neon rack.
    line = 'ROYAL YORK'
    total = sum(len(_SIGN[c][0])+1 for c in line)-1
    start = 60-total//2
    for x in (start, start+total//2, start+total-1):
        _box(v,x,34,77,x+1,35,84,'706c70')
    for z in (79,83):
        _box(v,start,34,z,start+total,35,z+1,'817579')
    for c in line:
        glyph = _SIGN[c]
        for row,pattern in enumerate(glyph):
            for col,pixel in enumerate(pattern):
                if pixel=='1':
                    _box(v,start+col,35,83-row,start+col+1,36,84-row,NEON)
        start += len(glyph[0])+1
    # Roof ducts and fans along the backs of the lower wings.
    for x,y,z in ((14,15,57),(86,14,55),(111,15,52),(115,27,52)):
        _box(v,x,y,z,x+7,y+4,z+3,'86888a')
        _box(v,x+1,y+1,z+3,x+6,y+3,z+4,'505d65')
    v.flags.writeable=False
    return v

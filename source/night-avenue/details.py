"""Small pieces from the avenue concept. Coordinates are integer art voxels."""
import math
import numpy as np

DETAIL_EMITTERS = {"#82f1df", "#caffee", "#ffd58b", "#e8a459"}


class Grid:
    def __init__(self, w, d, h):
        self.pixels = np.zeros((h, d, w, 4), dtype=np.uint8)
        self.z, self.y, self.x = np.indices((h, d, w))

    def paint(self, mask, color):
        self.pixels[mask] = (*bytes.fromhex(color[1:]), 255)

    def box(self, x, y, z, w, d, h, color):
        self.pixels[z:z+h, y:y+d, x:x+w] = (*bytes.fromhex(color[1:]), 255)


def cistern():
    g = Grid(25, 25, 34)
    for x in (5, 18):
        for y in (5, 18):
            g.box(x,y,0,2,2,13,'#49383c')
    for side in (6,18):
        g.paint((abs(g.y-side)<1) & (g.x>=5)&(g.x<=19)&(g.z<12)&
                ((abs(g.x-5-g.z)<=1)|(abs(19-g.x-g.z)<=1)), '#875e4a')
        g.paint((abs(g.x-side)<1) & (g.y>=5)&(g.y<=19)&(g.z<12)&
                ((abs(g.y-5-g.z)<=1)|(abs(19-g.y-g.z)<=1)), '#795849')
    g.box(2,2,12,21,21,2,'#433943')
    x,y=g.x-12,g.y-12
    r=np.hypot(x,y)
    drum=(r<=9.8)&(g.z>=14)&(g.z<28)
    g.paint(drum,'#a36545')
    g.paint(drum & (x*.65+y*.45>4), '#844f40')
    g.paint(drum & ((np.floor((np.arctan2(y,x)+math.pi)*10).astype(int)%4)==0),'#81533f')
    for z in (15,24,27):
        g.paint((r<=10.2)&(g.z==z),'#56676a')
    lid=32-r*.42
    g.paint((r<=10.8)&(g.z>=28)&(g.z<=lid),'#397472')
    g.paint((r<=10.8)&(g.z>=28)&(g.z<=lid)&(x+y<0),'#559491')
    g.box(11,11,31,3,3,2,'#739a94')
    return g.pixels


def ac_unit():
    g=Grid(20,14,10)
    for y in (2,10): g.box(0,y,0,20,2,2,'#38414e')
    g.box(1,1,2,18,12,7,'#687982')
    g.box(1,1,8,18,12,1,'#89959c')
    for x in range(3,12,2):g.box(x,12,3,1,1,4,'#323e50')
    g.box(14,12,4,4,1,2,'#4a5a69')
    r=(g.x-8)**2+(g.y-6)**2
    g.paint((g.z==9)&(r<=24),'#485664')
    g.paint((g.z==9)&(r<17)&(((g.x+g.y)%3)==1),'#768491')
    g.box(7,5,9,3,3,1,'#566875')
    return g.pixels


def skylight():
    g=Grid(28,17,12)
    g.box(0,0,0,28,17,2,'#354052')
    roof=np.floor(9-abs(g.y-8)*.72)
    solid=(g.x>=1)&(g.x<27)&(g.y>=1)&(g.y<16)&(g.z>=2)&(g.z<=roof)
    g.paint(solid,'#845e49')
    pane=solid & (g.z>=roof-1)
    g.paint(pane,'#e8a459')
    g.paint(pane & (g.y>=8),'#ffd58b')
    g.paint(solid & ((g.x%6==1)|(g.x==26)|(g.y==8)|(g.y==4)|(g.y==12)),'#425269')
    return g.pixels


def bath_sign():
    g=Grid(18,8,26)
    for z in (5,21):g.box(0,1,z,9,2,2,'#54616a')
    g.box(5,1,0,13,4,25,'#263b46')
    g.box(6,4,1,11,2,23,'#30595e')
    g.box(7,5,2,9,1,21,'#173643')
    for z in (3,21):g.box(7,6,z,9,1,1,'#82f1df')
    # A shallow illuminated bath with three rising curls on each display face.
    for y in (0,6):
        g.box(7,y,8,9,1,2,'#82f1df')
        g.box(9,y,6,5,1,2,'#caffee')
        for x in (8,11,14):
            for z,dx in ((12,0),(13,1),(14,1),(15,0),(16,0)):
                g.box(x+dx,y,z,1,1,1,'#82f1df')
    return g.pixels


def pavement(kind):
    g=Grid(32,32,4)
    g.box(0,0,0,32,32,3,'#293446')
    if kind=='asphalt':
        g.box(0,0,2,32,32,1,'#253247')
        for x,y,w,h in [(2,5,2,6),(5,8,1,10),(24,3,2,11),(27,16,2,9),(7,24,1,5)]:
            g.box(x,y,2,w,h,1,'#33465a')
        g.box(15,7,2,2,16,1,'#bb9158')
    else:
        for row,y in enumerate(range(0,32,5)):
            for j,x in enumerate(range(-6 if row%2 else 0,32,11)):
                left=max(0,x)
                g.box(left,y,2,min(10+x-left,32-left),min(4,32-y),1,
                      ('#5e687a','#536074','#596679')[(j+row)%3])
        g.box(26,0,2,6,32,2,'#849099')
        g.box(14,9,2,11,15,1,'#303d4c')
        for y in range(10,24,3):g.box(15,y,2,9,1,1,'#697580')
    return g.pixels


def vent():
    g=Grid(15,15,19)
    g.box(2,2,0,11,11,2,'#596979')
    r=np.hypot(g.x-7,g.y-7)
    g.paint((r<=3.6)&(g.z>=2)&(g.z<=13),'#64747a')
    g.paint((r<=4.3)&((g.z==4)|(g.z==12)),'#3c505c')
    g.paint((r<=3.5)&(g.z>13)&(g.z<17),'#364955')
    g.paint((r<=6.4)&(g.z>=15)&(g.z<19-r*.38),'#78918b')
    return g.pixels


def wire():
    g=Grid(46,9,12)
    for y0 in (2,6):
        curve=3+8*((g.x-22.5)/22.5)**2
        height=np.floor(curve)
        previous=np.floor(3+8*((np.maximum(g.x-1,0)-22.5)/22.5)**2)
        g.paint((g.y==y0)&(g.z>=np.minimum(height,previous))&
                (g.z<=np.maximum(height,previous)),'#394256')
    for x in (0,44):
        g.box(x,0,7,2,9,2,'#6e6465')
        for y in (1,5):g.box(x,y,9,2,3,3,'#78888b')
    return g.pixels


DETAILS={'cistern':cistern,'condenser':ac_unit,'skylight':skylight,'bath-sign':bath_sign,
         'asphalt':lambda:pavement('asphalt'),'sidewalk':lambda:pavement('sidewalk'),
         'vent':vent,'wire':wire}

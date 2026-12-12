"""Voxel residences. Both public entrances face +Y; -Y faces the service alley."""
from buildings import Blocks, roofdeck


DARK = "293745"
SASH = "4d4749"
SILL = "aa9180"
QUIET = ("344b61", "46586b", "354255")
WARM = ("d0925e", "ab815d", "e7a76a", "bf916c", "f5c285")


def _face(m, side, start, plane, z, width, depth, height, color, offset=0):
    """Extrude a rectangle from the wall outwards. Start runs east or south."""
    if side == 'front':
        m.box(start,plane+offset,z,width,depth,height,color)
    elif side == 'back':
        m.box(start,plane-offset-depth+1,z,width,depth,height,color)
    elif side == 'east':
        m.box(plane+offset,start,z,depth,width,height,color)
    else:
        m.box(plane-offset-depth+1,start,z,depth,width,height,color)


def _window(m,side,start,plane,z,w,h,*,on,sill,modern=False):
    """Two sash pieces and a protruding sill surround an individual room."""
    box = lambda a,p,level,ww,dd,hh,col: _face(m,side,a,plane,level,ww,dd,hh,col,p)
    box(start,0,z,w,2,h,DARK)
    glass = m.rng.choice(WARM if on else QUIET)
    box(start+1,1,z+1,w-2,1,h-2,glass)
    if w >= 7:
        box(start + (w//2 if not modern else w//3),1,z+1,1,1,h-2,
            "3d4951" if modern else SASH)
    if on and h>=7 and m.rng.random()<.53:
        box(start+1,1,z+h-2,w-2,1,1,"997b68")
    box(start-1,0,z-1,w+2,2,1,sill)


def _hip(m,cx,cy,z,half_w,half_d,rise):
    """An oxidized hipped copper roof with raised seams on all four pitches."""
    for y in range(-half_d,half_d+1):
        for x in range(-half_w,half_w+1):
            run = min((half_w-abs(x))/half_w,(half_d-abs(y))/half_d)
            h = 1+round(rise*run)
            front = abs(y)/half_d >= abs(x)/half_w
            pigment = ("548c8c" if y>=0 else "345e68") if front else ("45777a" if x<0 else "36676c")
            m.box(cx+x,cy+y,z,1,1,h,"435d66")
            seam = (x if front else y)%5==0
            m.box(cx+x,cy+y,z+h-1,1,1,1,"68958e" if seam else pigment)


def mansion_tower(seed=17):
    m=Blocks(47,45,90,seed)
    m.box(1,3,0,45,36,2,"766a68")
    m.box(3,4,2,41,33,13,"8b766c")
    for z in (4,8,12):
        m.box(3,4,z,41,33,1,"9d877a")
    m.box(3,4,14,41,33,2,"76635f")
    m.box(2,3,15,43,35,2,"b39a88")

    # A recessed, covered lobby between independent ground-floor shop windows.
    for x in (4,31):
        _window(m,'front',x,36,4,12,9,on=True,sill="a58e7b")
        m.box(x+1,38,13,10,2,2,"624850")
        m.box(x+2,39,13,8,1,1,"c19976")
    m.box(18,36,2,11,2,10,"3e353e")
    for x in (19,24):
        m.box(x,37,3,4,1,8,"9d7360")
        m.box(x,38,6,3,1,4,"d49a62")
    m.box(18,36,12,11,3,2,"a48b73")
    m.box(16,37,11,15,7,2,"3b5d66")
    m.box(16,42,11,15,2,1,"7c9895")
    m.box(19,37,1,9,7,1,"998375")
    for x in (16,29):
        m.box(x,38,2,1,5,1,"79695f")
        m.box(x,42,3,1,1,8,"80796f")
        m.box(x,38,8,2,2,2,"ffcb7f")
    for side,plane in (('east',43),('west',3)):
        for start in (9,21):
            _window(m,side,start,plane,4,8,8,on=start==21,sill="968478")
    _window(m,'back',8,4,5,9,6,on=False,sill="8d7a70")
    _window(m,'back',30,4,5,8,6,on=True,sill="8d7a70")
    m.box(20,3,2,8,2,9,"404851")
    m.box(21,2,3,6,2,7,"655e5d")

    # Brick piers, a projecting central bay, and grouped windows on each side.
    m.box(5,6,17,37,28,39,"825749")
    m.box(16,32,17,15,5,39,"916759")
    for side,plane,pier_starts in (
            ('front',33,(6,13,32,39)),('back',6,(6,16,28,39)),
            ('west',5,(8,29)),('east',41,(8,29))):
        for a in pier_starts:
            _face(m,side,a,plane,17,2,2,39,"9a6a55")
    for floor,z in enumerate((19,28,37,46)):
        for i,x in enumerate((7,32)):
            _window(m,'front',x,33,z+1,8,7,on=(floor+i)%3!=2,sill=SILL)
        for i,x in enumerate((17,24)):
            _window(m,'front',x,36,z,6,7,on=(floor+i)%3!=1,sill="a98974")
        for i,x in enumerate((8,20,32)):
            _window(m,'back',x,6,z,7,7,on=(floor+2*i)%4 in (0,1),sill="8e7770")
        for side,plane in (('west',5),('east',41)):
            for i,y in enumerate((9,18,26)):
                _window(m,side,y,plane,z,6,7,on=m.rng.random()<.49,sill="a48976")
        if floor in (1,3):
            for side,plane in (('front',36),('back',6)):
                _face(m,side,17,plane,z-3,13,3,1,"b59b80")
    # The service stair has small landings and external steel flights.
    for z in (17,26,35,44):
        m.box(17,1,z,13,5,1,"626771")
        m.box(17,1,z+3,13,1,1,"56616a")
        for x in (17,23,29):
            m.box(x,1,z+1,1,1,2,"5b6870")
        if z != 44:
            m.beam((17,2,z+1),(27,2,z+8),"67666b")
    m.box(4,5,55,39,30,2,"b9977e")
    m.box(15,31,55,17,7,2,"b9977e")
    m.box(6,7,57,35,26,2,"645858")
    m.box(9,9,59,29,22,12,"925f50")
    for side,plane,starts in (('front',30,(11,20,29)),('back',9,(11,20,29)),
                              ('east',37,(11,22)),('west',9,(11,22))):
        for i,start in enumerate(starts):
            _window(m,side,start,plane,62,6,7,on=i!=1 or side=='west',sill=SILL)
    m.box(8,8,70,31,24,2,"ae8e7b")
    m.box(9,9,72,29,22,1,"4d777b")
    _hip(m,23,20,73,14,11,9)
    # The central monitor and paired chimneys project above the adjoining roof planes.
    m.box(19,17,80,9,7,6,"6e655b")
    for side,plane in (('front',23),('back',17)):
        _face(m,side,20,plane,82,7,1,3,"54474a")
        for x in (20,24):
            _face(m,side,x,plane,82,2,1,2,"ffc97b",1)
    m.box(18,16,85,11,9,1,"68938a")
    _hip(m,23,20,86,5,4,3)
    for x,y in ((11,12),(33,14)):
        m.box(x,y,72,3,3,8,"8b6558")
        m.box(x-1,y-1,79,5,5,2,"a08876")
        m.box(x,y,80,3,3,1,"394753")
    return m.volume


def _planter(m,x,y,z,w):
    m.box(x,y,z,w,4,2,"987c64")
    m.box(x+1,y+1,z+2,w-2,2,2,"52654f")
    for a in range(x+2,x+w-2,4):
        m.box(a,y,z+3,2,3,2,m.rng.choice(("5d7559","758365","657759")))


def _balcony(m,side,start,plane,z,width,wood=False):
    """Extended doorside platform with rail ends that read from either corner."""
    _face(m,side,start,plane,z,width,6,1,"9a9c9d")
    _face(m,side,start,plane,z+1,width,1,1,"526574",5)
    for offset in (0,width-1):
        _face(m,side,start+offset,plane,z+1,1,6,3,"74858c")
    for u in range(start+3,start+width-2,4):
        _face(m,side,u,plane,z+1,1,1,3,"657987",5)
    _face(m,side,start,plane,z+4,width,1,1,"978877" if wood else "a1b1b2",5)


def balcony_flats(seed=41):
    m=Blocks(80,43,60,seed)
    m.box(2,4,0,76,34,2,"686d76")
    m.box(4,6,2,72,28,10,"4e606d")
    for x in (7,17,49,60):
        _window(m,'front',x,33,3,9,8,on=x!=17,sill="8e9b9c",modern=True)
    # Broad street entrance and low stair, protected by a deep concrete canopy.
    m.box(27,33,2,17,2,9,"3e636c")
    for x in (28,36):
        m.box(x,35,3,7,1,8,"89a7a3")
        m.box(x+1,36,4,4,1,5,"d8a675")
    m.box(26,33,11,19,8,2,"b1b0a4")
    m.box(29,36,1,13,6,1,"a7a09a")
    for x in (27,43):
        m.box(x,38,2,1,2,9,"9c9a90")
    for x in (12,56):
        _window(m,'back',x,6,4,9,6,on=False,sill="7d8589",modern=True)
    m.box(33,5,2,11,2,8,"545861")
    m.box(34,4,3,9,2,5,"5c707b")
    m.box(34,3,6,9,1,1,"909694")

    # Three offset wings: white front loggias flank a recessed cedar stairwell.
    for x,y,w,d,h,col in ((4,6,26,29,33,"70818b"),(29,8,20,22,38,"536978"),
                          (48,5,27,31,36,"667c8a")):
        m.box(x,y,12,w,d,h,col)
    for x,y,w,d,last in ((4,6,26,29,44),(29,8,20,22,48),(48,5,27,31,47)):
        for floor in range(12,last,8):
            m.box(x-1,y-1,floor,w+2,d+2,1,"97a4a7")
    for x in range(31,48,4):
        m.box(x,30,14,2,2,34,"967966")
    for floor,z in enumerate((15,23,31,39)):
        for x in (6,17,50,62):
            plane = 34 if x<30 else 35
            _window(m,'front',x,plane,z,11,6,on=m.rng.random()<.64,sill="a4aaa5",modern=True)
        _window(m,'front',34,31,z,10,6,on=floor in (0,2,3),sill="8d8f87",modern=True)
        for x in (7,19,51,63):
            plane = 6 if x<30 else 5
            _window(m,'back',x,plane,z,9,6,on=m.rng.random()<.44,sill="8699a1",modern=True)
        _window(m,'back',34,8,z,10,6,on=floor in (1,2),sill="8d9898",modern=True)
        for side,plane in (('west',4),('east',74)):
            for j,yy in enumerate((9,19,27)):
                _window(m,side,yy,plane,z,6,6,on=(floor+j+(side=='west'))%3==1,
                        sill="81949d",modern=True)
        # Two separate bays to the east; the west has larger joined family terraces.
        _balcony(m,'front',4,35,z-2,24 if floor<2 else 15,wood=True)
        if floor in (1,3):
            _balcony(m,'front',49,36,z-2,25)
        else:
            _balcony(m,'front',61,36,z-2,13)
        if floor in (0,2):
            _balcony(m,'back',7,5,z-2,14)
        if floor in (1,3):
            _balcony(m,'back',58,5,z-2,14)
    roofdeck(m,3,5,45,28,31)
    roofdeck(m,28,7,49,22,24)
    roofdeck(m,47,4,48,29,33)
    # West roof garden, with cedar decking, pergola rafters and actual planted beds.
    m.box(6,8,47,20,22,1,"887968")
    for y in range(9,30,4):
        m.box(6,y,47,20,1,1,"766e63")
    for x in (7,24):
        for y in (10,21):
            m.box(x,y,48,1,1,6,"9a8a74")
    for x in range(6,27,3):
        m.box(x,9,54,1,14,1,"b0a188")
    _planter(m,6,25,48,18)
    _planter(m,51,28,51,18)
    # Shallow stair access and elevated clerestory distinguish the skyline.
    m.box(32,10,51,12,15,6,"738793")
    m.box(33,11,57,10,13,1,"9fabae")
    m.box(34,24,52,6,2,5,"466172")
    m.box(52,9,50,18,11,5,"405867")
    for y in range(11):
        step=y//3
        m.box(52,9+y,55,18,1,step+1,"506270")
        m.box(51,9+y,55+step,20,1,1,"7897a1" if y%3 else "a0aeb0")
        for x in (51,60,70):
            m.box(x,9+y,55+step,1,1,1,"9fa9ac")
    m.box(53,19,54,16,1,3,"ab815d")
    m.box(60,19,54,2,1,3,"596c73")
    m.box(51,18,59,20,2,1,"a4b2af")
    m.box(34,13,58,9,6,1,"627480")
    m.box(34,13,59,9,6,1,"485866")
    for x in (35,38,41):
        m.box(x,14,59,1,4,1,"9ba9ae")
    return m.volume


MODELS = {"mansion-tower": mansion_tower, "balcony-flats": balcony_flats}

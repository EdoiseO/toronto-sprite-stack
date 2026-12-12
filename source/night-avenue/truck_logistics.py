"""Three full-scale road vehicles. Positive Y is the nose, Z is elevation."""
import math

from buildings import Blocks

TYRE='202832'
RUBBER='303b44'
STEEL='576571'
CHROME='a7b3af'
DARK='273541'
LAMP='fff1c9'
TAIL='e45456'
AMBER='edb459'


def chassis(m,rear,nose):
    for x in (8,16):
        m.box(x,rear,4,2,nose-rear,3,STEEL)
    for y in range(rear+2,nose-2,12):
        m.box(7,y,5,12,2,2,DARK)


def wheel(m,axle,r=4.8,dual=False):
    # The tread, sidewall and inset bolt circle share a physical axle.
    m.box(3,axle-1,4,20,3,2,'343d45')
    for side in (-1,1):
        outer=1 if side==-1 else 24
        for thick in range(5 if dual else 4):
            x=outer-side*thick
            for yy in range(axle-5,axle+6):
                for zz in range(10):
                    radial=math.hypot(yy-axle,zz-(r-.5))
                    if radial>r:continue
                    tone=TYRE if thick>0 else RUBBER
                    if thick==0 and radial<3.05:
                        tone=CHROME if radial>2.24 else STEEL
                        if radial<1.14:tone='b8c0bb'
                        if 1.15<=radial<=1.65:tone=DARK
                    m.box(x,yy,zz,1,1,1,tone)


def truck_cab(m,front,paint,light,shadow,flat=False,beacon=False):
    """The delivery/recovery trucks share a conventional hood. The tractor is cab-over."""
    rear=front-(19 if flat else 21)
    hood=front if flat else front-6
    m.box(3,rear,7,20,hood-rear,9,paint)
    m.box(4,rear+1,15,18,hood-rear-2,1,light)
    for z in range(16,23):
        inset=(z-16)//3
        m.box(4,rear+1,z,18,hood-rear-2-inset,1,paint)
        windshield=hood-2-inset
        if z<22:
            m.box(5,windshield,z,16,1,1,'375363' if z<19 else '5e7882')
            m.box(12,windshield,z,1,1,1,'334754')
            for x in (4,21):
                m.box(x,rear+4,z,1,max(3,windshield-rear-6),1,'486371')
                m.box(x,rear+4,z,1,2,1,'314651')
    m.box(4,rear+1,22,18,hood-rear-4,1,light)
    m.box(6,rear+2,23,14,hood-rear-6,1,light)
    if not flat:
        m.box(4,hood-1,8,18,front-hood+1,5,paint)
        m.box(5,hood,13,16,front-hood-1,1,light)
        m.box(7,hood+1,14,12,front-hood-3,1,light)
    grille_z=9
    m.box(7,front-1,grille_z,12,1,5,'27343c')
    for z in (grille_z,grille_z+2,grille_z+4):
        m.box(8,front-1,z,10,1,1,CHROME)
    m.box(3,front,6,20,1,2,CHROME)
    for x in (4,19):
        m.box(x,front-1,11,3,1,2,LAMP)
        m.box(x,front-2,10,3,2,1,'c3bea1')
    for x in (2,22):
        m.box(x,rear+3,5,2,8,2,STEEL)
        m.box(x,rear+3,7,2,8,1,CHROME)
        m.box(x,rear+4,14,2,2,1,DARK)
    for x in (1,23):
        m.box(x,hood-5,18,2,2,1,STEEL)
    for x in (0,24):
        m.box(x,hood-6,17,2,2,4,shadow)
    for x in (5,12,19):
        m.box(x,hood-6,23,2,2,1,AMBER)
    # Cut the real tire arches out of the fenders so the wheels sit in the body.
    axle=front-(7 if flat else 6)
    for y in range(axle-5,axle+6):
        for z in range(11):
            if math.hypot(y-axle,z-4.3)<5.25:
                m.volume[z,y,:6]=0
                m.volume[z,y,20:]=0
    if beacon:
        m.box(5,rear+6,24,16,3,1,STEEL)
        for x in (5,15):
            m.box(x,rear+6,25,6,3,2,AMBER)
            m.box(x+1,rear+6,26,3,2,1,'fff0ba')
    return axle


def cargo_box(m,back,front,bottom,top,tone):
    length=front-back
    m.box(2,back,bottom,22,length,top-bottom,tone)
    m.box(3,back+1,top,20,length-2,1,'c5c9be')
    m.box(4,back+2,top+1,18,length-4,1,'d1d0bc')
    for x in (1,23):
        m.box(x,back,bottom,2,length,2,STEEL)
        m.box(x,back,top-1,2,length,2,'acb7b7')
        for y in (back,front-2):
            m.box(x,y,bottom+2,2,2,top-bottom-2,'9caaa9')
        for y in range(back+4,front-3,14):
            m.box(x,y,bottom+1,2,3,1,'eda77b')
    for y in (back+2,front-4):
        m.box(3,y,top+1,20,1,1,'9ca8a9')


def moving_truck(seed=11):
    m=Blocks(26,73,34,seed)
    chassis(m,2,70)
    cargo_box(m,2,47,10,31,'dbd8c5')
    # An unlettered two-tone moving-company stripe rises toward the cab.
    for x in (1,24):
        for y in range(5,45):
            rise=min(9,max(0,(y-22)//2))
            m.box(x,y,14+rise,1,1,4,'32777c')
            m.box(x,y,18+rise,1,1,2,'d78a65')
        for y in (10,28,41):m.box(x,y,12,1,1,2,'a1aaa0')
    m.box(4,1,11,18,2,18,'939e9e')
    for z in range(12,29,3):
        m.box(5,1,z,16,1,2,'bdc4b9')
    m.box(10,0,12,6,1,1,STEEL)
    m.box(3,0,6,20,2,3,'59666c')
    m.box(8,2,7,10,8,1,'a1b0af')
    for x in (3,20):m.box(x,1,8,3,1,2,TAIL)
    m.box(5,47,8,15,3,2,DARK)
    front_axle=truck_cab(m,70,'cf835c','e5b080','965b4c')
    for y in (15,front_axle):wheel(m,y,dual=y==15)
    return m.volume


def semi(seed=13):
    m=Blocks(26,121,37,seed)
    chassis(m,70,118)
    # Separate trailer and tractor frames, joined at the kingpin over the rear axles.
    m.box(5,2,7,16,81,2,'465767')
    m.box(9,68,8,8,15,2,'30414e')
    m.box(10,77,7,6,5,4,'657584')
    cargo_box(m,2,85,11,34,'aebcc0')
    for x in (1,24):
        for y in range(5,82,4):
            m.box(x,y,15,1,1,17,'c6ccc5')
        m.box(x,4,12,1,79,3,'345370')
        m.box(x,4,15,1,79,1,'739097')
        for y in (7,29,51,73):m.box(x,y,12,1,6,1,'e8c69d')
    # Folded landing gear and hand crank sit behind the fifth wheel.
    for x in (5,19):m.box(x,62,3,2,3,8,STEEL)
    m.box(4,61,3,4,5,1,'88929b')
    m.box(18,61,3,4,5,1,'88929b')
    m.box(3,1,12,20,1,21,'728793')
    for x in (4,13):m.box(x,1,13,9,1,19,'aab9bc')
    for x in (6,19):
        m.box(x,0,14,1,2,18,STEEL)
        m.box(x-1,0,16,3,1,1,'c4c7b8')
    m.box(3,1,5,20,2,2,STEEL)
    for x in (3,20):m.box(x,1,9,3,2,2,TAIL)
    nose=118
    front_axle=truck_cab(m,nose,'9f4e51','be7370','683e49',flat=True)
    # High roof and fairing end well forward of the trailer face; the turning gap is visible.
    m.box(4,96,11,18,6,13,'914950')
    for z in range(24,32):
        taper=(z-24)//2
        m.box(5,96,z,16,13-taper,1,'ac6260')
    m.box(6,97,32,14,6,1,'bf7870')
    for x in (3,21):
        m.box(x,90,5,2,7,4,'94a3a5')
        m.box(x,95,15,1,2,13,CHROME)
    for y in (12,22,78,88,front_axle):wheel(m,y,dual=y!=front_axle)
    return m.volume


def recovery(seed=7):
    m=Blocks(26,70,29,seed)
    chassis(m,3,66)
    for y in range(2,43):
        elevation=8+round((y-2)*.07)
        m.box(2,y,elevation,22,1,2,'627986')
        m.box(3,y,elevation+1,20,1,1,'75888e')
        if y%7==2:
            m.box(5,y,elevation+1,16,1,1,'526773')
        for x in (1,23):
            m.box(x,y,elevation,2,1,2,'dfad65' if (y//4)%2 else '394d5c')
        for x in (5,19):m.box(x,y,elevation+2,2,1,1,'87969b')
    # Headboard, winch spool, two wheel chocks and an underlift at the tail.
    m.box(2,41,12,22,2,2,'3c5a66')
    for x in (3,12,21):m.box(x,41,14,2,2,6,'496574')
    m.box(3,41,19,20,2,2,STEEL)
    m.box(8,37,13,10,4,3,DARK)
    for x in range(9,18,2):m.box(x,37,14,1,4,2,'8b9b9d')
    for x in (5,18):
        m.box(x,13,12,3,3,1,'e4b16c')
        m.box(x,14,13,3,2,1,'bc884d')
    m.box(9,0,5,8,5,2,STEEL)
    m.box(3,0,5,20,2,2,'b5a46d')
    for x in (2,21):m.box(x,2,8,3,1,2,TAIL)
    m.box(4,31,5,7,8,3,'47626e')
    front_axle=truck_cab(m,67,'41938f','73b7a5','2f6269',beacon=True)
    for y in (16,front_axle):wheel(m,y,dual=y==16)
    return m.volume


MODELS={'moving-truck':moving_truck,'semi':semi,'recovery':recovery}

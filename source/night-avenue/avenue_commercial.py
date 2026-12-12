"""The avenue's masonry clock tower and four-shop market hall, built as voxel solids."""
import math

from buildings import Blocks, roofdeck, vent


def _wall(m, side, normal, u, z, width, height, color, center=(24,21)):
    """Paint a cardinal wall in face coordinates, u increasing to the viewer's right."""
    cx,cy=center
    if side==0:
        m.box(cx+u,cy+normal,z,width,1,height,color)
    elif side==1:
        m.box(cx+normal,cy-u-width+1,z,1,width,height,color)
    elif side==2:
        m.box(cx-u-width+1,cy-normal,z,width,1,height,color)
    else:
        m.box(cx-normal,cy+u,z,1,width,height,color)


def _clock_face(m, side):
    # Four independent dials. The hand and hour marks are in the viewer's
    # local coordinate system on each wall, so they all show ten past ten.
    center_z=72
    for u in range(-9,10):
        for dz in range(-9,10):
            radius=math.hypot(u,dz)
            if radius>9.35:
                continue
            if radius>8.35:
                ink='514a48'
            elif radius>7.3:
                ink='b18c60'
            elif radius>6.55:
                ink='725d4c'
            else:
                ink='ffd594'
            _wall(m,side,13,u,center_z+dz,1,1,ink)
    for hour in range(12):
        a=hour*math.pi/6
        r=6 if hour%3==0 else 6.5
        u,z=round(r*math.sin(a)),center_z+round(r*math.cos(a))
        _wall(m,side,13,u,z,1,1,'7a644c')
        if hour%3==0:
            _wall(m,side,13,round(5*math.sin(a)),center_z+round(5*math.cos(a)),1,1,'635245')
    for u,z in ((-1,1),(-2,1),(-3,2),(-4,2),(0,0),(1,1),(2,1),(3,2),(4,2),(5,3)):
        _wall(m,side,13,u,center_z+z,1,1,'393b42')
    _wall(m,side,13,0,center_z,1,1,'5b4a3d')


def _shaft_windows(m,side,normal,positions,rows):
    for group,u in enumerate(positions):
        _wall(m,side,normal,u-1,rows[0]-1,6,rows[-1]-rows[0]+8,'474c59')
        for floor,z in enumerate(rows):
            _wall(m,side,normal,u,z,4,6,'293b4c')
            on=(floor*7+group*5+side*3)%8 not in (1,3,6)
            glass=m.rng.choice(('d0925e','d8a675','ab815d')) if on else m.rng.choice(('46596b','516577'))
            _wall(m,side,normal,u,z+1,4,4,glass)
            _wall(m,side,normal,u+2,z+1,1,4,'665954' if on else '354655')
            _wall(m,side,normal,u,z+5,4,1,'8b827a')
        _wall(m,side,normal,u-2,rows[0]-2,1,rows[-1]-rows[0]+9,'958b80')


def clock_tower(seed=712):
    """A limestone office block ascends to four backlit clock dials and a copper cap."""
    m=Blocks(48,44,98,seed)
    m.box(2,3,0,44,37,2,'706b6a')
    m.box(4,4,2,40,34,21,'776c6b')
    for z,ink in ((5,'6a6366'),(13,'7e7772'),(20,'89847f')):
        m.box(3,3,z,42,36,2,ink)
    roofdeck(m,2,2,22,44,38)
    for side,normal in enumerate((16,19,17,20)):
        if side in (1,3):
            for u in (-12,-4,4,10):
                _shaft_windows(m,side,normal,(u,),(5,14))
        elif side==2:
            for u in (-15,9):
                _shaft_windows(m,side,normal,(u,),(6,15))
        else:
            for u in (-17,13):
                _shaft_windows(m,side,normal,(u,),(5,14))
    # Wide, shallow vestibule with three recessed bays and two tall brass lanterns.
    m.box(12,36,1,24,5,17,'85796f')
    m.box(14,40,2,20,1,12,'383b43')
    for x in (15,21,27):
        m.box(x,40,2,5,1,11,'92755a')
        m.box(x+1,40,5,3,1,7,'d0925e')
    m.box(13,38,13,22,5,2,'443e40')
    m.box(13,39,15,22,4,1,'b3936a')
    for x in (12,34):
        m.box(x,40,5,2,2,6,'594c47')
        m.box(x,41,7,2,1,3,'ffc97b')
    m.box(11,39,0,26,4,1,'aaa098')
    # The rear has a steel service entrance, its own landing and roof plant.
    m.box(19,3,2,10,1,11,'354452')
    m.box(21,3,8,6,1,3,'5d6b70')
    m.box(18,2,13,12,3,2,'77747a')
    m.box(19,1,0,10,3,2,'77737a')
    vent(m,4,5,24,8)
    vent(m,32,4,24,10)

    m.box(9,8,24,31,27,33,'756e70')
    for side,normal in enumerate((13,15,13,15)):
        positions=(-10,-2,6) if side in (0,2) else (-8,1,7)
        _shaft_windows(m,side,normal,positions,(27,35,43,51))
    for x in (8,37):
        for y in (7,32):
            m.box(x,y,23,3,4,34,'918680')
            m.box(x+1,y+1,55,2,2,4,'b29b7e')
    m.box(7,6,56,34,30,2,'625e62')
    roofdeck(m,8,7,58,32,28)
    m.box(12,9,60,25,25,23,'827b77')
    for side in range(4):
        # Louvered floor below the dial and projecting mechanical bezel.
        for u in (-8,-3,2,7):
            _wall(m,side,12,u,60,3,3,'354651')
            _wall(m,side,12,u,61,3,1,'9c8772')
        for u in (-11,10):
            _wall(m,side,12,u,61,2,21,'a59b8c')
        _clock_face(m,side)
    m.box(10,7,82,29,29,2,'715f52')
    m.box(11,8,84,27,27,1,'a88a64')

    # Clipped corners and four central ribs make an oxidized copper lantern roof.
    for z in range(85,94):
        radius=13-(z-85)
        for y in range(-radius,radius+1):
            span=min(radius,2*radius-3-abs(y))
            m.box(24-span,21+y,z,2*span+1,1,1,'457274' if y<=0 else '395f69')
            for u in (-span,0,span):
                m.box(24+u,21+y,z,1,1,1,'718e87')
        for u in range(-radius+2,radius-1):
            m.box(24+u,21,z,1,1,1,'6f8981')
    m.box(21,18,94,7,7,1,'a28666')
    m.box(23,20,95,3,3,2,'927957')
    m.box(24,21,97,1,1,1,'cca475')
    return m.volume


def _market_stall(m,x,variant):
    colors=(('477777','adaa8a'),('a36254','d5b390'),
            ('7c5760','aa8280'),('6f7958','a9ad85'))
    paint,stripe=colors[variant]
    m.box(x,26,2,18,3,12,paint)
    # Recessed door beside a lit display window. Interior shelves and warm
    # goods interrupt the glazing so the arcade reads at its native size.
    m.box(x+1,28,2,5,1,10,'303743')
    m.box(x+2,28,4,3,1,7,'d0925e' if variant%2 else 'aa9380')
    m.box(x+7,28,4,10,1,8,'493e40')
    m.box(x+8,28,5,8,1,6,('d8a675','f5c285','ab815d','e7a76a')[variant])
    m.box(x+7,28,6,10,1,1,'6c5351')
    m.box(x+12,28,4,1,1,8,paint)
    m.box(x,26,13,18,4,2,'503f43')
    m.box(x+1,29,14,16,1,2,paint)
    for i in range(18):
        for j in range(6):
            z=13-j//2
            ink=stripe if variant in (0,1,3) and (i//3)%2 else paint
            m.box(x+i,29+j,z,1,1,2,ink)
        m.box(x+i,34,9+(i//3)%2,1,1,3,ink)
    if variant==2:
        m.box(x+1,34,11,16,1,1,'bb9b84')
    if variant in (0,1,3):
        for col in range(2):
            xx=x+7+5*col
            m.box(xx,31,1,5,5,3,'745642')
            m.box(xx+1,31,4,3,4,1,'473b36')
            goods=(('819155','be7463'),('c39763','e0af75'),(),('8f9f70','bd7a61'))[variant][col]
            m.box(xx+1,31,5,3,2,1,goods)
            m.box(xx+1,34,5,2,1,1,goods)
    else:
        for xx in (x+8,x+14):
            m.box(xx,30,1,3,3,3,'a16f54')
            m.box(xx,30,4,3,3,2,'687f62')
            m.box(xx+1,30,6,2,2,1,'b47d86')
    m.box(x+1,29,0,5,4,1,'978879')


def market_hall(seed=348):
    """Four old storefronts share a brick shell, lattice clerestory and loading court."""
    m=Blocks(86,38,31,seed)
    m.box(1,2,0,84,32,1,'75696b')
    m.box(2,4,1,82,24,17,'805b5c')
    for x in (2,23,44,65,81):
        m.box(x,25,1,3,5,17,'a27f70')
        m.box(x,25,1,3,5,3,'7b6c68')
    for i,x in enumerate((5,25,46,66)):
        _market_stall(m,x,i)
    roofdeck(m,1,3,17,84,26)
    m.box(3,26,18,80,3,2,'956e65')
    for x in (3,23,44,65,81):
        m.box(x,26,19,3,3,3,'b19982')
    for x in (24,45):
        m.box(x,26,19,18,2,2,'a9806c')
        m.box(x+3,26,21,12,2,1,'aa8877')
    # Enamel trade signs over two of the frontages: a sheaf and a flower.
    for x,board in ((30,'6f4e4f'),(51,'46595c')):
        m.box(x-1,27,18,10,3,5,'846658')
        m.box(x,29,18,8,1,4,board)
    for x,z in ((31,19),(32,20),(33,19),(34,20),(35,19),(36,20)):
        m.box(x,29,z,1,1,2,'ddb281')
    for x,z in ((53,20),(55,20),(54,21),(54,19)):
        m.box(x,29,z,1,1,1,'dbb3ab')
    m.box(54,29,20,1,1,1,'d59966')
    # The long lantern sits behind the retail parapets. The arched iron ribs
    # cross a run of alternating lit and unlit roof glass.
    m.box(12,8,19,62,13,5,'504e56')
    for x in range(15,71,7):
        for yy in (8,20):
            m.box(x,yy,20,4,1,3,'3b4e59')
            m.box(x+1,yy,20,3,1,2,'ab815d' if x%3==0 else '607380')
    for x in range(13,73):
        iron=(x-13)%6==0
        pane=(x-13)//6
        for y in range(7,23):
            rise=round(6*(1-((y-14.5)/8)**2))
            z=23+max(0,rise)
            lit=pane in (1,4,5,8)
            shade='475f70' if y<15 else '526b79'
            glass=('c28d62' if y<15 else 'd49a62') if lit else shade
            if y in (7,14,15,22) or iron:
                glass='5f6367' if iron else '747878'
            m.box(x,y,22,1,1,max(1,z-21),'634f54')
            m.box(x,y,z,1,1,2 if iron else 1,glass)
    for x in (12,73):
        for y in range(8,22):
            rise=round(6*(1-((y-14.5)/8)**2))
            m.box(x,y,23,1,1,max(1,rise),'6c5352')
            if y%4!=0 and rise>1:
                m.box(x,y,24,1,1,rise-1,'d8a675')
    vent(m,2,10,19,8)
    m.box(75,6,19,5,5,7,'82645d')
    m.box(74,5,26,7,7,2,'9b8177')
    m.box(76,7,27,3,3,1,'454454')
    # The service side has a shallow receiving annex, rolling doors, a pair
    # of drainpipes and frosted high windows in the original brick wall.
    m.box(9,2,1,45,7,10,'70565a')
    m.box(8,1,11,47,9,2,'5c5963')
    for x in (12,35):
        m.box(x,2,2,14,1,8,'3d4752')
        for z in (3,6,8):
            m.box(x+1,2,z,12,1,1,'65717b')
        m.box(x-1,1,0,16,3,2,'716c6e')
    for x in range(7,77,12):
        m.box(x,4,13,8,1,3,'38424d')
        m.box(x+1,4,14,6,1,1,'ab815d' if x%3 else '657781')
    for x in (6,78):
        m.box(x,3,2,2,1,15,'786d69')
    m.box(65,3,1,8,2,11,'3a424d')
    m.box(66,3,2,6,1,9,'536069')
    m.box(67,3,7,4,1,3,'819297')
    m.box(64,3,12,10,2,2,'9c8272')
    m.box(56,3,8,4,2,2,'4e4a4c')
    m.box(57,2,8,2,2,1,'e3a36b')
    for x in (2,83):
        for y in (7,16,22):
            m.box(x,y,6,1,4,7,'3c4350')
            m.box(x,y+1,7,1,2,5,'d8a675' if y==16 else '6a7680')
    return m.volume


MODELS={'clock-tower':clock_tower,'market-hall':market_hall}

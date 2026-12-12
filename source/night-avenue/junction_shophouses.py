"""Two narrow shop houses with independent street doors and service elevations."""
from buildings import Blocks, roofdeck, vent


def _surface(m,side,plane,u,z,width,height,color):
    if side in ('front','back'):
        m.box(u,plane,z,width,1,height,color)
    else:
        m.box(plane,u,z,1,width,height,color)


def _sash(m,side,plane,u,z,width,height,glass,trim='81776f'):
    outside=1 if side in ('right','front') else -1
    def paint(start,bottom,w,h,tone,bump=0):
        _surface(m,side,plane+bump*outside,start,bottom,w,h,tone)
    paint(u,z,width,height,'373840')
    paint(u+1,z+1,width-2,height-2,glass)
    paint(u+1,z+height//2,width-2,1,'68584c')
    paint(u+width//2,z+1,1,height-2,'75665b')
    paint(u-1,z-1,width+2,1,trim,1)
    paint(u-1,z+height,width+2,1,trim)


def _service(m,x,y,width):
    m.box(x,y,1,width,1,11,'393a43')
    m.box(x+1,y,2,width-2,1,9,'60574f')
    m.box(x+2,y,7,width-4,1,3,'5c6c72')
    m.box(x+width-3,y,5,1,1,2,'a18870')
    m.box(x-1,y-1,12,width+2,3,1,'848080')
    m.box(x-1,y-1,0,width+2,3,1,'7d7471')


def _book_window(m,x):
    # Timber mullions, amber transom and outward-facing display shelves.
    m.box(x,31,3,8,3,10,'4c3f43')
    m.box(x+1,33,4,6,1,8,'d8a675')
    m.box(x+1,33,10,6,1,1,'594b47')
    m.box(x+3,33,10,1,1,2,'594b47')
    for shelf in (5,8):
        m.box(x+1,33,shelf-1,6,1,1,'6d5244')
        for dx,height,cover in ((1,2,'57736d'),(3,1,'995f56'),(5,2,'765251')):
            m.box(x+dx,33,shelf,1,1,height,cover)
    m.box(x-1,32,2,10,3,2,'75675a')


def bookshop(seed=614):
    """A timber bookshop with a flat behind two copper-capped dormers."""
    m=Blocks(32,39,40,seed)
    m.box(1,3,0,30,32,2,'706b6a')
    m.box(2,4,2,28,28,24,'77545a')
    # A few long mortar joints distinguish exposed party walls from storefront.
    for z in (6,16,22):
        for x in (2,29):
            m.box(x,6,z,1,9,1,'846569')
            m.box(x,19,z+1,1,6,1,'805f65')
    m.box(1,3,14,30,30,2,'9d8677')
    m.box(2,30,2,28,3,12,'5d4450')
    for x in (3,27):
        m.box(x,31,2,2,4,14,'84645a')
    _book_window(m,4)
    _book_window(m,21)
    m.box(12,31,1,8,2,12,'39343e')
    m.box(13,32,2,6,1,10,'826353')
    m.box(14,32,6,4,1,5,'d0925e')
    m.box(17,33,4,1,1,2,'c19871')
    m.box(12,32,0,8,5,1,'9a8777')
    m.box(13,32,1,6,3,1,'b49b7e')
    # The paired cream pages have a visible dark spine. The sign sits above
    # the entrance, so there is no freestanding board across the path.
    m.box(3,32,13,26,2,3,'423c43')
    m.box(4,33,14,24,1,1,'987d5e')
    m.box(11,32,13,10,3,5,'51474a')
    for x,z in ((12,14),(16,13)):
        m.box(x,34,z,4,1,3,'cfb697')
    m.box(15,34,14,1,1,3,'887365')
    for x in (4,19):
        _sash(m,'front',32,x,18,8,6,'d8a675' if x<10 else '667783')
    _sash(m,'left',2,9,18,6,6,'8b8685')
    _sash(m,'right',29,19,18,7,6,'bf916c')
    _service(m,7,4,8)
    for x in (5,19):
        _sash(m,'back',4,x,18,7,6,'ab815d' if x<10 else '526575')
    m.box(26,3,2,1,1,24,'807477')
    for z in (8,18):
        m.box(25,3,z,3,1,1,'a08e86')

    # A cut-corner mansard with copper verge strips rimmed against dark slate.
    m.box(1,2,25,30,32,2,'9f8c7d')
    for z in range(27,35):
        inset=(z-27)//2
        x0,x1=1+inset,30-inset
        y0,y1=3+inset,33-inset
        for y in range(y0,y1+1):
            clip=1 if y in (y0,y1) else 0
            m.box(x0+clip,y,z,x1-x0+1-2*clip,1,1,'4a556a' if y>16 else '465364')
            if y in (y0,y1):
                for x in range(5,29,6):
                    if x0+clip<=x<=x1-clip:
                        m.box(x,y,z,1,1,1,'6b7681')
        for y in range(y0+4,y1,6):
            m.box(x0,y,z,1,1,1,'65717f')
            m.box(x1,y,z,1,1,1,'65717f')
    m.box(5,7,35,22,23,1,'61636b')
    m.box(6,8,35,20,21,1,'515663')
    # The rear flat has a small pitched rooflight. From above, two cool panes
    # framed in lead distinguish the slate crown from the grocer's roof terrace.
    m.box(13,13,36,10,7,1,'454b56')
    for y in range(14,19):
        z=37+int(y in (16,17))
        m.box(14,y,37,8,1,z-36,'5d7781')
        m.box(14,y,z,1,1,1,'768b91')
        m.box(18,y,z,1,1,1,'505e66')
    for x in (5,19):
        m.box(x,28,28,8,6,5,'786d69')
        m.box(x+1,33,29,6,1,4,'353e4b')
        m.box(x+2,33,29,4,1,3,'d49a62' if x<10 else '75838d')
        m.box(x+4,33,29,1,1,3,'5c5754')
        for i in range(10):
            rise=4-abs(i-4.5)
            m.box(x-1+i,27,32+max(0,round(rise*.6)),1,8,2,'678184')
    m.box(7,8,34,4,5,4,'956b63')
    m.box(6,7,37,6,7,1,'ac8070')
    m.box(7,8,38,2,2,2,'b17f67')
    m.box(9,10,38,2,2,2,'9b6d60')
    return m.volume


def grocer_flats(seed=928):
    """A green-tiled corner grocery under two floors of cream-trimmed apartments."""
    m=Blocks(34,39,47,seed)
    m.box(1,3,0,32,31,2,'88807b')
    m.box(2,4,2,30,28,30,'965f50')
    for z in (4,13,22,31):
        m.box(2,4,z,30,28,1,'a67560')
    for x in (2,29):
        for z in (14,20,26):
            m.box(x,30,z,3,3,2,'bb9579')
            m.box(x,4,z,3,2,1,'b08a76')
    m.box(1,3,13,32,30,2,'b5987c')
    m.box(2,30,1,30,3,12,'42726a')
    for x in (3,20):
        m.box(x,32,4,11,1,8,'38515a')
        m.box(x+1,32,5,9,1,6,'e7a76a' if x<10 else 'd8a675')
        m.box(x+1,32,6,9,1,1,'86694e')
        m.box(x+5,32,5,1,1,6,'72614e')
    m.box(13,32,1,7,1,11,'31484b')
    m.box(14,32,2,5,1,9,'5c7064')
    m.box(15,32,6,3,1,4,'bf916c')
    m.box(12,32,0,9,5,1,'a49983')
    # Two individual awnings protect the produce tables beside the central door.
    for x,span in ((2,11),(21,11)):
        for y in range(31,37):
            high=13-(y-31)//2
            for off in range(span):
                cloth='698c78' if off%5<3 else 'aeba8b'
                m.box(x+off,y,high,1,1,2,cloth)
        m.box(x,36,9,span,1,2,'688671')
        m.box(x+1,36,9,span-2,1,1,'c1b990')
        for i in range(2):
            xx=x+i*5
            m.box(xx,34,1,5,4,3,'8c6748')
            m.box(xx+1,34,4,3,3,1,'584f3f')
            produce=('ad7951','7f955b','ae6358','8f9a62')[(i+(0 if x<10 else 2))]
            m.box(xx+1,34,5,3,2,1,produce)
            m.box(xx+1,36,5,2,1,1,produce)
    m.box(12,32,12,9,3,5,'315952')
    m.box(13,34,13,3,1,2,'afbf92')
    m.box(16,34,14,3,1,2,'83a67f')
    m.box(16,34,13,1,1,1,'b3a77b')
    for z in (17,25):
        for x in (5,20):
            _sash(m,'front',32,x,z,9,6,'f5c285' if (z,x) in ((25,5),(17,20)) else 'ab815d')
    # A small projecting end balcony, with an actual floor and railings.
    m.box(4,31,24,11,5,1,'ab9380')
    m.box(4,35,26,11,1,1,'4c5c59')
    for x in (4,7,10,14):
        m.box(x,35,24,1,1,3,'6e7973')
    for x in (5,11):
        m.box(x,33,25,3,2,1,'986e54')
        m.box(x+1,33,26,2,2,1,'74845b')
    for z in (17,25):
        for y in (8,19):
            _sash(m,'left',2,y,z,6,5,'bf916c' if (y+z)%3 else '62717b',trim='a68e78')
            _sash(m,'right',31,y,z,6,5,'75848c' if (y+z)%3 else 'ab815d',trim='a68e78')
    _service(m,8,4,8)
    for z in (16,25):
        for x in (6,21):
            _sash(m,'back',4,x,z,7,5,'ab815d' if (x,z)==(6,25) else '5f707a',trim='977d6c')
    m.box(27,3,2,2,1,29,'786e67')
    roofdeck(m,1,3,32,32,30)
    m.box(5,7,34,16,10,7,'98836e')
    m.box(7,16,36,7,1,3,'d8a675')
    m.box(10,16,36,1,1,3,'716957')
    for x in range(4,22):
        for y in range(6,19):
            high=41+round((18-y)*.22)
            m.box(x,y,40,1,1,high-39,'697a75')
            m.box(x,y,high,1,1,1,'80918a' if x%4==0 else '5c746e')
    m.box(6,7,42,3,3,4,'8d796b')
    m.box(5,6,46,5,5,1,'a08c7b')
    vent(m,22,13,34,8)
    m.box(21,21,34,9,4,1,'866d59')
    for x in (22,26):
        m.box(x,22,35,3,2,2,'687f5e')
    return m.volume


MODELS={'bookshop':bookshop,'grocer-flats':grocer_flats}

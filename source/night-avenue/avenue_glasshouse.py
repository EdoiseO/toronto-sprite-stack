"""A slender blue-glass office tower over a corner café and a public arcade."""
from buildings import Blocks, INK, vent


def glass_tower(seed=19):
    model = Blocks(51, 45, 125, seed)
    box = model.box

    def chamfer(x, y, z, w, d, h, radius, tone):
        for row in range(d):
            inset = max(0, radius - min(row, d-1-row))
            box(x+inset, y+row, z, w-2*inset, 1, h, tone)

    def curtain_wall(x,y,z,w,d,floors,base_tone,seed_shift):
        """Mullions divide the glazing into rooms; each tenant gets its own lights."""
        blue = ('264456','2e5266','365c70','355269','304859')
        lamps = ('bf916c','d49a62','d8a675','d0925e')
        chamfer(x,y,z,w,d,floors*7,2,base_tone)
        for floor in range(floors):
            zz=z+floor*7
            chamfer(x,y,zz,w,d,1,2,'576670')
            for face,length in enumerate((w,w,d,d)):
                # Some floors are dark along a whole side, others have an
                # after-hours meeting room or a continuous strip of offices.
                for bay,offset in enumerate(range(3,length-4,5)):
                    breadth = min(4,length-2-offset)
                    key = (floor*19+bay*11+face*7+seed_shift)%23
                    lit = key < (7 if face!=1 else 4) and (floor+face)%6!=2
                    glass = lamps[key%len(lamps)] if lit else blue[(key+floor//3)%len(blue)]
                    header = '617482' if lit else '415a6b'
                    if face<2:
                        yy=y+d-1 if face==0 else y
                        box(x+offset,yy,zz+2,breadth,1,4,glass)
                        box(x+offset,yy,zz+5,breadth,1,1,header)
                    else:
                        xx=x+w-1 if face==2 else x
                        box(xx,y+offset,zz+2,1,breadth,4,glass)
                        box(xx,y+offset,zz+5,1,breadth,1,header)
        top=z+floors*7
        chamfer(x-1,y-1,top,w+2,d+2,2,3,'75818a')
        chamfer(x,y,top+2,w,d,1,2,'3c5261')
        return top+3

    # The bronze shopfront sits behind a stone colonnade. Three independently
    # lit shop bays share the canopy; the tower entrance is at the right.
    chamfer(1,2,0,49,41,2,3,'66656c')
    chamfer(3,4,2,45,33,12,2,'706d70')
    for x,width in ((6,9),(17,9),(28,6),(36,9)):
        box(x,36,3,width,2,9,INK)
        box(x+1,37,4,width-2,1,6,'e7a76a' if x!=28 else 'd8a675')
        box(x+width//2,37,4,1,1,7,'5d646a')
        box(x,37,10,width,1,1,'a8856d')
    for xx in (6,17,28,44):
        box(xx,39,2,2,2,10,'a19383')
        box(xx,39,2,2,2,1,'5d6268')
    chamfer(2,2,13,47,40,2,3,'344b59')
    box(6,40,13,39,1,1,'ffcb7f')
    chamfer(3,3,15,45,36,2,2,'777b80')
    # A service shutter, a separate staff door and protective bollards at the back.
    box(8,3,3,10,2,7,'384650')
    for z in (4,6,8): box(9,3,z,8,1,1,'5d6870')
    box(34,3,3,4,2,8,'334454')
    box(40,3,3,2,1,4,'697078')

    main_top=curtain_wall(21,6,17,23,25,13,'304759',0)
    wing_top=curtain_wall(6,9,17,15,24,7,'355169',6)
    # Full-height bronze/blue fins mark the corners of the taller shaft.
    for xx in (20,42):
        box(xx,11,18,2,1,90,'8e8277')
        box(xx,27,18,2,1,90,'6f7b80')
    # Outdoor terrace on top of the short wing, with low glass windbreaks.
    box(8,11,wing_top,10,17,1,'71695e')
    box(8,12,wing_top+1,1,15,2,'6d8a91')
    for yy in (12,23):
        box(10,yy,wing_top+1,6,4,2,'564d46')
        box(11,yy,wing_top+3,4,3,2,'566a51')
    # A set-back mechanical penthouse with two illuminated fins. These split
    # the skyline into two distinct tips from the sidewalk as well as the rear.
    chamfer(23,8,main_top,18,19,6,2,'374e5e')
    for yy in (9,13,17,21):
        box(40,yy,main_top+1,1,2,3,'62757c')
    for xx,h in ((24,9),(37,11)):
        box(xx,10,main_top+1,2,14,h,'778890')
        box(xx,11,main_top+h+1,2,12,1,'89d9cf')
    vent(model,27,15,main_top+5,7)
    return model.volume


MODELS={'glass-tower':glass_tower}

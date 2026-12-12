"""Three working trucks at the avenue sedan's voxel scale, nose pointing +Y."""
import numpy as np

from vehicles import GLASS, LAMP, METAL, RAMPS, RIM, TAIL, TRIM, TYRE


# Each triplet is the same material on a top surface, lit side, and dark side.
PIGMENT = {name: RAMPS[key] for name,key in (("glass",GLASS),("head",LAMP),
           ("steel",METAL),("rim",RIM),("tail",TAIL),("trim",TRIM),("rubber",TYRE))}
PIGMENT.update({
    "saffron": ("f3be58","cf893f","a56a37"), "brick": ("c97a51","a0523f","763d36"),
    "orange": ("ed995b","cc7042","965441"), "slate": ("a7a9a3","838b88","677582"),
    "stone": ("c3bca7","989b91","758181"), "cobalt": ("80a6c0","4d7595","385371"),
    "ivory": ("ebe2ba","c9c19e","a29e86"), "coral": ("e77860","c2584e","94474d"),
    "sage": ("a8b686","7b986f","577763"), "harvest": ("dfbb70","bc9453","967748"),
    "straw": ("f1d78f","d2aa67","b68c53"), "wood": ("a8835b","88684b","665047"),
    "binding": ("756857","5b554a","4d4640"), "amber": ("f3b75e","d89555","a97546"),
})
NAMES = [None,*PIGMENT]
P = {name:i for i,name in enumerate(NAMES)}
PALETTE = np.array([[(0,0,0)]*3]+[[tuple(bytes.fromhex(c.lstrip("#"))) for c in PIGMENT[k]]
                                         for k in NAMES[1:]],dtype=np.uint8)


class Truck:
    width = 24

    def __init__(self, length, height):
        self.length=length
        self.mat=np.zeros((height,length,self.width),np.uint8)
        self.face_tone=np.full(self.mat.shape,-1,np.int8)
        self.z,self.y,self.x=(a+.5 for a in np.ogrid[:height,:length,:self.width])
        self.side=abs(self.x-self.width/2)

    def box(self, x,y,z,w,d,h, name):
        self.mat[z:z+h,y:y+d,x:x+w]=P[name]

    def wheels(self,axles):
        for axle in axles:
            disc=(self.y-axle)**2+(self.z-4.8)**2
            shell=(disc<5.5**2)&(self.side>=6.3)&(self.z<10.5)
            self.mat[shell]=0
            wheel=(disc<=4.75**2)&(self.side>=6.2)&(self.side<=10.6)
            self.mat[wheel]=P["rubber"]
            face=wheel & (self.side>=9.3)
            self.mat[face & (disc<2.85**2)]=P["rim"]
            self.mat[face & (disc<1.05**2)]=P["trim"]
            self.mat[(disc<1.15**2)&(self.side<7)]=P["trim"]

    def chassis(self):
        n=self.length
        for x in (6,15):
            self.box(x,4,4,3,n-8,4,"trim")
        self.box(4,3,8,16,n-7,2,"steel")
        self.box(2,1,5,20,3,2,"steel")
        for x in (2,18):
            self.box(x,1,7,4,2,2,"tail")
        self.box(10,1,6,4,2,2,"rim")

    def cab(self,name,back,bonnet=0):
        """A raked two-piece windshield, stamped doors, roof lip and mirrors."""
        n=self.length
        bumper=n-1
        face=bumper-2-bonnet
        self.box(2,back,8,20,face-back,8,name)
        self.box(3,back,15,18,face-back,6,name)
        for zz in range(15,21):
            yfront=face-1-(zz-15)//2
            self.mat[zz,yfront+1:face,3:21]=0
            if 16<=zz<=19:
                self.box(4,yfront,zz,16,1,1,"glass")
                self.box(11,yfront,zz,1,1,1,"trim")
        for x in (2,20):
            self.box(x,back+2,16,2,max(3,face-back-6),4,"glass")
            self.box(x,back+2,13,2,3,1,"rim")
            self.box(x,back+1,9,2,1,6,"trim")
            self.box(x,back+2,8,2,5,1,"steel")
            self.box(x,face-5,16,2,3,2,"trim")
        self.box(3,back,20,18,face-back-2,2,name)
        self.box(4,back+1,22,16,max(3,face-back-5),1,name)
        if bonnet:
            self.box(4,face,9,16,bonnet+1,5,name)
            self.box(6,face,14,12,bonnet-1,1,name)
        self.box(3,bumper-3,6,18,3,6,name)
        self.box(8,bumper-2,8,8,2,4,"trim")
        self.box(8,bumper-1,10,8,1,1,"steel")
        self.box(2,bumper-1,5,20,1,2,"steel")
        for x in (3,17):
            self.box(x,bumper-2,10,4,2,2,"head")
            self.box(x,bumper-2,12,4,1,1,"amber")
        for x in (0,21):
            self.box(x,face-6,16,3,2,1,"steel")
            self.box(x,face-7,16,2,3,3,"trim")
            self.box(x,face-7,18,2,3,1,name)

    def volume(self):
        occupied=self.mat!=0
        p=np.pad(occupied,1)
        top=~p[2:,1:-1,1:-1]
        lit=~p[1:-1,1:-1,:-2] | ~p[1:-1,2:,1:-1]
        tone=np.where(top,0,np.where(lit,1,2))
        # A windshield or a rolled steel sheet has one smooth normal across
        # voxel stair steps. Room for three coherent tone masses keeps it legible.
        glass=self.mat==P["glass"]
        glass_tone=np.where((self.x<6)&(self.z>17),0,np.where(self.x>18,2,1))
        tone=np.where(glass,glass_tone,tone)
        tone=np.where(self.face_tone>=0,self.face_tone,tone)
        out=np.zeros((*self.mat.shape,4),np.uint8)
        out[...,:3]=PALETTE[self.mat,tone]
        out[...,3]=occupied*255
        return out


def tipper():
    t=Truck(55,27)
    t.chassis()
    t.cab("saffron",38)
    # The low narrow floor opens to a taller flared bin. Separate walls leave
    # a real hollow at the rear where the load falls short of the tailgate.
    t.box(5,5,10,14,31,2,"brick")
    for z in range(12,22):
        shift=(z-12)//4
        for x in (4-shift,18+shift):
            t.box(x,4,z,2,31,1,"brick")
        t.box(4-shift,3,z,16+2*shift,2,1,"brick")
        t.box(4-shift,34,z,16+2*shift,2,1,"brick")
    # Braced panels, top rails, hinge pins and cab shield.
    for x in (1,21):
        t.box(x,3,21,2,34,2,"orange")
        for y in (5,15,25,33):
            for z in range(13,21):
                xx=3-(z-13)//4 if x==1 else 19+(z-13)//4
                t.box(xx,y+(z-13)//3,z,2,2,1,"orange")
    t.box(2,33,22,20,5,3,"brick")
    t.box(2,33,24,20,7,1,"orange")
    for x in (3,10,19):
        t.box(x,2,13,2,2,8,"orange")
    # Three overlapping heaps have distinct shoulders, larger rocks and banked
    # slopes. Their surface follows height contours instead of random speckles.
    for cx,cy,rx,ry,peak in ((10,14,8,11,9),(14,24,7,9,10),(11,29,6,6,8)):
        r=((t.x-cx)/rx)**2+((t.y-cy)/ry)**2
        cap=np.sqrt(np.maximum(0,1-r))
        rock=(r<1)&(t.z>=12)&(t.z<=15+peak*cap)
        t.mat[rock]=P["slate"]
    for x,y,z in ((8,12,22),(11,15,23),(13,21,23),(15,26,22),(9,28,21)):
        t.box(x,y,z,3,3,2,"stone")
    t.box(1,36,7,4,6,2,"steel")
    t.wheels((10.5,22.2,46.0))
    return t.volume()


def mixer():
    t=Truck(61,33)
    t.chassis()
    t.cab("cobalt",43)
    # Main axis runs upward toward the rear charging hopper. The maximum
    # diameter sits aft of the cab and tapers into a narrow discharge throat.
    y=t.y
    radius=np.interp(y,[7,11,16,23,30,35,38,39],[3.3,5.0,7.5,9.2,8.8,6.8,4.0,2.8])
    center=21.8-.145*(y-7)
    x=t.x-12
    z=t.z-center
    drum=(y>=7)&(y<39)&(x*x+z*z<=radius*radius)
    t.box(7,7,9,10,4,11,"cobalt")
    t.box(6,33,9,12,5,9,"cobalt")
    t.mat[drum]=P["ivory"]
    # The tapered barrel's normal includes its sloping axis and changing radius.
    # This keeps a continuous curved highlight across both paint colours.
    dr=np.gradient(radius[0,:,0])[None,:,None]
    ny=.145*z-radius*dr
    norm=np.sqrt(x*x+ny*ny+z*z)
    facing=(-.49*x+.32*ny+.81*z)/np.maximum(norm,.01)
    tones=np.where(facing>.50,0,np.where(facing>-.22,1,2))
    t.face_tone[drum]=tones[drum]
    helix=(np.arctan2(z,x)/(2*np.pi)+(y-7)/17.3)%1
    t.mat[drum&(helix<.29)]=P["coral"]
    t.mat[drum&(helix>.92)]=P["cobalt"]
    t.mat[drum&((abs(y-11)<.75)|(abs(y-35)<.7))]=P["steel"]
    # An open charge hopper and a sloping concrete chute at the tail.
    for level in range(4):
        t.box(8-level,5,23+level,8+level*2,4,1,"steel")
    t.box(7,4,26,10,3,1,"trim")
    for n in range(8):
        t.box(13,1+n,12+n,5,2,1,"steel")
        for x0 in (12,18):
            t.box(x0,1+n,12+n,1,2,2,"slate")
    # Side handrail, service ladder and wash tank behind the cab.
    for y0 in (8,14):
        t.box(1,y0,9,2,1,16,"steel")
    for z0 in (11,15,19,23):
        t.box(1,8,z0,2,7,1,"steel")
    t.box(6,38,12,12,4,8,"slate")
    t.wheels((12.5,24.0,51.0))
    return t.volume()


def farm_truck():
    t=Truck(53,27)
    t.chassis()
    t.cab("sage",30,bonnet=7)
    t.box(2,3,10,20,26,2,"wood")
    for x in (2,21):
        for z in (13,17):
            t.box(x,3,z,1,26,2,"wood")
        for y in (3,11,20,27):
            t.box(x,y,11,1,2,10,"binding")
    for y in (3,27):
        for z in (13,17):
            t.box(2,y,z,20,1,2,"wood")
    # The bales stand inside the rack. Their broken ends, bands and hay lip
    # remain visible above the side planks and through the two cut-out rows.
    for i,(x,y,w,d,h) in enumerate(((4,5,8,10,8),(13,5,7,10,7),
                                    (4,16,8,10,7),(13,16,7,10,8),
                                    (7,14,10,9,5))):
        z=12 if i<4 else 20
        col="straw" if i%2==0 else "harvest"
        t.box(x,y,z,w,d,h-1,col)
        t.box(x+1,y,z+h-1,w-2,d,1,col)
        for dy in (2,d-3):
            t.box(x+1,y+dy,z+h-1,w-2,1,1,"binding")
            t.box(x,y+dy,z,1,1,h-1,"binding")
            t.box(x+w-1,y+dy,z,1,1,h-1,"binding")
    t.box(2,28,6,4,5,2,"steel")
    t.wheels((10.,43.))
    return t.volume()


MODELS={"tipper":tipper,"mixer":mixer,"farm-truck":farm_truck}

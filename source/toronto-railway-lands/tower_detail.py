"""Midnight CN Tower detail for the Toronto district's world-space voxel renderer."""
import math

import numpy as np

from tower import METRES_PER_VOXEL
from tower_lighting import PERIOD

# Two cells per original voxel along each axis. The tower keeps its world
# dimensions, the original spire and the three tapered concrete feet.
SCALE = 2
UNIT = METRES_PER_VOXEL / SCALE
BAYS = (96, -144, -24)
TRAVEL = 26.
RAMP = 3.
LOW, HIGH = 6., 342.


def carriage_height(seconds):
    """A trip in either direction plus two terminal holds closes in one minute."""
    phase = seconds % PERIOD
    t = min(phase % (PERIOD/2), TRAVEL)
    if t < RAMP:
        distance = t*t/(2*RAMP)
    elif t > TRAVEL-RAMP:
        distance = TRAVEL-RAMP-(TRAVEL-t)**2/(2*RAMP)
    else:
        distance = t-RAMP/2
    fraction = distance / (TRAVEL-RAMP)
    if phase >= PERIOD/2:
        fraction = 1.-fraction
    return LOW + (HIGH-LOW)*fraction


def _expand(a):
    return a.repeat(SCALE,0).repeat(SCALE,1).repeat(SCALE,2)


class TowerDetail:
    """A refined pod, three glazed bays and six independently phased lifts."""
    def __init__(self, lights):
        self.lights = lights
        self.voxels = _expand(lights.base)
        h,d,w = self.voxels.shape[:3]
        self.level = (np.arange(h)+.5)*UNIT
        self.y,self.x = np.indices((d,w), dtype=float)
        self.y = (self.y+.5-d/2)*UNIT
        self.x = (self.x+.5-w/2)*UNIT

        # Retain the existing colour chase, except in the newly drawn glass
        # and observation levels. The new LED strip follows the pod circuit.
        control = np.zeros(lights.base.shape[:3], bool)
        control[lights.ijk] = True
        control = _expand(control)
        self.guides = []
        self._shaft(control)
        self._pod(control)
        self.dynamic = np.where(control)
        self.source = tuple(i//SCALE for i in self.dynamic)
        sample = np.flatnonzero((lights.zone==1) & (lights.reflectance[:,0]==1))[0]
        self.reference = tuple(i[sample] for i in lights.ijk)
        self.last = None

    def _shaft(self, control):
        # Local coordinates point outward from the core and across each bay.
        # Recessed headrails run behind each car, including its landing.
        n = np.searchsorted(self.level, 318.)
        v = self.voxels[:n]
        # The old stationary cabins extend behind the new rear walls.
        v[v[...,3]==254] = (13,22,40,255)
        for i, angle in enumerate(BAYS):
            a = math.radians(angle)
            along = self.x*math.cos(a)+self.y*math.sin(a)
            side = self.y*math.cos(a)-self.x*math.sin(a)
            width = abs(side)
            slot = (along>4.7) & (width<4.35)
            control[:n,slot] = False
            # Replace the two old fixed cars and their glazing. Preserve the
            # tall fins on both sides of the recess.
            v[:,slot] = 0
            glass = slot & (along<=8.2)
            v[:,glass] = (22,43,66,255)
            v[:,glass & (along<6.2)] = (13,22,40,255)
            bar = slot & (along<=8.7) & ((width<.5) | (width>3.50))
            v[:,bar] = (37,49,69,255)
            v[:,bar & (width>3.5)] = (134,81,114,255)
            for lane,sign in enumerate((-1,1)):
                y,x = np.where(glass & (side*sign>=.5) & (width<=3.5))
                # These are the two channels behind the glazed outer face.
                steel = (np.arange(n)%11==0)
                track = v[:,y,x].copy()
                track[steel] = (55,81,102,255)
                track[:,width[y,x]>2.7,:3] += np.array((9,16,17),np.uint8)
                track[::22,width[y,x]>2.7] = (94,133,152,255)
                v[:,y,x] = track
                self.guides.append((y,x,track,sign,(-25.5+lane*30+i*9.5)%PERIOD))

    def _pod(self, control):
        """Two bands of recessed glazing, the panelled radome and roof walk."""
        r = np.hypot(self.x,self.y)
        angle = np.arctan2(self.y,self.x)
        turn = (angle/math.tau) % 1
        bay = turn*30
        section = np.floor(bay).astype(int)
        phase = bay-section
        post = phase < .255
        # A fixed four-tone ramp follows the curve as the camera orbits.
        sun = np.cos(angle-.86)
        face = np.digitize(sun,(-.55,.22,.86))
        brass = (section*7+section//4)%11
        def steel(steps):
            return np.asarray(steps,dtype=np.uint8)[face]
        slate = steel([(27,36,58),(47,59,84),(64,82,104),(86,103,129)])
        silver = steel([(62,77,103),(92,105,137),(136,153,175),(175,186,193)])
        rose = steel([(65,38,68),(104,50,86),(156,78,116),(201,100,138)])
        ring = []
        for k in np.flatnonzero((self.level>=310.5)&(self.level<370.0)):
            h = self.level[k]
            layer = self.voxels[k]
            # Core and lift entrances continue behind the twelve brackets.
            if h < 318:
                clear = r>9.1
                layer[clear] = 0
                control[k,clear] = False
            else:
                layer[:] = 0
                control[k] = False

            def paint(mask, colour, alpha=255):
                layer[mask,:3] = colour[mask] if np.ndim(colour)==3 else colour
                layer[mask,3] = alpha

            if h < 323:
                reach = np.interp(h,[310.5,318,323],[8,15,19])
                rib = (r>7.) & (r<=reach) & (abs(np.sin(angle*6))<.41)
                paint(rib,rose)
                paint(rib & (r>reach-1.05),silver)
                control[k,rib] = False
            if 318 <= h < 341:
                # The lower dome rolls inward at both lips. Deep grooves
                # between ribs break its reflection into narrow curved panels.
                curve = math.sqrt(max(0,1-((h-329.5)/11.65)**2))
                radius = 15.3 + 5.35*curve
                body = r<=radius
                pitch = np.interp(h,[318,321,325,330,335,338,341],[.33,.47,.69,.92,1,.68,.45])
                tone = np.round(pitch*6)/6
                shell = silver*float(tone) + np.array((6,4,12))
                shell *= np.where((phase<.23)[...,None],.67,1)
                paint(body,shell)
                if h<320.2:
                    paint(body,slate)
                if 320.2<=h<321.1:
                    paint(body,rose)
                    paint(body & (phase<.30) & (section%2==0),(255,149,141),254)
                if 337<h<338.1:
                    paint(body,slate)
            if 339.5<=h<342.0:
                paint(r<=20.6,(23,27,45))
                if h>=340.4:
                    paint(r<=21.4, silver)
                    paint((r<=21.4) & post,slate)
            if 342<=h<355.6:
                # Upper restaurant and lower lookout have independent lights.
                # The projecting rails leave one dark scanline between tiers.
                upper = h>=350.5
                radius = 21.2 if upper else 20.85
                win = r<=radius
                paint(win,(19,29,49))
                if 348.2<=h<350.5 or h>=354.6:
                    paint(r<=22.0,slate if h<349.4 else silver)
                    if h>354.5:
                        paint(r<=22.0,rose)
                else:
                    rooms = ((brass+(5 if upper else 0))%11)
                    warm = rooms<5
                    lit = rooms<2
                    phase_z = h-(350.5 if upper else 342.)
                    glass = steel([(26,48,74),(42,80,110),(67,119,145),(95,157,170)])
                    paint(win,glass)
                    paint(win & (rooms==8),(25,42,66))
                    paint(win & (rooms==6),(113,190,206))
                    paint(win & warm,(184,118,80))
                    paint(win & lit,(249,179,104),254)
                    if phase_z>2.65:
                        paint(win & warm,(255,209,144),254)
                        paint(win & (~warm) & (rooms==6),(153,219,225),254)
                    if phase_z<1.5:
                        paint(win,slate)
                        paint(win & warm,(140,92,82))
                    if phase_z<3.2:
                        paint(win & (phase>.5) & (phase<.81) & (rooms%3==0),(34,42,62))
                    paint((r<=radius+.65) & post,(25,28,46))
            if 355.6<=h<359.5:
                paint(r<=21.35,rose)
                if h<357.9:
                    strip = r<=22.
                    paint(strip,(255,145,173),254)
                    yy,xx = np.where(strip)
                    ring.append((np.full(len(yy),k),yy,xx))
                else:
                    paint(r<=20.3,slate)
            if 359.5<=h<370:
                radius = np.interp(h,[359.5,362,366,370],[19.7,17.7,11,7.5])
                paint(r<=radius,slate)
                paint((r<=radius)&(r>radius-1),rose if h<364 else silver)
                paint((r<=radius)&(r>7)&(abs(np.sin(angle*8))<.19),silver)
                rail = (r>=19.2)&(r<20.45)
                if h<362.8:
                    paint(rail & (post | (h>361.9)),(114,106,139))
                    if h>361.9:
                        paint(rail & post & (section%3==0),(255,183,135),254)
        self.ribbon = tuple(np.concatenate(parts) for parts in zip(*ring))

    def at(self, seconds):
        phase = float(seconds) % PERIOD
        if self.last == phase:
            return self.voxels
        source = self.lights.at(phase)
        self.voxels[self.dynamic] = source[self.source]
        self.voxels[self.ribbon] = source[self.reference]
        for y,x,track,sign,offset in self.guides:
            center = carriage_height(phase+offset)
            lane = track.copy()
            distance = abs(self.level[:len(track)]-center)
            # Integrate the cabin's light across each voxel row so the
            # windows travel smoothly while the guide rails stay crisp.
            warm = sign < 0
            window = (255,200,117) if warm else (130,220,255)
            core = (255,242,194) if warm else (223,251,255)
            rows = distance<8.0
            d = distance[rows,None,None]
            rgb = lane[rows,:,:3].astype(float)
            for reach, tint in [(7.4,(68,60,82) if warm else (37,73,104)),
                                (5.0,(179,153,145)), (4.1,(46,50,66)),
                                (3.25,window), (1.6,core)]:
                rgb += (tint-rgb)*np.clip((reach-d)/UNIT+.5,0.,1.)
            lane[rows,:,:3] = np.rint(rgb)
            lane[distance<3.25+UNIT/2,:,3] = 254
            self.voxels[:len(track),y,x] = lane
        self.last = phase
        return self.voxels

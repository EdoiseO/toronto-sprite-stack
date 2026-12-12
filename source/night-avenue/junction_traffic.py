"""Traffic on two crossing, left-hand-running streets, in avenue-map coordinates."""
from dataclasses import dataclass

from studio import SQUASH

FPS = 30
DURATION = 24
FRAME_COUNT = FPS * DURATION


def signal_state(frame,axis):
    """Color facing the named approach; each change occurs on an exact frame."""
    tick=frame % FRAME_COUNT
    if axis=='main':
        if tick < 294: return 'green'
        if tick < 333: return 'amber'
    elif axis=='cross':
        if 378 <= tick < 621: return 'green'
        if 621 <= tick < 663: return 'amber'
    else:
        raise ValueError("Expected axis 'main' or 'cross'")
    return 'red'


@dataclass(frozen=True)
class Lane:
    heading: int
    track: float
    stop_line: float
    circuit: float
    speed: float
    start: float
    queue: tuple
    through: tuple = ()

    def point(self,distance,offset):
        if self.heading==180:
            return self.track+offset,self.stop_line-SQUASH*distance
        if self.heading==0:
            return self.track+offset,self.stop_line+SQUASH*distance
        if self.heading==90:
            return self.stop_line-distance,self.track+SQUASH*offset
        return self.stop_line+distance,self.track+SQUASH*offset

    @property
    def first_point(self):
        # Portals are well beyond the camera crop. The longer departure side
        # on the cross street accounts for its stop line being off-center.
        return -640 if self.heading in (0,180) else -545


# Queued cars carry a scale, lateral offset, stationary bumper gap and reaction
# lag behind the previous driver. A final unimpeded arrival in selected lanes
# reaches the line during green after the waiting group has already cleared.
LANES = (
    Lane(180,141,332,1420,90,.31,(
        ('ivory',.95,-.4,3.5,0),('teal',.91,.6,10.,.73),('delivery',.99,-.6,13.,1.0)),
         ('coupe',.92,.4,8.05)),
    Lane(180,175,332,1400,94,.68,(
        ('coupe',.93,.3,6.,0),('taxi',.94,-.4,13.,.64),('wagon',.97,.2,9.,.84)),
         ('ivory',.94,-.6,9.05)),
    Lane(0,209,244,1430,95,.4,(
        ('taxi',.95,-.2,2.8,0),('ivory',.94,.7,12.,.86),
        ('teal',.90,-.5,9.,.77),('coupe',.93,.3,13.,.82))),
    Lane(0,243,244,1410,88,.83,(
        ('delivery',.98,-.3,7.,0),('wagon',.98,.5,11.,.86),('ivory',.95,-.7,15.,.94)),
         ('taxi',.95,.2,8.7)),
    Lane(-90,275,80,1440,92,12.91,(
        ('teal',.91,-.2,3.,0),('ivory',.95,.4,13.,.88),('coupe',.92,-.3,10.,.74)),
         ('delivery',.98,.4,19.75)),
    Lane(90,301,304,1450,89,13.23,(
        ('wagon',.97,.3,5.,0),('taxi',.95,-.3,10.,.76)),
         ('coupe',.92,.4,19.15)),
)


def distance_traveled(t,lane):
    """One circuit, with a standing start, a cruising section and a full stop."""
    accel = 2.15
    brake = 2.45
    speed = lane.speed
    # The triangular ramp areas are included in the specified circuit length.
    braking_at = lane.circuit/speed +(accel-brake)/2
    if t<accel:
        return speed*t*t/(2*accel)
    if t<braking_at:
        return speed*(t-accel/2)
    remaining = max(0., braking_at+brake-t)
    return lane.circuit-speed*remaining*remaining/(2*brake)


def _lane_poses(lane,seconds):
    """Distance is in full voxel units measured from the approach's stop line."""
    depart=lane.start
    last_back=0.
    wrap=lane.first_point
    for kind,size,offset,gap,reaction in lane.queue:
        # Use a conservative 40-voxel car envelope including the bumpers.
        half=20*size
        center=last_back-gap-half
        last_back=center-half
        depart+=reaction
        pos=center+distance_traveled((seconds-depart)%DURATION,lane)
        yield kind,wrap+(pos-wrap)%lane.circuit,offset,size
    if lane.through:
        kind,size,offset,at_line=lane.through
        pos=(seconds-at_line)*lane.circuit/DURATION
        yield kind,wrap+(pos-wrap)%lane.circuit,offset,size


def world_traffic(frame):
    """Return (model, world X, legacy map Y, world heading, scale) for each car."""
    seconds=(frame%FRAME_COUNT)/FPS
    cars=[]
    for lane in LANES:
        for kind,dist,offset,size in _lane_poses(lane,seconds):
            x,y=lane.point(dist,offset)
            cars.append((kind,x,y,lane.heading,size))
    return cars

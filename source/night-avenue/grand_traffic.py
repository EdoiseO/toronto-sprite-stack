"""A signalized four-by-four, left-hand-running intersection, in avenue coordinates.

Routes and wheelbases use unsquashed voxel distances. The public poses apply the
map's legacy Y factor only at the output boundary. Zero heading faces south.
"""
from dataclasses import dataclass
from math import atan2, cos, degrees, floor, pi, sin

FPS = 30
DURATION = 60
FRAME_COUNT = DURATION * FPS
SQUASH = .72
ORIGIN = (192, 288)
SPEED = 63.0
CIRCUIT = 2500.0
PORTAL = -1050.0
ACCEL = 3.0
BRAKE = 3.5
FORWARD = {'N': (0, -1), 'S': (0, 1), 'E': (1, 0), 'W': (-1, 0)}

# Conservative longitudinal footprints, in source voxels before instance scale.
LENGTH = {'ivory': 40, 'teal': 40, 'coupe': 40, 'wagon': 40,
          'taxi': 40, 'delivery': 40, 'moving-truck': 73, 'semi': 121,
          'recovery': 70, 'tipper': 55, 'mixer': 61, 'farm-truck': 53}


def signal_state(frame, axis):
    """Axis phase or individual approach lamp, named for the direction of travel.

    Northbound and eastbound get a short lead to clear their long right turns.
    The opposing head stays red throughout the lead.
    """
    if axis not in ('main', 'cross', 'N', 'S', 'E', 'W'):
        raise ValueError("Expected 'main', 'cross' or a travel direction N/S/E/W")
    elapsed = (frame - (900 if axis in ('cross', 'E', 'W') else 0)) % FRAME_COUNT
    if axis in ('S', 'W') and elapsed < 162:
        return 'red'
    if elapsed < 720:
        return 'green'
    if elapsed < 780:
        return 'amber'
    return 'red'


class Route:
    def __init__(self, approach, lane, turn):
        self.approach = approach
        self.lane = lane
        self.turn = turn
        ax, ay = self.v = FORWARD[approach]
        nx, ny = ay, -ax
        offset = 51 if lane == 'outer' else 17
        stop = (84 / SQUASH) if ay else 112
        self.stop = (nx * offset - ax * stop, ny * offset - ay * stop)
        if turn == 'through':
            return
        left = turn == 'left'
        assert (left and lane == 'outer') or (not left and lane == 'inner')
        bx, by = self.out = (nx, ny) if left else (-nx, -ny)
        # The perpendicular lane centerlines intersect at a virtual corner.
        cx, cy = nx * offset + by * offset, ny * offset - bx * offset
        self.radius = 38.0 if left else 112.0
        self.start = (cx - ax * self.radius, cy - ay * self.radius)
        self.end = (cx + bx * self.radius, cy + by * self.radius)
        self.start_s = (self.start[0]-self.stop[0])*ax + (self.start[1]-self.stop[1])*ay
        self.end_s = self.start_s + pi * self.radius / 2

    def tangent(self, distance):
        if self.turn == 'through' or distance <= self.start_s:
            return self.v
        if distance >= self.end_s:
            return self.out
        theta = (distance - self.start_s) / self.radius
        a, b = cos(theta), sin(theta)
        return (self.v[0]*a + self.out[0]*b, self.v[1]*a + self.out[1]*b)

    def point(self, distance):
        if self.turn == 'through' or distance <= self.start_s:
            return (self.stop[0] + distance*self.v[0], self.stop[1] + distance*self.v[1])
        if distance >= self.end_s:
            d = distance - self.end_s
            return (self.end[0] + self.out[0]*d, self.end[1] + self.out[1]*d)
        theta = (distance - self.start_s) / self.radius
        a, b = self.radius * sin(theta), self.radius * (1 - cos(theta))
        return (self.start[0] + self.v[0]*a + self.out[0]*b,
                self.start[1] + self.v[1]*a + self.out[1]*b)


@dataclass(frozen=True)
class Driver:
    kind: str
    scale: float
    route: Route
    rest: float
    departure: float

    def distance(self, frame):
        elapsed = (frame / FPS - self.departure) % DURATION
        brake_start = CIRCUIT/SPEED + (ACCEL-BRAKE)/2
        if elapsed < ACCEL:
            travel = SPEED * elapsed**2 / (2*ACCEL)
        elif elapsed < brake_start:
            travel = SPEED * (elapsed - ACCEL/2)
        else:
            remain = max(0.0, brake_start + BRAKE - elapsed)
            travel = CIRCUIT - SPEED * remain**2 / (2*BRAKE)
        # Reset the wheel odometer only at the invisible road portal, so a
        # driver does not suddenly change wheel phase when leaving a red light.
        odometer = (self.rest + travel - PORTAL) % CIRCUIT
        return PORTAL + odometer, odometer


def lane(approach, side, specifications):
    tail = -4
    entries = []
    for kind, scale, turn, release in specifications:
        # The articulated vehicle is simulated from its fifth wheel.
        front = (40 if kind == 'semi' else LENGTH[kind]/2) * scale
        rear = (81 if kind == 'semi' else LENGTH[kind]/2) * scale
        rest = tail - front
        tail = rest - rear - 13
        phase = 30 if approach in ('W', 'E') else 0
        entries.append(Driver(kind, scale, Route(approach, side, turn), rest, phase + release))
    return entries


DRIVERS = (
    lane('N', 'inner', [('semi', .95, 'right', .2), ('taxi', .94, 'through', 5.2),
                        ('coupe', .94, 'through', 8.8), ('ivory', .96, 'through', 12.6)])
  + lane('N', 'outer', [('farm-truck', .98, 'left', .8), ('teal', .92, 'through', 3.1),
                        ('delivery', .98, 'left', 6.8), ('wagon', .96, 'through', 11.0)])
  + lane('S', 'inner', [('wagon', .96, 'through', 5.9), ('ivory', .96, 'through', 8.6),
                        ('teal', .92, 'through', 10.9), ('coupe', .94, 'right', 17.0)])
  + lane('S', 'outer', [('moving-truck', .97, 'through', 6.1), ('coupe', .94, 'left', 8.1),
                        ('taxi', .94, 'through', 12.0), ('delivery', .98, 'left', 15.2)])
  + lane('E', 'inner', [('recovery', .97, 'right', .3), ('taxi', .94, 'through', 4.8),
                        ('ivory', .96, 'through', 8.4), ('wagon', .96, 'through', 13.2)])
  + lane('E', 'outer', [('mixer', .98, 'left', 1.0), ('ivory', .96, 'through', 3.9),
                        ('coupe', .94, 'left', 8.4), ('teal', .92, 'through', 12.3)])
  + lane('W', 'inner', [('teal', .92, 'through', 5.6), ('delivery', .98, 'through', 8.4),
                        ('taxi', .94, 'through', 11.3), ('ivory', .96, 'right', 17.0)])
  + lane('W', 'outer', [('tipper', .98, 'through', 5.8), ('wagon', .96, 'left', 8.3),
                        ('ivory', .96, 'through', 12.2), ('coupe', .94, 'left', 15.1)])
)

SEMI = next(d for d in DRIVERS if d.kind == 'semi')
# Solve the no-side-slip trailer-axle constraint using hitch distance as the
# independent variable. A fixed spatial step also makes the turn reproducible
# when scrubbing frames, reversing playback or cutting across the loop seam.
TRAILER_STEP = .5
TRAILER_START = floor(SEMI.route.start_s)
TRAILER_ANGLES = [atan2(SEMI.route.v[1], SEMI.route.v[0])]
for i in range(int((SEMI.route.end_s + 620 - TRAILER_START)/TRAILER_STEP)):
    s = TRAILER_START + i*TRAILER_STEP
    vx, vy = SEMI.route.tangent(s + TRAILER_STEP/2)
    hitch_angle = atan2(vy, vx)
    phi = TRAILER_ANGLES[-1]
    wheelbase = 62 * SEMI.scale
    mid = phi + TRAILER_STEP/2*sin(hitch_angle-phi)/wheelbase
    TRAILER_ANGLES.append(phi + TRAILER_STEP*sin(hitch_angle-mid)/wheelbase)


def _trailer_tangent(distance):
    i = (distance-TRAILER_START)/TRAILER_STEP
    if i <= 0:
        return SEMI.route.v
    if i >= len(TRAILER_ANGLES)-1:
        return SEMI.route.out
    j = floor(i)
    angle = TRAILER_ANGLES[j] + (TRAILER_ANGLES[j+1]-TRAILER_ANGLES[j])*(i-j)
    return cos(angle), sin(angle)


def _pose(kind, point, vec, size, shift=0):
    dx, dy = vec
    x = ORIGIN[0] + point[0] + shift*dx
    y = ORIGIN[1] + SQUASH*(point[1] + shift*dy)
    heading = degrees(atan2(-dx, dy))
    if heading == -180:
        heading = 180.
    return kind, x, y, heading, size


def semi_parts(frame):
    """Poses for cropped 26×53 tractor and 26×85 trailer, meeting at the hitch."""
    d, _ = SEMI.distance(frame)
    p = SEMI.route.point(d)
    return (_pose('semi-tractor', p, SEMI.route.tangent(d), SEMI.scale, 15*SEMI.scale),
            _pose('semi-trailer', p, _trailer_tangent(d), SEMI.scale, -37*SEMI.scale))


def world_traffic(frame):
    """List of (model, world X, legacy map Y, heading degrees, instance scale)."""
    poses = []
    for driver in DRIVERS:
        d, _ = driver.distance(frame)
        shift = -19*driver.scale if driver.kind == 'semi' else 0
        poses.append(_pose(driver.kind, driver.route.point(d), driver.route.tangent(d),
                           driver.scale, shift))
    return poses


def travel_distances(frame):
    """Per-instance wheel distance from the inbound portal, in world voxels."""
    return [driver.distance(frame)[1] for driver in DRIVERS]


def render_traffic(frame):
    """Renderer poses with cumulative world distance for wheel animation."""
    for driver in DRIVERS:
        d, travel = driver.distance(frame)
        if driver.kind == 'semi':
            for part in semi_parts(frame):
                yield (*part, travel)
        else:
            yield (*_pose(driver.kind, driver.route.point(d), driver.route.tangent(d),
                          driver.scale), travel)


def audit():
    """Check every route and both semi sections at every rendered tick."""
    import numpy as np

    kinds = [p[0] for p in render_traffic(0)]
    actors = [i for i, d in enumerate(DRIVERS) for _ in range(2 if d.kind == 'semi' else 1)]
    lengths = {**LENGTH, 'semi-tractor': 53, 'semi-trailer': 85}
    widths = {'moving-truck': 26, 'recovery': 26, 'semi-tractor': 26, 'semi-trailer': 26,
              'mixer': 24, 'tipper': 24, 'farm-truck': 24}
    # Quarter-frame samples catch collisions between displayed frames, too.
    times = np.arange(4*FRAME_COUNT)/4
    poses = np.array([[p[1:5] for p in render_traffic(f)] for f in times])
    points = (poses[:, :, :2] - ORIGIN) / (1, SQUASH)
    radians = np.radians(poses[:, :, 2])
    along = np.stack((-np.sin(radians), np.cos(radians)), axis=-1)
    across = np.stack((-along[:, :, 1], along[:, :, 0]), axis=-1)
    half_length = poses[:, :, 3] * np.array([lengths[k]/2 for k in kinds])
    half_width = poses[:, :, 3] * np.array([widths.get(k, 20)/2 for k in kinds])

    def reach(axis, k):
        return (np.abs((axis*along[:, k]).sum(-1))*half_length[:, k]
                + np.abs((axis*across[:, k]).sum(-1))*half_width[:, k])

    least_gap = float('inf')
    for i in range(len(kinds)):
        for j in range(i):
            if actors[i] == actors[j]:
                continue  # Tractor chassis and coupled trailer intentionally overlap.
            delta = points[:, i] - points[:, j]
            gap = np.full(len(times), -np.inf)
            for axis in (along[:, i], across[:, i], along[:, j], across[:, j]):
                clear = np.abs((axis*delta).sum(-1)) - reach(axis, i) - reach(axis, j)
                np.maximum(gap, clear, out=gap)
            if gap.min() <= 0:
                raise AssertionError((kinds[i], kinds[j], times[gap.argmin()], gap.min()))
            least_gap = min(least_gap, gap.min())
    for d in DRIVERS:
        front = (40 if d.kind == 'semi' else lengths[d.kind]/2)*d.scale
        nose = np.array([d.distance(f)[0]+front for f in times])
        crossings = times[(np.roll(nose, 1) < 0) & (nose >= 0)]
        assert len(crossings) == 1, (d.kind, crossings)
        assert signal_state(crossings[0], d.route.approach) == 'green', (d.kind, crossings)
    assert list(render_traffic(0)) == list(render_traffic(FRAME_COUNT))
    return f'{len(DRIVERS)} green entries, {len(times)} samples, minimum envelope clearance {least_gap:.2f} voxels'


if __name__ == '__main__':
    print(audit())

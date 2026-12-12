"""Height-addressed architectural light for the CN Tower in the fourth night edition."""
from dataclasses import dataclass

import numpy as np

import tower
from district_sites import stretch_axis


@dataclass(frozen=True)
class TowerScheme:
    shaft: tuple = (197, 78, 132)
    pod: tuple = (255, 145, 173)
    antenna: tuple = (211, 85, 129)


ROSE = TowerScheme()
CHASE_START = 48.0
CHASE_END = 57.5
PERIOD = 60.0

# These represent the light entering the coloured zones. Cement, fascia and
# transmitter paint reflect different fractions of it. The pod ribbon emits.
SPECTRUM = np.asarray([
    (250, 85, 103), (250, 148, 75), (239, 205, 83), (82, 208, 132),
    (78, 205, 216), (87, 137, 239), (165, 100, 238), (231, 103, 185)
], dtype=np.float32)


def _smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


class TowerLights:
    """One mutable sparse animation buffer per scene; clock is absolute seconds."""

    def __init__(self, baked, scheme=ROSE):
        raw = stretch_axis(stretch_axis(tower.model(), 1, baked.shape[1]), 2, baked.shape[2])
        solid = raw[..., 3] != 0
        if not np.array_equal(solid, baked[..., 3] != 0):
            raise ValueError("CN Tower lighting requires its registered model geometry")
        self.base = np.array(baked, order='C', copy=True)
        self.scheme = scheme
        # Leave inaccessible interior voxels as baked. Exposed faces on both
        # sides of a recessed elevator bank must be reachable at any orbit yaw.
        p = np.pad(solid, 1)
        interior = (p[1:-1, 1:-1, :-2] & p[1:-1, 1:-1, 2:] &
                    p[1:-1, :-2, 1:-1] & p[1:-1, 2:, 1:-1] &
                    p[:-2, 1:-1, 1:-1] & p[2:, 1:-1, 1:-1])
        z, y, x = np.where(solid & ~interior)
        hz = (z + .5) * tower.METRES_PER_VOXEL
        rgb = raw[z, y, x, :3]
        # Key masks by the authored material, rather than inferring light from
        # rendered hue. Windows, elevator cars, dark steel and mullions keep
        # their material identities during the show.
        def is_colour(c):
            return np.all(rgb == c, axis=1)

        concrete = is_colour(tower.CONCRETE) | is_colour(tower.LIT_CONCRETE) | is_colour(tower.SHAFT_SHADE)
        trim = is_colour(tower.ROSE)
        ribbon = is_colour(tower.LED)
        shaft = ((hz < 342) & (concrete | trim)) | ((hz >= 370) & (hz < 437) & concrete)
        pod = (hz > 342) & (hz < 370) & (ribbon | trim)
        antenna = ((hz >= 437) & (hz < 451) & ribbon) | ((hz > 451) & trim)
        tip = (hz > 550) & ribbon
        # Discrete red side markers fitted to opposing outer mast faces.
        side_markers = np.zeros(z.shape, dtype=bool)
        for elevation in (477, 513):
            level = int(elevation / tower.METRES_PER_VOXEL)
            for zz in (level, level+1):
                row = z == zz
                if np.any(row):
                    side_markers |= row & ((x == x[row].min()) | (x == x[row].max())) & (np.abs(y-(baked.shape[1]-1)/2) <= 1)
        beacons = tip | side_markers
        antenna &= ~beacons
        self.base[z[beacons], y[beacons], x[beacons]] = (251, 43, 47, 254)
        # Where there is no coloured fixture, silver mast paint, radome panels
        # and elevator glazing share a dark neutral instead of luminous white.
        fixed = ~(shaft | pod | antenna | beacons | is_colour(tower.IVORY) | is_colour(tower.MUTED_LIGHT))
        base_rgb = baked[z[fixed], y[fixed], x[fixed], :3].astype(np.float32)
        neutral = np.asarray((11., 15., 23.)) + base_rgb * np.asarray((.068, .073, .085))
        self.base[z[fixed], y[fixed], x[fixed], :3] = neutral.astype(np.uint8)

        zone_id = np.full(len(z), -1, dtype=np.int8)
        zone_id[shaft] = 0
        zone_id[pod] = 1
        zone_id[antenna] = 2
        active = zone_id >= 0
        self.ijk = (z[active], y[active], x[active])
        self.zone = zone_id[active]
        self.height = z[active]
        self.height_fraction = (np.arange(len(baked), dtype=np.float32)+.5) / len(baked)
        self.peak = np.array((scheme.shaft, scheme.pod, scheme.antenna), dtype=np.float32)
        shade = np.ones(len(z), dtype=np.float32)
        shade[shaft] = np.clip(baked[z[shaft], y[shaft], x[shaft], 0] / 197., .24, 1.)
        shade[pod & trim] = .66
        shade[antenna & trim] = .77
        self.reflectance = shade[active, None]
        self.base[self.ijk + (slice(0, 3),)] = np.rint(self.peak[self.zone] * self.reflectance).astype(np.uint8)
        self.work = self.base.copy()
        self.last = None

    def at(self, seconds):
        phase = float(seconds) % PERIOD
        if phase <= CHASE_START or phase >= CHASE_END:
            return self.base
        if phase != self.last:
            h = self.height_fraction
            elapsed = phase - CHASE_START
            # The colour front takes 3 s to climb from plaza to antenna.
            # A fractional exponent gives the lower third longer on its own
            # while the upper concrete and the deck still hold rose.
            # The trailing edge also climbs; the complete rig is at rest
            # for 2.5 s before and 48 s after the seam.
            amount = _smooth((elapsed - 3.0*h**.85)/1.15)
            amount *= _smooth((CHASE_END - phase - 1.8*(1-h))/1.15)
            position = (elapsed/5.85 - 1.08*h) % 1 * len(SPECTRUM)
            slot = position.astype(int)
            weight = _smooth(position-slot)[:, None]
            colour = SPECTRUM[slot] * (1-weight) + SPECTRUM[(slot+1) % len(SPECTRUM)] * weight
            weight = amount[self.height, None]
            emitted = self.peak[self.zone]*(1-weight) + colour[self.height]*weight
            self.work[self.ijk + (slice(0, 3),)] = np.rint(emitted*self.reflectance).astype(np.uint8)
            self.last = phase
        return self.work

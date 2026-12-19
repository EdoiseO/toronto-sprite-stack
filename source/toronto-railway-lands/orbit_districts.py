"""Coordinate the occupied parcels shared by the two survey passes.

The masks are in metres. Preserve the old survey grid for the deterministic
equipment sampler, while suppressing its generic boxes on modelled roofs.
"""
import numpy as np

import orbit_precinct
import orbit_cityplace
import orbit_north
import orbit_southcore
import orbit_harbourfront
import orbit_front_east
import orbit_east_bay
import orbit_york_quay
import orbit_wellington
import orbit_bathurst

DISTRICTS = (
    orbit_precinct,
    orbit_cityplace,
    orbit_north,
    orbit_southcore,
    orbit_harbourfront,
    orbit_front_east,
    orbit_east_bay,
    orbit_york_quay,
    orbit_wellington,
    orbit_bathurst,
)


def reserve_parcels(mesh, name, heights, x, y):
    original = heights
    for district in DISTRICTS:
        heights = district.reserve(name, heights, x, y)
    if heights is original:
        return heights
    changed = ((heights != original) & (np.abs(x) < 2000) & (np.abs(y) < 2000))
    if changed.any():
        if not hasattr(mesh, 'signature_roofs'):
            mesh.signature_roofs = np.zeros((2000, 2000), bool)
        mesh.signature_roofs[((y[changed]+2000)//2).astype(int),
                             ((x[changed]+2000)//2).astype(int)] = True
    return heights


def prepare_neighbour(name, day, night, x, y, yaw, unit):
    day, night = orbit_north.prepare(name, day, night, x, y, yaw, unit)
    return orbit_precinct.prepare(name, day, night, x, y, yaw, unit)


def add_districts(mesh, placement):
    for district in DISTRICTS:
        district.add(mesh, placement)

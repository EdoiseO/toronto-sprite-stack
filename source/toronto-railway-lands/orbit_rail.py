"""Bake Union Station train poses by *distance*, independent of the road loop.

Each consist has a dedicated column per car. The station is the centre row.
The client chooses the position on the surveyed path from a service-day clock.
Coordinates are from survey/rail_detail.json, © OpenStreetMap contributors.
"""
import math
import numpy as np

from district_trains import (GO, GO_CARS, VIA, VIA_CARS, UP_IN, M_PER_VOXEL,
                             track, train_models)

# Fourth independent alignment to allow simultaneous arrivals on both sides
# of Union. The airport train uses its own approach in both directions so a
# reversal can never meet the intercity train on its western alignment.
REGIONAL_EAST = (32022790, 1294811994, 1294811983, 1134931396)
AIRPORT_CARS = (('up-marker', -1), ('up-centre', 1), ('up-lit', 1))
LINES = ((GO, 553., GO_CARS), (REGIONAL_EAST, 538., GO_CARS),
         (UP_IN, 302., AIRPORT_CARS), (VIA, 531., VIA_CARS))


def rail_motion(mesh, traffic, day, night, placement, pitch, actor):
    rows, first, _ = traffic.shape
    half = rows // 2
    tracks = []
    columns = []
    for ids, east, cars in LINES:
        path = track(ids)
        station = path.station(east)
        west_m, east_m = station, path.s[-1]-station
        lengths = [train_models()[name].shape[1]*M_PER_VOXEL for name, _ in cars]
        length = sum(lengths) + .42*(len(cars)-1)
        assert min(west_m, east_m) > length/2
        # Spare rows allow the train to enter/leave the surveyed section one
        # car at a time. No extrapolated segment is ever drawn beyond a switch.
        stride = math.ceil((max(west_m, east_m)+length/2+5)/half)
        tracks.append(dict(first=first+len(columns), west=round(west_m, 2),
                           east=round(east_m, 2), stride=stride, length=round(length, 2)))
        offset = -length/2
        for (name, sign), size in zip(cars, lengths):
            col = np.empty((rows, 4), np.int16)
            mesh.voxel(day.vol[day.keys[name]], night.vol[night.keys[name]],
                       placement(0, 0, .125, 0, M_PER_VOXEL), actor+first+len(columns),
                       cache=('vehicle', name))
            for i in range(rows):
                centre = station + (i-half)*stride + offset + size/2
                body = min(max(centre, size/2), path.s[-1]-size/2)
                # Each carriage follows its own bogies, not the leader's yaw.
                back = path.at(body - size*.33)
                front = path.at(body + size*.33)
                x, y = (back + front)*.5
                dx, dy = (front-back)*sign
                col[i] = (round(x*pitch), round(y*pitch),
                          round(math.atan2(-dx, dy)*32767/math.pi),
                          512 if body != centre else 0)
            columns.append(col)
            offset += size + .42
    return np.concatenate((traffic, np.stack(columns, axis=1)), axis=1), tracks

"""Moving headlight pools and warm window reflections on the rail bed."""
import numpy as np


def _window_spill(scene, image, cam, actor):
    """Project the lit carriage windows onto the ballast either side of the train."""
    key, x, y, angle, unit, model = actor[:6]
    volume = scene.vol[model]
    half_length = volume.shape[1]*unit/2
    sx,sy = cam.at(x,y)
    radius = (half_length+5)*cam.zoom
    if not (-radius < sx < cam.size[0]+radius and
            -radius*cam.squash < sy < cam.size[1]+radius*cam.squash):
        return
    # The side windows share column positions. Sum the two decks on GO,
    # soften along the track and keep the dark gaps between coaches.
    windows = np.count_nonzero(volume[:,:,0,3]==254, axis=0)
    if not windows.any():
        return
    strip = np.convolve(windows, [1,2,3,4,5,4,3,2,1], mode='same')/25
    a = np.deg2rad(angle)
    right = np.array([np.cos(a),np.sin(a)])
    forward = np.array([-np.sin(a),np.cos(a)])
    extent = np.array([cam.at(*((x,y) + s*forward + v*right))
                       for s in (-half_length,half_length) for v in (-5.,5.)])
    x0,y0 = np.maximum((0,0),np.floor(extent.min(0)).astype(int))
    x1,y1 = np.minimum(cam.size,np.ceil(extent.max(0)).astype(int)+1)
    if x1<=x0 or y1<=y0:
        return
    gx = (np.arange(x0,x1)[None,:]+.5-sx) / cam.zoom
    gy = (np.arange(y0,y1)[:,None]+.5-sy) / (cam.zoom*cam.squash)
    east,south = gx*cam.c+gy*cam.s, gy*cam.c-gx*cam.s
    along = east*forward[0]+south*forward[1]
    across = abs(east*right[0]+south*right[1])
    amount = np.interp((along+half_length)/unit-.5, np.arange(len(strip)),
                       strip, left=0., right=0.)
    amount *= np.clip((4.6-across)/3.1,0,1)**2
    bed = image[y0:y1,x0:x1]
    bed[:] = np.minimum(255, bed + amount[...,None]*(46,31,16)).astype(np.uint8)


def draw_train_pools(scene, image, cam, dynamic):
    # Project the pools on the ground plane before bridges, trains and
    # building walls are drawn. The red marker on a trailing cab casts none.
    for actor in dynamic:
        key, x, y, angle, unit, model = actor[:6]
        if actor[6]=='train' and scene.source_lit:
            _window_spill(scene, image, cam, actor)
        if key not in ('go-cab', 'up-lit', 'via-locomotive'):
            continue
        radius = unit * scene.vol[model].shape[1] / 2
        a = np.deg2rad(angle)
        right, forward = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        nose = np.array([x, y]) + (radius - unit) * forward
        extent = np.array([cam.at(*(nose + s * forward + v * right))
                           for s in (0, 65) for v in (-13, 13)])
        x0, y0 = np.maximum((0, 0), np.floor(extent.min(0)).astype(int))
        x1, y1 = np.minimum(cam.size, np.ceil(extent.max(0)).astype(int) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        px = (np.arange(x0, x1, dtype=np.float32)[None, :] + .5 - cam.offx) / cam.zoom
        py = (np.arange(y0, y1, dtype=np.float32)[:, None] + .5 - cam.offy) / (cam.zoom * cam.squash)
        east, south = px * cam.c + py * cam.s - nose[0], py * cam.c - px * cam.s - nose[1]
        along = east * forward[0] + south * forward[1]
        across = east * right[0] + south * right[1]
        width = 1.05 + .085 * np.clip(along, 0., 65.)
        # The two ditch lights converge as the beam spreads. Its gradual
        # falloff leaves the tie ends and neighbouring track in shadow.
        lobes = (np.exp(-.5 * ((across - .83) / width) ** 2)
                 + np.exp(-.5 * ((across + .83) / width) ** 2)) / 2
        attenuation = np.maximum(0., 1. - np.abs(along - 9.) / 56.) ** 2.2
        energy = lobes * attenuation * np.clip(along / 5., 0., 1.)
        band = image[y0:y1, x0:x1]
        glint = np.clip(.50 + band.mean(2) / 57, .6, 1.55)
        if scene.source_lit:
            # Bring out the bright tops of the rails as a cab passes them.
            glint = np.clip(.79 + band.mean(2)/36, 1., 2.)
        band[:] = np.minimum(255, band + (energy * glint)[..., None] * (72., 59., 36.)).astype(np.uint8)

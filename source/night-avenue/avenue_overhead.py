"""Render an orthographic roof plan from the same occupied voxels as the orbit."""
from functools import lru_cache
import math

import numpy as np
from PIL import Image

from assemble_avenue import CROSSINGS, OUTPUT
from avenue_camera import wires
from avenue_camera_traffic import _lamp_positions, traffic
from orbit_avenue import Canvas, Fragment, material_volume, scene, shadowed_ground
from studio import SQUASH


class TopCamera:
    west, north = -46, 16
    width, height = 476, 750
    yaw = 0

    def float_point(self, x, y, z=0):
        return x-self.west, (y-self.north)/SQUASH

    def point(self, x, y, z=0):
        sx, sy = self.float_point(x, y)
        return round(sx), round(sy)

    def ground_point(self, sx, sy):
        return np.broadcast_arrays(sx+self.west, sy*SQUASH+self.north)


@lru_cache(maxsize=None)
def upper_surface(kind, attachments):
    volume = material_volume(kind, attachments, 0)
    occupied = volume[...,3] != 0
    valid = occupied.any(axis=0)
    level = volume.shape[0] - 1 - occupied[::-1].argmax(axis=0)
    yy, xx = np.indices(level.shape)
    rgba = volume[level,yy,xx].copy()
    rgba[~valid] = 0
    return rgba, np.where(valid,level+1,-1).astype('float32')


def top_fragment(camera, kind, attachments, scale, heading, x, y):
    rgba, local_z = upper_surface(kind, attachments)
    depth, width = local_z.shape
    angle = math.radians(heading)
    c,s = math.cos(angle),math.sin(angle)
    rx = (abs(c)*width+abs(s)*depth)*scale/2 + 2
    ry = (abs(s)*width+abs(c)*depth)*scale/2 + 2
    left,right = max(0,math.floor(x-rx)),min(camera.width,math.ceil(x+rx))
    top,bottom = max(0,math.floor(y-ry)),min(camera.height,math.ceil(y+ry))
    if left>=right or top>=bottom:
        return None
    yy,xx = np.ogrid[top:bottom,left:right]
    dx,dy = (xx+.5-x)/scale,(yy+.5-y)/scale
    ix = np.floor(width/2+c*dx+s*dy).astype(int)
    iy = np.floor(depth/2-s*dx+c*dy).astype(int)
    valid = (ix>=0)&(ix<width)&(iy>=0)&(iy<depth)
    ix,iy = np.clip(ix,0,width-1),np.clip(iy,0,depth-1)
    z = np.where(valid,local_z[iy,ix]*scale,-1)
    surface = rgba[iy,ix]
    visible = z>=0
    lit = visible & (surface[...,3]==254)

    # A short moon shadow on the lower roof behind a taller roof fixture or ridge.
    occluded = np.zeros(z.shape,dtype='float32')
    for ixoff,iyoff in ((1,1),(2,1),(3,2),(5,3),(8,5)):
        if min(z.shape)<=max(ixoff,iyoff):
            continue
        rise = z[:-iyoff,ixoff:] - z[iyoff:,:-ixoff]
        shade = (rise>ixoff*1.65)*(1-ixoff/12)
        occluded[iyoff:,:-ixoff] = np.maximum(occluded[iyoff:,:-ixoff],shade)
    tone = (1-.24*occluded[...,None])*np.array([.78,.85,.99],np.float32)
    rgb = (surface[...,:3]*tone).astype('uint8')
    rgb[lit] = surface[lit,:3]
    emission = np.zeros_like(rgb)
    emission[lit] = rgb[lit]
    # Ink the outer silhouette only. Use the same z test as the orbit where
    # wires or other geometry project over a patch of roof or tree canopy.
    padded = np.pad(z,1,constant_values=-1)
    adjacent = np.maximum.reduce((padded[:-2,1:-1],padded[2:,1:-1],padded[1:-1,:-2],padded[1:-1,2:]))
    edge = (~visible)&(adjacent>=0)
    rgb[edge] = (24,25,43)
    z[edge] = adjacent[edge]-.04
    return Fragment(rgb,emission,z,(left,top))


def traffic_pools(ground, cars):
    pixels = np.array(ground,dtype='float32')
    for kind,x,y,heading,scale in cars:
        radians = math.radians(heading)
        c,s = math.cos(radians),math.sin(radians)
        for dx,dy,_,red in _lamp_positions(kind):
            px,py = x+scale*(c*dx-s*dy), y+scale*(s*dx+c*dy)
            length = scale*(11 if red else 29)
            sign = -1 if red else 1
            x0,x1 = max(0,math.floor(px-11)), min(ground.width,math.ceil(px+11))
            y0,y1 = max(0,math.floor(py-length-1)), min(ground.height,math.ceil(py+length+1))
            if x0>=x1 or y0>=y1:
                continue
            yy,xx=np.ogrid[y0:y1,x0:x1]
            forward = (yy-py)*c*sign
            radius = 1.75+.14*np.maximum(forward,0)
            decay = np.clip(1-forward/length,0,1)**1.2 * (forward>0)
            beam = np.exp(-((xx-px)/radius)**2)*decay
            ripple = .5+.5*(.5+.5*np.cos(yy*2.2+np.floor(xx*.36)))
            pigment = (99,22,18) if red else (90,80,53)
            pixels[y0:y1,x0:x1] += pigment*(beam*ripple)[...,None]
    return Image.fromarray(pixels.clip(0,255).astype('uint8'))


def overhead():
    camera = TopCamera()
    block = scene()
    ground = shadowed_ground(camera,block.shadow,block.landscape)
    cars = traffic(camera,0)
    drawing = Canvas(traffic_pools(ground,cars))
    for obj in block.lots:
        x,y=camera.float_point(obj.x,obj.y)
        drawing.put(top_fragment(camera,obj.kind,obj.attachments,obj.scale,obj.angle,x,y))
    for kind,x,y,heading,scale in cars:
        drawing.put(top_fragment(camera,kind,(),scale,heading,x,y))

    cable, height = wires(camera,CROSSINGS,with_elevation=True)
    wire_color = np.asarray(cable)
    visible = (wire_color[...,3]>0)&(np.asarray(height)>=drawing.z)
    opacity = wire_color[visible,3,None]/255
    drawing.rgb[visible] = (1-opacity)*drawing.rgb[visible]+opacity*wire_color[visible,:3]
    drawing.emission[visible] = (1-opacity)*drawing.emission[visible]
    return drawing.finish([]).resize((2*camera.width,2*camera.height),Image.Resampling.NEAREST)


if __name__=='__main__':
    OUTPUT.mkdir(exist_ok=True)
    overhead().save(OUTPUT/'night-avenue-overhead.png')

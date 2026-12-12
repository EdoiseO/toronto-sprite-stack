"""Registered voxel refinements for the midnight Toronto edition.

Building references:
https://zeidler.com/projects/union-station-train-shed-revitalization/
https://www.thorntontomasetti.com/project/union-station-moat
https://www.mlb.com/bluejays/ballpark/information/history
https://www.mlb.com/glossary/rules/field-dimensions
"""
import numpy as np

import ballpark


def colour(hex_value):
    return (*bytes.fromhex(hex_value), 255)


GLASS_LAMP = '927d62'
PLATFORM_LAMP = 'b3aa87'
GLASS_REFLECTIONS = ('495f69', '415863', '54696d', '4c656b')
COLUMN_WASH = ('987b5a','7d6953','695c4e')


def _station(source):
    v = source.copy()
    offset = (v.shape[2] - 174) // 2
    # The west and east carriageway roofs stop at the pedestrian bridges. Each
    # has two sloping glass planes, glazed returns and open structural triangles.
    for start, end in ((20, 46), (128, 154)):
        for x in range(start, end):
            for y in range(3, 12):
                z = 5 + min(y - 3, 11 - y) // 2
                along = x - start
                rib = along % 7 == 0 or y in (3, 7, 11)
                truss = (along - min(y - 3, 11 - y)) % 7 == 0
                if rib:
                    v[z,y,x+offset] = colour('a0a9a9')
                elif truss:
                    v[z-1,y,x+offset] = colour('799095')
                elif (along//7 + y//4) % 3:
                    v[z,y,x+offset] = colour('6f929b' if y < 7 else '597580')
                if y in (4, 10) and along % 7 == 1:
                    v[2:z,y,x+offset] = colour('626d70')
                if y == 5 and along % 10 in (1, 2):
                    v[2,y,x+offset] = colour(GLASS_LAMP)
    for x0, x1 in ((2, 6), (168, 172)):
        for y in range(13, 40):
            tone = '99a3a4' if (y - 13) % 7 == 0 else '678590'
            v[5,y,offset+x0:offset+x1] = colour(tone)
            if (y - 13) % 7 == 0:
                v[2:5,y,offset+x0] = colour('6c7d82')

    # Recess the glazing behind the shafts. The semicircular fanlights and
    # bronze door pairs sit inside individual stone arches, with a narrow dark
    # moulding at the head so the openings stay legible on the city's art grid.
    for i, x in enumerate(range(51, 122, 8)):
        centre = offset + x + 2
        v[5:17,13:15,centre-2:centre+3] = 0
        for dx in range(-3,4):
            soffit = 14 + round(np.sqrt(max(0, 9-dx*dx)))
            v[soffit,13,centre+dx] = colour('cfb68f')
            if abs(dx) < 3:
                v[6:soffit,15,centre+dx] = colour('ac8b68' if i%3 else '7e7467')
                v[11,15,centre+dx] = colour('66584d')
                if dx == 0:
                    v[6:soffit-1,15,centre+dx] = colour('584e48')
                if dx in (-1,1):
                    v[12:soffit-1,15,centre+dx] = colour(GLASS_LAMP)
                    if i in (1, 4, 7):
                        v[7:10,15,centre+dx] = colour(GLASS_LAMP)
    v[19,7,46+offset:127+offset] = colour('8e7a66')
    for i in range(22):
        x = offset + round(48 + i*75/21)
        for z in range(6,17):
            band = min(2,(z-6)//4)
            v[z,8,x] = colour(COLUMN_WASH[band])
        v[7:15,9,x+1] = colour('9f8a75')
        v[16,8,x:x+2] = colour('c9b297')

    # Remove the opaque central slab. The apertures show actual platform and
    # train pixels through the atrium wherever the camera can see past a truss.
    # Geometry stays inside the station's surveyed shed footprint. All new
    # platform-side bracing stays above the largest trains in the scene.
    region = v[:,46:108,offset+63:offset+112]
    allowed = np.any(region[13:16,...,3] != 0, axis=0)
    region[9:16] = 0
    yy, xx = np.indices(allowed.shape)
    for z in range(10,17):
        frame = (((xx%8 == 0) & ((z==11)|(z==15))) |
                 ((yy%10 == 0) & ((z==11)|(z==15))))
        diag = ((xx%8 == 0) & (abs(z-11-abs(yy%10-5)*.8)<.6)) | (
                (yy%10 == 0) & (abs(z-11-abs(xx%8-4))<.55))
        region[z,allowed & frame] = colour('829296' if z==15 else '546b74')
        region[z,allowed & diag] = colour('627c83')
    # Pane tints vary coherently across whole bays. A grouping of clear panes
    # along each truss makes the transparent areas readable as larger shapes.
    bay_x, bay_y = xx//8, yy//10
    panes = allowed & (xx%8!=0) & (yy%10!=0)
    aperture = ((xx%8>1) & (xx%8<6) & (yy%10>1) & (yy%10<7) & ((bay_x+bay_y)%3!=1))
    for k, ink in enumerate(GLASS_REFLECTIONS):
        region[15,panes & ~aperture & ((bay_x+2*bay_y)%4==k)] = colour(ink)
    for x in (0, 48):
        edge = allowed[:,x]
        for y in np.flatnonzero(edge):
            region[14,y,x] = colour('8c9f9e')
            if (y%10)<2:
                region[10:16,y,x] = colour('809398')
    floor_lights = allowed & (yy%10==4) & (xx%8>=2) & (xx%8<=5)
    region[10,floor_lights] = colour(PLATFORM_LAMP)
    # Registered geometry extends the two old roof wings to their surveyed
    # lengths. Bridge their construction seams only where both sides exist.
    if offset:
        for first, last in ((offset,offset+3),(offset+171,offset+174)):
            for y in range(46,108):
                left = v[8:13,y,first-1]
                right = v[8:13,y,last]
                if left[...,3].any() and right[...,3].any():
                    v[8:13,y,first:last] = left[:,None]
    # The dark smoke ducts pierce the older ridges. Bridges left between the
    # slots echo the distinct rhythm visible from above the heritage shed.
    for y in range(50,104,10):
        for x in range(v.shape[2]):
            if offset+62 <= x <= offset+111 or x%18 < 3:
                continue
            if v[12,y,x,3] and v[12,y+1,x,3]:
                v[11:13,y:y+2,x] = 0
                if x%18 in (3,17):
                    v[11,y:y+2,x] = colour('71838b')
    return v


def _stadium(source):
    v = source.copy()
    yy, xx = np.indices(v.shape[1:3], dtype=float)
    xx -= (v.shape[2]-1)/2
    yy -= (v.shape[1]-1)/2
    a = np.deg2rad(ballpark.ORIENTATION)
    u, d = xx*np.cos(a)-yy*np.sin(a), xx*np.sin(a)+yy*np.cos(a)
    angle = np.arctan2(d,u)
    r = np.hypot(u,d)
    old_edge = ballpark.playing_radius(angle)
    # Toronto's straightaway centre is 400 feet from the plate. The foul
    # poles are 328 feet away. The left-centre and right-centre walls differ.
    home = 31.0
    metres_per_voxel = 1.5
    degrees = np.array([-45,-34,-24,-13,0,13,24,34,45])
    distance = .3048/metres_per_voxel*np.array([328,350,368,381,400,372,359,345,328])
    phi = np.deg2rad(degrees)
    outfield = list(zip(distance*np.sin(phi), home-distance*np.cos(phi)))
    fence = np.array(outfield + [(49,-8),(49,1),(42,12),(27,29),(12,42),
                                  (0,43),(-12,42),(-27,29),(-42,12),(-49,1),(-49,-8)])
    bearing = np.arctan2(fence[:,1],fence[:,0])
    order = bearing.argsort()
    edge = np.interp(angle,bearing[order],np.hypot(*fence[order].T),period=2*np.pi)
    # Fit the existing rake, aisles, hotel, and scoreboard to the new playing
    # perimeter, keeping the exterior concourse, roof and gates on their sites.
    rim = 67.0
    mapped = np.where(r<edge,r*old_edge/edge,old_edge+(r-edge)*(rim-old_edge)/(rim-edge))
    ratio = mapped/np.maximum(r,1e-5)
    sx=np.clip(np.rint(xx*ratio + (v.shape[2]-1)/2).astype(int),0,v.shape[2]-1)
    sy=np.clip(np.rint(yy*ratio + (v.shape[1]-1)/2).astype(int),0,v.shape[1]-1)
    bowl = r<rim
    v[:27,bowl] = source[:27,sy[bowl],sx[bowl]]
    forward = home-d
    first_axis,third_axis = (forward+u)/np.sqrt(2),(forward-u)/np.sqrt(2)
    baselength = 90*.3048/metres_per_voxel
    mound = (60.5*.3048)/metres_per_voxel
    grass = r<edge-2.3
    floor = v[2]
    floor[r<edge+.6] = colour('ac7253')
    floor[grass] = colour('629658')
    floor[grass & (np.floor((d-u*.27)/6)%2 == 0)] = colour('75a55f')
    # A rounded dirt cutout behind second and the white foul lines distinguish
    # the infield from an orange square, especially in the open-roof overhead.
    dirt = (first_axis>-.65)&(third_axis>-.65)&(np.hypot(u,forward-mound)<95*.3048/metres_per_voxel)
    floor[grass & (dirt|(np.hypot(u,forward)<3.65))] = colour('c78b59')
    inner=(first_axis>1.35)&(third_axis>1.35)&(first_axis<baselength-1.45)&(third_axis<baselength-1.45)
    floor[grass & inner] = colour('60965c')
    floor[grass & (np.hypot(u,forward-mound)<2)] = colour('b78158')
    lines=(forward>=0)&(abs(forward-abs(u))<.67)
    floor[(r<edge)&lines] = colour('dbd9b0')
    for ex,ey in ((0.,0.),(baselength,0.),(0.,baselength),(baselength,baselength)):
        floor[(abs(first_axis-ex)<.85)&(abs(third_axis-ey)<.85)] = colour('f8eec9')
    floor[(abs(forward-mound)<.6)&(abs(u)<1)] = colour('e2d4af')
    # Anchor both yellow poles at the mapped end of their white foul line.
    old_pole = np.all(v[3:11,...,:3] == colour('f1c36b')[:3],axis=-1)
    v[3:11][old_pole] = 0
    for pole_x, pole_y in (outfield[0],outfield[-1]):
        pole = np.hypot(u-pole_x,d-pole_y) < .92
        v[3:11,pole] = colour('f1c36b')
    # Preserve the clear opening. A separate lower chord and alternating steel
    # diagonals hang below the shallow barrel vault's already-modelled fascia.
    roof_front=(abs(d+7.4)<1.05)&(abs(u)<64)
    ztop=np.rint(28+20*np.sqrt(np.maximum(0,1-(u/71)**2))+1.5).astype(int)
    for z in range(27,v.shape[0]):
        drop=ztop-z
        phase=np.abs((u+63)%12-6)/6
        shape=roof_front & (drop>=3)&(drop<=7)
        v[z,shape]=0
        v[z,shape & (drop==7)] = colour('80939c')
        v[z,shape & (abs(drop-(3+4*phase))<.76)] = colour('708790')
    return v


def refine(key, volume):
    """Return revised source voxels and any additional emissive material colours."""
    if key=='station':
        materials = (GLASS_LAMP, PLATFORM_LAMP, *GLASS_REFLECTIONS, *COLUMN_WASH)
        return _station(volume), tuple(tuple(bytes.fromhex(c)) for c in materials)
    if key=='stadium':
        return _stadium(volume), ()
    return volume, ()

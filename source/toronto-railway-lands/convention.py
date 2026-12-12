"""Metro Toronto Convention Centre street-level exterior models at dusk.

Both voxel arrays use east +x, south +y. The surface outline comes from OSM
and the wings of the North complex follow the subdivided City massing layer.
The loading elevation, bays, mechanical roof groups and colours are simplified.
North uses 1.55 metres/pixel and South uses 1.0 metre/pixel.

Sources:
https://www.mtccc.com/facility/rooms-and-spaces/exhibit-halls/
https://bharchitects.com/en/project/metro-toronto-convention-centre-south-building/
https://www.heritagetoronto.org/explore/toronto-rail-lands-history-tour/metro-toronto-convention-centre/
https://www.oxfordproperties.com/lease/office/277-front-office-retail
https://www.openstreetmap.org/way/32023077
https://www.openstreetmap.org/way/34320520
https://gis.toronto.ca/arcgis/rest/services/cot_geospatial3/MapServer/2
"""
from functools import lru_cache
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw


DATA = Path(__file__).resolve().parent / 'survey'
WARM = 'efc58d'
COOL = '92d1df'
EMITTERS = tuple(tuple(bytes.fromhex(h)) for h in (WARM, COOL, 'f5dbac'))


def rgba(h):
    return (*bytes.fromhex(h), 255)


class Surface:
    def __init__(self, key, scale):
        ring = np.asarray(json.loads((DATA/'landmarks.json').read_text())[key]['lonlat'])
        self.origin = ring.mean(0)
        self.scale = scale
        self.m_per_degree = np.array((111319.49*np.cos(np.deg2rad(self.origin[1])), -111130.0))
        world = (ring-self.origin)*self.m_per_degree
        self.low = np.floor(world.min(0)/scale)*scale - 3*scale
        self.size = tuple((np.ceil((world.max(0)-self.low)/scale).astype(int)+4).tolist())
        self.outline = self.mask([ring])
        y,x = np.indices(self.outline.shape)
        wx = self.low[0] + x*scale
        wy = self.low[1] + y*scale
        a = np.deg2rad(16)
        c,s = np.cos(a),np.sin(a)
        local_x = world[:,0]*c - world[:,1]*s
        local_y = world[:,0]*s + world[:,1]*c
        self.u = wx*c - wy*s - local_x.min()+5
        self.d = wx*s + wy*c - local_y.min()+5

    def mask(self, rings):
        image = Image.new('1',self.size)
        pen = ImageDraw.Draw(image)
        for i, ring in enumerate(rings):
            xy = ((np.asarray(ring)-self.origin)*self.m_per_degree-self.low)/self.scale
            pen.polygon([tuple(p) for p in np.rint(xy).astype(int)], fill=(i==0))
        return np.asarray(image,dtype=bool)

    def city_subparts(self):
        records = json.loads((DATA/'buildings.json').read_text())['features']
        for part in records:
            p = part['properties']
            if p['BUILDINGID'] != 461080 or not (0 < p['DERIVED_HEIGHT'] < 100):
                continue
            geom = part['geometry']
            groups = geom['coordinates'] if geom['type']=='MultiPolygon' else [geom['coordinates']]
            area = np.logical_or.reduce([self.mask(rings) for rings in groups]) & self.outline
            if area.any():
                yield float(p['DERIVED_HEIGHT']), area


def slab(v, z0, z1, mask, color):
    v[z0:z1,mask,:] = rgba(color)


def face(v, z, mask, color):
    v[z,mask] = rgba(color)


def inner(mask):
    return np.logical_and.reduce((mask, np.roll(mask,1,0), np.roll(mask,-1,0),
                                  np.roll(mask,1,1), np.roll(mask,-1,1)))


@lru_cache(maxsize=1)
def north():
    site = Surface('mtcc_north',1.55)
    ink = site.outline
    u,d = site.u,site.d
    v = np.zeros((57,*ink.shape,4),np.uint8)
    slab(v,0,10,ink,'677382')
    # The exhibit roof and uninterrupted back-of-house frontage track the rails.
    hall = ink & (d>=25)
    slab(v,10,16,hall,'818995')
    face(v,15,hall,'8892a0')
    face(v,16,hall & ~inner(hall),'a2aab3')
    for z in (3,7,10,14):
        face(v,z,hall & (d>82),'6c7989')
    for ux in (65,88,113,142,162,184,206):
        doors=(np.abs(u-ux)<3.3)&(d>91)&ink
        slab(v,2,6,doors,'445261')
        face(v,5,doors,'8c969e')

    # North lobby glass folds upward from Front Street to meet the hall.
    lobby = ink & (u>48)&(u<246)&(d<34)
    glass = lobby & (u%7.0>1.0)
    for z in range(1,17):
        setbacks = 15 + max(0,z-8)*1.4
        current = lobby & (d>=setbacks)
        face(v,z,current,'71828e')
        pane = current & glass & (z%4!=0)
        face(v,z,pane,'497085')
        face(v,z,pane & ((u//7).astype(int)%5<2),'6892a2')
        face(v,z,pane & (z<7)&((u//7).astype(int)%3!=0),WARM)
        face(v,z,current & ~inner(current) & (d<=setbacks+2),'89a1a8' if z>7 else '84959f')
    for ux in (96,116,136):
        # Three sloping projecting steel-and-glass bays in the public facade.
        for z in range(5,19):
            near = 12 + (z-5)*1.15
            glazed = (u>ux-8)&(u<ux+8)&(d>=near)&(d<33)
            face(v,z,glazed,'5b7a89')
            face(v,z,glazed & (d<near+2),'7795a4' if z%3 else 'a3abb0')
            face(v,z,glazed & (np.abs(u-ux)>6.3),'bcc2c4')
        cap=(np.abs(u-ux)<9)&(d>24)&(d<34)
        face(v,18,cap,'b9c0c1')
    canopy=(u>65)&(u<170)&(d>=12)&(d<21)
    slab(v,5,7,canopy,'a6afaf')
    face(v,7,canopy,'78909f')
    for ux in (74,89,104,119,134,149,164):
        post=(np.abs(u-ux)<1.10)&(d>12)&(d<14.1)
        slab(v,0,5,post,'9a9fa0')

    # North-up aerial imagery shows long transverse exhibit-roof bays and a
    # lighter, narrow service strip at the tracks. Two boxes interrupt that strip.
    exhibit=hall & (u>49)&(u<245)&(d<82)&(d>28)
    face(v,16,exhibit,'878b93')
    face(v,16,exhibit & ((u-49)%18<1.45),'b5b6b2')
    face(v,16,exhibit & ((u-49)%18>16.2),'71808b')
    service=hall & (d>=82)&(d<96)
    face(v,16,service,'b0b1ab')
    for ux,dy,w in ((102,86,11),(164,86,11)):
        mech=(np.abs(u-ux)<w/2)&(np.abs(d-dy)<4.5)&hall
        slab(v,16,18,mech,'63717d')
        face(v,18,mech,'a0a7a8')
        face(v,18,mech & ((u-ux+w)%5<2),'78898f')

    # East hotel and west office share the podium. The outline record for the
    # entire complex aggregates unrelated heights; use its individual polygons.
    skyline=np.zeros(ink.shape,dtype=int)
    for meters,area in site.city_subparts():
        skyline[area]=np.maximum(skyline[area],round(meters/site.scale))
    for z in range(16,56):
        mask=skyline>z
        office=mask&(u<65)
        hotel=mask&(u>211)
        face(v,z,office,'928f8d')
        if z%3<2:
            face(v,z,office,'415d70')
            face(v,z,office & (((u+d*.6)//6).astype(int)%5==0),'8da2a3')
        face(v,z,hotel,'b7ac94')
        # Curtain-wall strips in the west office; punched rooms on the diagonal hotel.
        col=np.floor((u*.70+d*.72)/3.9).astype(int)
        glazed=((u*.70+d*.72)%3.9<2.4) & ((d-u*.21)%7.2<6.3)
        if z%3<2:
            face(v,z,hotel & glazed,'5e686d')
            face(v,z,hotel & glazed & ((col*7+z//3*3)%19<4),'d5af80')
        terrace = mask & (skyline==z+1)
        face(v,z,terrace,'79838a')
        face(v,z,terrace & ~inner(mask),'c3baaa')
    v.flags.writeable=False
    return v


@lru_cache(maxsize=1)
def south():
    site=Surface('mtcc_south',1.0)
    ink,u,d=site.outline,site.u,site.d
    v=np.zeros((24,*ink.shape,4),np.uint8)
    slab(v,0,2,ink,'83909a')
    # Linear rooms link the circular west atrium to the eastern passage.
    wing=ink & (d<26)
    slab(v,2,14,wing,'a8aeb0')
    for z in (3,4,5,8,9,10,11):
        face(v,z,wing,'456476')
        face(v,z,wing & (u%5>1.4),'537b87')
        face(v,z,wing & (u%15<3.8),'8ca9a5')
        if z<6:
            face(v,z,wing & (u>29)&(u<58)&(u%5>1.2),WARM)
    face(v,13,wing,'84959d')
    face(v,14,wing & ~inner(wing),'d1d0c2')
    attic=(u>74)&(u<91)&(d>6)&(d<14)&wing
    slab(v,14,17,attic,'89969b')
    face(v,17,attic,'bac3c2')

    r=np.hypot(u-21.7,(d-23.5)*1.02)
    theta=np.arctan2(d-23.5,u-21.7)
    drum=(r<=17.4)&ink
    mullion=((theta/(2*np.pi)*21)%1<.15)
    for z in range(2,18):
        face(v,z,drum,'71a6af')
        face(v,z,drum & ((u*.36+d)%12<4.5),'5b899b')
        face(v,z,drum & (d>22)&(d<35)&(z<8),'c8b193')
        face(v,z,drum & mullion,'c4c5b8')
        if z in (3,8,13,17):
            face(v,z,drum,'c5c8c4')
    for z in range(18,22):
        # Clerestory turns the semicircular glass face toward Bremner. The flat
        # rear part rejoins the rectangular roof of the SkyWalk connection.
        roof=(r < (16.9-(z-18)*1.75)) & ink
        face(v,z,roof,'89969c')
        face(v,z,roof & (d>23),'70919b')
        face(v,z,roof & (d>23) & ((u%4<.90)|(d%6<1.1)),'adc2c3')
        face(v,z,roof & (r>16-(z-18)*1.75),'cbd0c7')

    # The lower semicircular ceremonial canopy wraps the street-facing edge.
    apron=ink & (r>16.7)&(r<27.5)&(d>31.7)
    for z in range(2,7):
        posts=apron & (r>23.8)&(((theta/(2*np.pi)*16)%1)<.23)
        face(v,z,posts,'bec6c4')
    face(v,7,apron,'8ca0a7')
    face(v,8,apron,'a5b4b7')
    for z in range(9,15):
        purlin=apron & (((theta/(2*np.pi)*16)%1)<.16) & (r < 27.5-(z-9)*1.4)
        face(v,z,purlin,'d1d0c3')
    v.flags.writeable=False
    return v

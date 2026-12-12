"""Collect the larger Toronto Harbour surface extract, in local integral metres."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from district_ground import local, LON_METRES, LAT_METRES, ORIGIN, SURVEY

EXTENT = (-2550, -2400, 2750, 2450)
GIS = 'https://gis.toronto.ca/arcgis/rest/services/'
LAYERS = {'water':'cot_geospatial3/MapServer/16', 'roads':'cot_geospatial/MapServer/2',
          'rail':'cot_geospatial/MapServer/13', 'woods':'cot_geospatial3/MapServer/9'}
FIELDS = {'water':'WATERBODY_NAME','roads':'LINEAR_NAME_FULL,FEATURE_CODE_DESC',
          'rail':'LINEAR_NAME_FULL','woods':'OBJECTID'}
GREENS = 'https://ckan0.cf.opendata.inter.prod-toronto.ca/dataset/9a284a84-b9ff-484b-9e30-82f22c1780b9/resource/7a26629c-b642-4093-b33c-a5a21e4f3d22/download/green-spaces-4326.geojson'
# The southern belt includes Billy Bishop Airport, Toronto Islands, and mainland marinas.
DOCK_BBOXES = [(w,s,w+.018,s+.014) for w in (-79.421,-79.403,-79.385,-79.367)
               for s in (43.618,43.632)]
def read_url(url):
    with urlopen(Request(url,headers={'User-Agent':'Toronto-Railway-Lands-art-study/1.0'}),timeout=65) as response:
        return response.read()

def path_metres(path):
    out=[]
    for p in path:
        a=tuple(round(c) for c in local(p))
        if not out or a!=out[-1]:out.append(a)
    return out

def near(path):
    l,t,r,b=EXTENT
    x,y=zip(*path)
    return max(x)>l-30 and min(x)<r+30 and max(y)>t-30 and min(y)<b+30

def bbox():
    l,t,r,b=EXTENT
    return ','.join(str(c) for c in (ORIGIN[0]+l/LON_METRES,ORIGIN[1]-b/LAT_METRES,
                                      ORIGIN[0]+r/LON_METRES,ORIGIN[1]-t/LAT_METRES))
def features(key):
    if key=='parks':return json.loads(read_url(GREENS))['features']
    all_features=[]
    params=dict(f='geojson',inSR=4326,outSR=4326,geometry=bbox(),geometryType='esriGeometryEnvelope',
                spatialRel='esriSpatialRelIntersects',where='1=1',outFields=FIELDS[key],
                orderByFields='OBJECTID',resultRecordCount=1000,geometryPrecision=6,
                maxAllowableOffset=.000008)
    while True:
        params['resultOffset']=len(all_features)
        data=json.loads(read_url(GIS+LAYERS[key]+'/query?'+urlencode(params)))
        batch=data['features'];all_features.extend(batch)
        if len(batch)<1000:break
    return all_features

def get_layer(key):
    output=[]
    for f in features(key):
        if not f.get('geometry'):continue
        geometry=f['geometry'];kind=geometry['type'];p=f['properties']
        geom=geometry['coordinates']
        if kind in ('Polygon','LineString'):geom=[geom]
        for part in geom:
            if kind in ('Polygon','MultiPolygon'):
                # Reject distant polygons cheaply before converting the detailed city parks layer.
                ring=part[0]
                bounds=[local((min(q[0] for q in ring),max(q[1] for q in ring))),
                        local((max(q[0] for q in ring),min(q[1] for q in ring)))]
                if not near(bounds):continue
                rings=[path_metres(r) for r in part];rings=[r for r in rings if len(r)>3]
                if rings:output.append([p.get('WATERBODY_NAME','') or '',rings])
            else:
                path=path_metres(part)
                if len(path)<2 or not near(path): continue
                output.append([p.get('LINEAR_NAME_FULL') or '',p.get('FEATURE_CODE_DESC') or '',path])
    print(key,len(output),flush=True)
    return key,output

def dock_tile(item):
    i,bounds=item
    name=Path('/tmp')/f'tor-harbour-docks-{i}.osm'
    if not name.exists():
        args=urlencode({'bbox':','.join(str(round(v,6)) for v in bounds)})
        content=read_url('https://api.openstreetmap.org/api/0.6/map?'+args)
        name.write_bytes(content)
    root=ElementTree.parse(name).getroot()
    nodes={n.get('id'):(float(n.get('lon')),float(n.get('lat'))) for n in root.findall('node')}
    result={}
    for w in root.findall('way'):
        tags={v.get('k'):v.get('v') for v in w.findall('tag')}
        kind=tags.get('aeroway') or tags.get('man_made','')
        if kind not in ('pier','breakwater','groyne','runway','taxiway','apron','aerodrome','helipad'):continue
        coords=path_metres([nodes[n.get('ref')] for n in w.findall('nd')])
        if len(coords)>1 and near(coords):result[w.get('id')]=[kind,tags.get('ref') or '',coords]
    return result

def main():
    with ThreadPoolExecutor(4) as workers:
        pending={k:workers.submit(get_layer,k) for k in (*LAYERS,'parks')}
        marine=list(workers.map(dock_tile,enumerate(DOCK_BBOXES)))
        data=dict(f.result() for f in pending.values())
    ways={}
    for tile in marine:ways.update(tile)
    data['marine']=[ways[k] for k in sorted(ways,key=int)]
    data['extent']=EXTENT
    data['sources']={'city':{k:GIS+layer for k,layer in LAYERS.items()},'green_spaces':GREENS,
        'marine':'© OpenStreetMap contributors, ODbL, https://www.openstreetmap.org/copyright'}
    path=SURVEY/'waterfront.json'
    path.write_text(json.dumps(data,separators=(',',':')))
    print('marine',len(ways),'total bytes',path.stat().st_size,flush=True)
if __name__=='__main__':main()

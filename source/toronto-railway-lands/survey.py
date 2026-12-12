"""Refresh the small Toronto basemap extract used in the Railway Lands proof."""
import concurrent.futures
import json
from pathlib import Path
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'survey'
BBOX = (-79.3964, 43.6381, -79.3766, 43.6479)
CITY = 'https://gis.toronto.ca/arcgis/rest/services/'
LAYERS = {
    'buildings': ('cot_geospatial3/MapServer/2', 'BUILDINGID,SUBTYPE_DESC,DERIVED_HEIGHT'),
    'streets': ('cot_geospatial/FeatureServer/2', 'LINEAR_NAME_FULL,FEATURE_CODE_DESC'),
    'rail': ('cot_geospatial/FeatureServer/13', 'LINEAR_NAME_FULL'),
}
LANDMARKS = {
    'tower':32742038, 'stadium':7969701, 'station':14744491, 'hotel':31728160,
    'aquarium':197447638, 'roundhouse':24008403, 'turntable':179490240,
    'mtcc_north':32023077, 'mtcc_south':34320520, 'cbc':7969162,
    'park':197447516, 'concert':141694015, 'simcoe':32742066,
}

def get(url):
    request = urllib.request.Request(url, headers={'User-Agent':'Toronto Railway Lands art study/1.0'})
    with urllib.request.urlopen(request,timeout=60) as res:
        return res.read()

def save(name, data):
    path=DATA/(name+'.json')
    text=json.dumps(data,ensure_ascii=False,separators=(',',':'))
    path.with_suffix('.tmp').write_text(text)
    path.with_suffix('.tmp').replace(path)

def city_extract(item):
    name,(layer,fields)=item
    params={'f':'geojson','geometry':','.join(map(str,BBOX)),'inSR':4326,
            'outSR':4326,'geometryType':'esriGeometryEnvelope','spatialRel':'esriSpatialRelIntersects',
            'where':'1=1','outFields':fields,'geometryPrecision':7,'orderByFields':'OBJECTID',
            'resultRecordCount':2000}
    features=[]
    while True:
        params['resultOffset']=len(features)
        data=json.loads(get(CITY+layer+'/query?'+urllib.parse.urlencode(params)))
        batch=data['features']
        features.extend(batch)
        if len(batch)<params['resultRecordCount']:
            break
    save(name,{'type':'FeatureCollection','features':features})
    print(name,len(features))

def osm_extract(raw=None):
    root=ET.fromstring(raw or get('https://api.openstreetmap.org/api/0.6/map?bbox='+','.join(map(str,BBOX))))
    nodes={n.get('id'):[float(n.get('lon')),float(n.get('lat'))] for n in root.findall('node')}
    names={str(v):k for k,v in LANDMARKS.items()}
    selected={}
    transport=[]
    for w in root.findall('way'):
        tags={t.get('k'):t.get('v') for t in w.findall('tag')}
        kind=None
        if tags.get('railway')=='rail' and tags.get('tunnel') not in ('yes','building_passage'):
            kind='track'
        if tags.get('name','').casefold()=='skywalk' and tags.get('highway') in ('footway','corridor','steps'):
            kind='skywalk'
        if kind:
            transport.append({'kind':kind, 'osm_way':int(w.get('id')),
                              'lonlat':[nodes[p.get('ref')] for p in w.findall('nd')]})
        key=names.get(w.get('id'))
        if not key: continue
        selected[key]={'osm_way':int(w.get('id')),'name':tags.get('name','Turntable'),
                       'lonlat':[nodes[p.get('ref')] for p in w.findall('nd')]}
    if set(selected)!=set(LANDMARKS):
        raise ValueError('Landmark reference has changed')
    save('landmarks',selected)
    save('rail_detail',transport)

if __name__=='__main__':
    DATA.mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as workers:
        list(workers.map(city_extract,LAYERS.items()))
    osm_extract()

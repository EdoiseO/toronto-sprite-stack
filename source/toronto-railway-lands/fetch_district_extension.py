"""Refresh the surrounding Toronto roof survey used by the full-frame orbit."""
from concurrent.futures import ThreadPoolExecutor
import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from district_blocks import DATA, DX, DY, ORIGIN

LAYER = 'https://gis.toronto.ca/arcgis/rest/services/cot_geospatial3/MapServer/2'
EXTENT = (-2100, -2170, 2500, 1450)


def request(**params):
    url = LAYER + '/query?' + urlencode(params)
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent': 'Toronto Railway Lands art study/1.0'}),timeout=60) as response:
                result = json.load(response)
            if 'error' in result:
                raise RuntimeError(result['error'])
            return result
        except (OSError, RuntimeError):
            if attempt == 2:
                raise


def compact(lonlat):
    lon, lat = lonlat[:2]
    return [round((lon-ORIGIN[0])*DX), round((ORIGIN[1]-lat)*DY)]


def read_batch(ids):
    features = request(f='geojson', objectIds=','.join(map(str, ids)), outSR=4326,
                       outFields='OBJECTID,BUILDINGID,DERIVED_HEIGHT', geometryPrecision=7)['features']
    result = []
    if {feature['properties']['OBJECTID'] for feature in features} != set(ids):
        raise RuntimeError('Missing roof survey records in a requested batch')
    for feature in features:
        fields = feature['properties']
        if fields['BUILDINGID'] is None:
            continue
        geom = feature['geometry']
        polygons = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
        rings = [[[compact(point) for point in ring] for ring in polygon] for polygon in polygons]
        result.append([fields['OBJECTID'], fields['BUILDINGID'], round(fields['DERIVED_HEIGHT'], 1), rings])
    return result


def main():
    left, top, right, bottom = EXTENT
    bbox = [ORIGIN[0]+left/DX, ORIGIN[1]-bottom/DY, ORIGIN[0]+right/DX, ORIGIN[1]-top/DY]
    ids = request(f='json', where="SUBTYPE_DESC='Building Outline' AND DERIVED_HEIGHT >= 3.8",
                  geometry=','.join(f'{v:.8f}' for v in bbox), inSR=4326, geometryType='esriGeometryEnvelope',
                  spatialRel='esriSpatialRelIntersects', returnIdsOnly='true')['objectIds']
    ordered = sorted(set(ids))
    batches = [ordered[i:i+200] for i in range(0, len(ordered), 200)]
    with ThreadPoolExecutor(max_workers=5) as workers:
        rows = [row for batch in workers.map(read_batch, batches) for row in batch]
    output = {'source':LAYER, 'licence':'Open Government Licence – Toronto', 'origin_wgs84':ORIGIN,
              'bounds_metres_east_south':EXTENT, 'fields':['OBJECTID', 'BUILDINGID', 'DERIVED_HEIGHT_m', 'multipolygon_rings_metres_east_south'],
              'roofs': sorted(rows)}
    destination = DATA/'district_extension.json'
    temp = destination.with_suffix('.tmp')
    temp.write_text(json.dumps(output,separators=(',',':')))
    temp.replace(destination)
    print(f'{len(rows)} roof records, {len({r[1] for r in rows})} building identifiers',flush=True)


if __name__ == '__main__':
    main()

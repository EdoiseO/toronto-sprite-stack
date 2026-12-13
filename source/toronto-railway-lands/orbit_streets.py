"""Project the named centreline segments already drawn in the orbit texture.

OSM and City of Toronto, see ORBIT-MAP.md. The text index is a visual aid for
inspecting a selected street across rooflines and bridges, without routing.
"""
from collections import defaultdict
import json
import math
from pathlib import Path

from district_ground import road_data
from orbit_map import street_segments


def name_of(name):
    if name.startswith('F G Gardiner Xy'):
        return 'Gardiner Expressway'
    words={'St':'Street','Blvd':'Boulevard','Ave':'Avenue','Av':'Avenue','Rd':'Road',
           'Crt':'Court','Sq':'Square','Cres':'Crescent','W':'West','E':'East','Dr':'Drive'}
    return ' '.join(words.get(word,word) for word in name.split())


def streets():
    lines=defaultdict(dict)
    def include(name,z,path):
        if not name or 'Ramp' in name or name in {'Daycare Drop Off','Lakeshore W Gardiner'}:
            return
        name=name_of(name)
        for a,b in zip(path,path[1:]):
            pa,pb=sorted(tuple(round(v) for v in p) for p in (a,b))
            if pa==pb or max(map(abs,pa+pb))>1730:
                continue
            lines[name][pa,pb]=z

    for name,width,deck,_,path in road_data():
        if width>=6:
            include(name,10 if deck else 0,path)
    for name,_,path in street_segments():
        include(name,0,path)
    result={}
    for name,paths in sorted(lines.items()):
        parts=[(*a,*b,z) for (a,b),z in paths.items()]
        length=sum(math.dist(a,b) for a,b in paths)
        if length<12:
            continue
        # Fit a useful stretch to the viewport even for a long arterial.
        # Centre on the closest surveyed segment to the midpoint of the bounds.
        points=[p for pair in paths for p in pair]
        x,y=[(min(k)+max(k))/2 for k in zip(*points)]
        midpoints=[(round((a+c)/2),round((b+d)/2),z) for a,b,c,d,z in parts]
        focus=min(midpoints,key=lambda p:math.hypot(x-p[0],y-p[1]))
        result[name]=[focus,*parts]
    return result


def save_streets(output):
    data=streets()
    dest=output/'streets.json'
    dest.write_text(json.dumps(data,separators=(',',':'),ensure_ascii=False)+'\n',encoding='utf8')
    print(len(data),'named streets and drives')


if __name__=='__main__':
    save_streets(Path(__file__).resolve().parents[2]/'clock/data')

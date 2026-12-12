"""North-up study. Longitudes and latitudes are projected onto a local metric plane."""
import json
import math
from PIL import Image, ImageDraw
from graphics import ROOT,OUT,PAPER,INK,MUTED,GOLD,SKY,LINE,font

DATA=ROOT/'survey'
W,H=1178,846
LEFT,TOP=-79.39232,43.64736
LAT_M=111102.
LON_M=111319.49*math.cos(math.radians(43.643))
PX_M=.999
KEYS=(
    ('tower','CN Tower','Three legs, two observation levels'),
    ('stadium','Rogers Centre','Retractable roof and open bowl'),
    ('station','Union Station','Front Street portico and train shed'),
    ('aquarium','Ripley’s Aquarium','Folded roof beside the tower'),
    ('roundhouse','John Street Roundhouse','Radial stalls around the turntable'),
    ('hotel','Fairmont Royal York','Château roof opposite the station'),
    ('mtcc_north','Convention Centre North','Long frontage on Front Street'),
    ('mtcc_south','Convention Centre South','Above-ground entrance pavilion'),
    ('cbc','Canadian Broadcasting Centre','Front and John streets'),
    ('concert','Roy Thomson Hall','Curved hall on Simcoe Street'),
)
WARM='#efbd7b'
TEAL='#9cd4cb'
SITE_COLORS={'tower':'#a36969','stadium':'#657685','station':'#a29278',
    'aquarium':'#487783','roundhouse':'#966e57','hotel':'#8b7c74',
    'mtcc_north':'#5b7577','mtcc_south':'#5b7577','cbc':'#51627b','concert':'#64768c'}

def read(name): return json.loads((DATA/(name+'.json')).read_text())
def xy(p): return (round((p[0]-LEFT)*LON_M*PX_M),round((TOP-p[1])*LAT_M*PX_M))

def line_paths(f):
    return [f['geometry']['coordinates']] if f['geometry']['type']=='LineString' else f['geometry']['coordinates']

def geo_center(pts):
    # Choose the centre of the enclosing bounds for the label; polygons can have concavities.
    x,y=zip(*pts)
    return (min(x)+max(x))/2,(min(y)+max(y))/2

def road_label(im,street,target,features,label):
    px,py=xy(target)
    best=None
    for f in features:
        if f['properties']['LINEAR_NAME_FULL']!=street: continue
        for path in line_paths(f):
            pts=[xy(p) for p in path]
            for a,b in zip(pts,pts[1:]):
                dx,dy=b[0]-a[0],b[1]-a[1]
                sq=dx*dx+dy*dy
                if sq<5: continue
                t=max(0,min(1,((px-a[0])*dx+(py-a[1])*dy)/sq))
                x,y=(a[0]+dx*t,a[1]+dy*t)
                score=(x-px)**2+(y-py)**2
                if best is None or score<best[0]: best=(score,x,y,math.degrees(math.atan2(dy,dx)))
    if not best: return
    _,x,y,angle=best
    if angle>90: angle-=180
    if angle< -90: angle+=180
    f=font(15,'bold')
    stamp=Image.new('RGBA',(round(f.getlength(label))+18,26))
    ImageDraw.Draw(stamp).text((stamp.width/2,13),label,fill='#e2d9c8',font=f,anchor='mm',stroke_width=2,stroke_fill='#263440')
    stamp=stamp.rotate(-angle,Image.Resampling.BICUBIC,expand=True)
    im.paste(stamp,(round(x-stamp.width/2),round(y-stamp.height/2)),stamp)

def make():
    buildings,streets,rail=(read(n)['features'] for n in ('buildings','streets','rail'))
    transport,sites=read('rail_detail'),read('landmarks')
    m=Image.new('RGB',(W,H),'#202e38'); d=ImageDraw.Draw(m)
    for f in buildings:
        geom=f['geometry']; polys=[geom['coordinates']] if geom['type']=='Polygon' else geom['coordinates']
        height=max(f['properties'].get('DERIVED_HEIGHT') or 0,0)
        col=('#35424b','#3e4a53','#48515b','#515966')[sum(height>h for h in (24,65,125))]
        for rings in polys:
            for i,ring in enumerate(rings):
                d.polygon([xy(p) for p in ring], fill=col if i==0 else '#202e38',outline='#273640')
    d.polygon([xy(p) for p in sites['park']['lonlat']],fill='#2c4d4a',outline='#44665e')
    widths={'Expressway':11,'Expressway Ramp':5,'Major Arterial':9,'Minor Arterial':7,'Collector':6,'Local':4,'Laneway':2,'Major Arterial Ramp':4,'Other':3}
    for f in streets:
        width=widths.get(f['properties']['FEATURE_CODE_DESC'])
        if width:
            for path in line_paths(f):
                pts=[xy(p) for p in path]; d.line(pts,fill='#17262e',width=width+3); d.line(pts,fill='#647078',width=width)
    for f in rail:
        for path in line_paths(f): d.line([xy(p) for p in path],fill='#82775f',width=3)
    for tr in transport:
        if tr['kind']=='track': d.line([xy(p) for p in tr['lonlat']],fill='#ac9570',width=1)
    for k,_,_ in KEYS:
        ring=[xy(p) for p in sites[k]['lonlat']]
        d.polygon(ring,fill=SITE_COLORS[k]); d.line(ring,fill='#d3c0a4',width=2)
    circ=[xy(p) for p in sites['turntable']['lonlat']]
    d.polygon(circ,fill='#34504f',outline='#b1a589')
    for tr in transport:
        if tr['kind']=='skywalk': d.line([xy(p) for p in tr['lonlat']],fill='#94d8d2',width=4)
    for st,loc,label in (
        ('Front St W',(-79.3897,43.6440),'FRONT ST W'),
        ('Bremner Blvd',(-79.3882,43.6408),'BREMNER BLVD'),
        ('Bay St',(-79.3787,43.64548),'BAY ST'),
        ('York St',(-79.38165,43.64265),'YORK ST'),
        ('Lower Simcoe St',(-79.38326,43.64129),'LOWER SIMCOE ST'),
        ('Wellington St W',(-79.38787,43.64582),'WELLINGTON ST W'),
        ('Lake Shore Blvd W',(-79.38615,43.63988),'LAKE SHORE BLVD W')):
        road_label(m,st,loc,streets,label)
    for i,(k,_,_) in enumerate(KEYS,1):
        x,y=xy(geo_center(sites[k]['lonlat']))
        if k=='station': x,y=xy((-79.38055,43.64507))
        if k=='roundhouse': x,y=xy((-79.38612,43.64077))
        color=WARM if i<=3 else TEAL
        d.ellipse((x-15,y-15,x+15,y+15),fill='#13222d',outline=color,width=2)
        d.text((x,y),str(i),font=font(15,'bold'),fill=color,anchor='mm')
    # Orientation and true-distance reference stay on the mapped ground.
    d.rounded_rectangle((20,18,68,83),8,fill='#1a2a36')
    d.polygon(((44,28),(36,53),(44,49),(51,53)),fill='#eee6d3')
    d.text((44,68),'N',font=font(14,'bold'),fill='#eee6d3',anchor='mm')
    x,y=27,H-30
    d.rounded_rectangle((x-10,y-28,x+121,y+9),6,fill='#1a2a36')
    d.text((x,y-11),'100 m',font=font(14,'bold'),fill='#eee6d3',anchor='ls')
    d.line((x,y,x+round(100*PX_M),y),fill='#eee6d3',width=3)
    for x1 in (x,x+round(100*PX_M)): d.line((x1,y-4,x1,y+2),fill='#eee6d3',width=2)

    page=Image.new('RGB',(1652,1080),PAPER); p=ImageDraw.Draw(page)
    p.text((40,24),'TORONTO   /   RAILWAY LANDS',font=font(19,'bold'),fill=MUTED)
    p.text((37,52),'From the dome to Front Street',font=font(60,'title'),fill=INK)
    page.paste(m,(40,141)); sx=1246
    p.text((sx,145),'Landmark key',font=font(34,'title'),fill=INK)
    for i,(k,name,desc) in enumerate(KEYS,1):
        y=212+(i-1)*65; color='#9a592d' if i<=3 else '#326b6c'
        p.text((sx,y),f'{i:02}',font=font(17,'mono'),fill=color,anchor='lm')
        p.text((sx+42,y),name,font=font(19,'bold'),fill=INK,anchor='lm')
        p.text((sx+42,y+24),desc,font=font(15),fill=MUTED,anchor='lm')
    y=885; p.line((sx,y,1608,y),fill=LINE,width=1)
    for i,(name,col) in enumerate((('Surface rail tracks','#a28b63'),('Mapped SkyWalk segments','#49a39d'),('Roundhouse Park','#43685a'))):
        yy=y+20+i*28; p.line((sx,yy+7,sx+28,yy+7),fill=col,width=5); p.text((sx+39,yy-3),name,font=font(16),fill=MUTED)
    p.line((40,1010,1612,1010),fill=LINE,width=1)
    p.text((40,1027),'Contains information licensed under the Open Government Licence – Toronto.  •  © OpenStreetMap contributors (ODbL).',font=font(16),fill=MUTED)
    p.text((1612,1027),'North up  /  Local metric projection',font=font(16),fill=MUTED,anchor='ra')
    OUT.mkdir(exist_ok=True); page.save(OUT/'District map.png',optimize=True)

if __name__=='__main__': make()

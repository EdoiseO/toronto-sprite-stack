"""Printable rail movements in the Toronto Railway Lands film.

All highlighted paths are sampled on the same oriented Track used for the car
bodies. The dashed return track overlays VIA where the film shares that rail.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw

from district_ground import local,read,road_data
from district_trains import (GO,VIA,UP_IN,UP_OUT,GO_ARRIVE,VIA_ARRIVE,
                             UP_ARRIVE,UP_DWELL,track)
from graphics import ROOT,PAPER,INK,MUTED,font

W,H=1808,876
LEFT,TOP,ZOOM=-545.,-424.,1.30
GO_COL='#247459'
VIA_COL='#a85423'
UP_COL='#665089'
MAP_PAPER='#f3f0e6'
BLOCK='#e3e0d4'
PARK='#cddabf'
STATION='#bbad91'
RULE='#aab0a2'


def xy(p):
    return (round((p[0]-LEFT)*ZOOM),round((p[1]-TOP)*ZOOM))


def pts(path):
    return [xy(p) for p in path]


def line_label(im,label,road,near):
    # Find the nearest surveyed segment of the named street for the lettering.
    p=np.array(near);best=None
    for name,_,_,_,path in road_data():
        if name!=road:continue
        for aa,bb in zip(path,path[1:]):
            a,b=np.asarray(aa),np.asarray(bb);v=b-a
            norm=float(v@v)
            if norm<3:continue
            u=float(np.clip(((p-a)@v)/norm,0,1));q=a+u*v
            score=float(np.sum((q-p)**2))
            if best is None or score<best[0]:best=(score,q,math.degrees(math.atan2(v[1],v[0])))
    if best is None:return
    _,q,angle=best
    if angle>90:angle-=180
    if angle<-90:angle+=180
    f=font(15,'bold');label_im=Image.new('RGBA',(round(f.getlength(label))+12,26))
    ImageDraw.Draw(label_im).text((label_im.width/2,13),label,font=f,anchor='mm',fill='#647477',
                                  stroke_width=2,stroke_fill=MAP_PAPER)
    label_im=label_im.rotate(-angle,Image.Resampling.BICUBIC,expand=True);x,y=xy(q)
    im.paste(label_im,(round(x-label_im.width/2),round(y-label_im.height/2)),label_im)


def land():
    im=Image.new('RGB',(W,H),MAP_PAPER);d=ImageDraw.Draw(im)
    for f in read('buildings')['features']:
        g=f['geometry'];polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
        for rings in polys:
            for i,r in enumerate(rings):
                d.polygon(pts([local(ll) for ll in r]),fill=BLOCK if i==0 else MAP_PAPER,outline='#d2cfc1')
    detail=read('ground_detail')
    for poly in detail['greens']:
        d.polygon(pts(poly),fill=PARK,outline='#c3d1b6')
    for _,width,fly,_,path in road_data():
        if fly: continue
        if width>=7: d.line(pts(path),fill='#d1d2c7',width=round(width*ZOOM),joint='curve')
    for _,width,fly,_,path in road_data():
        if not fly and width>=7: d.line(pts(path),fill='#faf7ec',width=max(2,round((width-2)*ZOOM)),joint='curve')
    for path in detail['rails']:d.line(pts(path),fill='#b5b2a6',width=2,joint='curve')
    for path in detail['pond']:d.polygon(pts(path),fill='#b0ced0')
    marks=read('landmarks')
    names=('station','hotel','stadium','tower','aquarium','roundhouse','turntable','mtcc_north','mtcc_south','cbc','concert')
    for name in names:
        ring=pts([local(ll) for ll in marks[name]['lonlat']])
        d.polygon(ring,fill=STATION if name=='station' else '#d4c8b1')
        d.line(ring,fill='#958b78',width=2)
    # Footbridges are cartographic symbols. Timed train paths remain prominent beneath them.
    rod=detail['rod-robbie'][0];d.polygon(pts(rod),fill='#7c9494')
    for seg in read('rail_detail'):
        if seg['osm_way']==32023075:
            d.line(pts([local(ll) for ll in seg['lonlat']]),fill='#879e9c',width=6)
    return im


def arrow(draw,route,east,sign,fill,outline='#fff9ea'):
    s=route.station(east)
    p=np.array(xy(route.at(s)),dtype=float)
    v=sign*(np.array(xy(route.at(s+2)),dtype=float)-np.array(xy(route.at(s-2))))
    v/=np.linalg.norm(v)
    n=np.array([-v[1],v[0]])
    draw.polygon([tuple(p+v*13),tuple(p-v*8+n*7),tuple(p-v*5),tuple(p-v*8-n*7)],fill=outline)
    draw.polygon([tuple(p+v*10),tuple(p-v*6+n*5),tuple(p-v*3),tuple(p-v*6-n*5)],fill=fill)


def route_line(d,route,col,width=6,stop_e=None):
    last=route.s[-1] if stop_e is None else route.station(stop_e)
    points=[p for s,p in zip(route.s,route.pts) if s<=last]
    if stop_e is not None:points.append(route.at(last))
    d.line(pts(points),fill=col,width=width,joint='curve')


def return_line(d,route,stop_e):
    # Purple dashes leave the amber rail visible where UP and VIA overlap.
    end=route.station(stop_e)
    for a in np.arange(0,end,18):
        b=min(a+9,end)
        d.line(pts((route.at(a),route.at((a+b)/2),route.at(b))),fill=UP_COL,width=5,joint='curve')


def callout(draw,title,anchor,caption,offset,align='lt'):
    x,y=xy(anchor); tx,ty=x+offset[0],y+offset[1]
    line_x=tx+(5 if offset[0]<0 else -5)
    draw.line([(x,y),(x+offset[0]*.42,ty+12),(line_x,ty+12)],fill='#566570',width=2)
    ha='r' if align.startswith('r') else 'l'
    label_font=font(25,'bold')
    draw.text((tx,ty),title,font=label_font,anchor=ha+'t',fill=INK,
              stroke_width=3,stroke_fill=MAP_PAPER)
    if caption:
        draw.text((tx,ty+32),caption,font=font(17),anchor=ha+'t',fill=MUTED,
                  stroke_width=2,stroke_fill=MAP_PAPER)


def plain(draw,text,pos,style='bold',size=19,color='#566361'):
    draw.text(xy(pos),text,font=font(size,style),fill=color,anchor='mm',align='center',
              stroke_width=2,stroke_fill=MAP_PAPER)


def rail_panel():
    im=land();d=ImageDraw.Draw(im)
    go,via,up,back=map(track,(GO,VIA,UP_IN,UP_OUT))
    stop_go,stop_via,stop_up=553.,531.,302.
    for route,col,end in ((go,GO_COL,None),(via,VIA_COL,None),(up,UP_COL,stop_up+36)):
        route_line(d,route,'#f6f0dd',9,end)
    for route,col,end in ((go,GO_COL,None),(via,VIA_COL,None),(up,UP_COL,stop_up+36)):
        route_line(d,route,col,6,end)
    return_line(d,back,stop_up)
    for route,col,sign,locations in ((go,GO_COL,1,(-400,13,375,697)),
                                     (via,VIA_COL,-1,(-267,140,437,765)),
                                     (up,UP_COL,1,(-367,-55,235)),
                                     (back,UP_COL,-1,(-160,80))):
        for e in locations:arrow(d,route,e,sign,col)
    for r,st,c in ((go,stop_go,GO_COL),(via,stop_via,VIA_COL),(up,stop_up,UP_COL)):
        x,y=xy(r.at(r.station(st)))
        d.ellipse((x-9,y-9,x+9,y+9),fill=MAP_PAPER,outline=c,width=4)
    for l,road,near in [
        ('FRONT ST W','Front St W',(-190,-159)),('BREMNER BLVD','Bremner Blvd',(-163,237)),
        ('YORK ST','York St',(440,-20)),('BAY ST','Bay St',(744,-159)),
        ('LOWER SIMCOE ST','Lower Simcoe St',(247,125)),('WELLINGTON ST W','Wellington St W',(-210,-283))]:
        line_label(im,l,road,near)
    plain(d,'Rogers Centre',(-173,99),'title',30)
    callout(d,'CN Tower',(0,0),'',(16,39))
    callout(d,'UP Express platform',up.at(up.station(stop_up)),'Airport train turns back',(-13,-70),'rt')
    callout(d,'Union Station',(535,-301),'GO and VIA platforms',(-26,-53),'rt')
    plain(d,'Royal York',(449,-377),'title',22)
    plain(d,'Simcoe Park',(12,-248),'body',19,'#496747')
    plain(d,'Roundhouse Park',(168,144),'body',19,'#496747')
    plain(d,'John Street Roundhouse',(82,209),'title',20)
    plain(d,'CBC',(-83,-252),'body',19)
    callout(d,'Rod Robbie Bridge',(-89,-45),'',(-36,-51),'rt')
    callout(d,'SkyWalk',(221,-110),'',(50,55))
    # North arrow and scale measured in the same local metric projection.
    d.rounded_rectangle((24,22,82,105),8,fill='#fffaf0',outline='#b5b6a9')
    d.polygon(((53,35),(45,62),(53,57),(61,62)),fill=INK)
    d.text((53,80),'N',font=font(17,'bold'),fill=INK,anchor='mm')
    y=H-36; d.rounded_rectangle((22,y-30,210,y+12),6,fill='#fffaf0',outline='#c6c8ba')
    d.text((36,y-9),'100 metres',font=font(15,'bold'),fill=MUTED,anchor='ls')
    d.line((36,y,36+round(100*ZOOM),y),fill=INK,width=3)
    for xx in (36,36+round(100*ZOOM)):d.line((xx,y-4,xx,y+2),fill=INK,width=2)
    return im


def service(draw,origin,width,name,color,direction,start,duration):
    x,y=origin
    draw.line((x,y+13,x+42,y+13),fill=color,width=7)
    draw.text((x+57,y-4),name,font=font(29,'bold'),fill=INK)
    draw.text((x,y+44),direction,font=font(20),fill=MUTED)
    x1=x+width
    top=y+105
    draw.rectangle((x,top,x1,top+7),fill='#cbcdbf')
    left=x+width*start/60; right=x+width*(start+duration)/60
    draw.rounded_rectangle((round(left),top-4,round(right),top+11),4,fill=color)
    for sec in (0,15,30,45,60):
        xx=round(x+width*sec/60)
        draw.line((xx,top+14,xx,top+20),fill=RULE,width=1)
        draw.text((xx,top+26),f'{sec}s' if sec in (0,60) else str(sec),font=font(14,'mono'),
                  fill=MUTED,anchor=('lt' if sec==0 else 'rt' if sec==60 else 'mt'))
    draw.text((x,y+175),f'Stopped {int(start):02d}–{int(start+duration):02d} s',font=font(21,'bold'),fill=color)


def make():
    page=Image.new('RGB',(1904,1362),PAPER);p=ImageDraw.Draw(page)
    p.text((48,28),'TORONTO   /   RAILWAY LANDS',font=font(20,'bold'),fill=MUTED)
    p.text((45,55),'The west approach to Union',font=font(64,'title'),fill=INK)
    p.text((1854,98),'Passenger movements in the 60-second film',font=font(22),fill=MUTED,anchor='ra')
    panel=rail_panel(); page.paste(panel,(48,151))
    p.rectangle((48,151,48+W-1,151+H-1),outline='#8d9e97',width=2)
    y=1052
    service(p,(50,y),528,'GO Transit',GO_COL,'Eastbound through Union',GO_ARRIVE,8)
    service(p,(677,y),528,'UP Express',UP_COL,'Eastbound arrival · dashed westbound return',UP_ARRIVE,UP_DWELL)
    service(p,(1302,y),550,'VIA Rail',VIA_COL,'Westbound through Union',VIA_ARRIVE,6)
    p.line((48,1281,1856,1281),fill=RULE,width=2)
    p.text((48,1297),'Circles mark where each train stops. Times refer to the animation.',font=font(18,'bold'),fill=INK)
    p.text((48,1327),'Contains information licensed under the Open Government Licence – Toronto.  © OpenStreetMap contributors (ODbL).',font=font(16),fill=MUTED)
    path=ROOT/'district'/'Rail services map.png'
    path.parent.mkdir(exist_ok=True)
    page.save(path,optimize=True,dpi=(210,210))
    return path


if __name__=='__main__': print(make())

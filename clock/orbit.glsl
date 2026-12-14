#version 300 es
// Orthographic projection of actual voxel faces in east/south/up metres.
// Each section compiles with the shared header before it.
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp isampler2D;
uniform vec3 focus,eye,across,up;
uniform vec2 extent,resolution;
uniform vec4 bounds,light,sky,air,season,activity;
uniform mat3 solarBasis;
#ifdef INDEXED
uniform sampler2D palette;
vec3 colour(vec4 p,int row){
    return texelFetch(palette,ivec2(int(round(p.r*255.)),row),0).rgb;
}
#else
vec3 colour(vec4 p,int row){return p.rgb;}
#endif
uniform float seconds,waterLevel;
uniform vec2 park;
vec3 project(vec3 world){
    vec3 p=world-focus;
    return vec3(vec2(dot(p,across),dot(p,up))*2./extent,-dot(p,eye)/4096.);
}
vec3 shadowSpace(vec3 p){
    return (solarBasis*p)/vec3(1630.,1630.,-3200.);
}
float hash(vec2 p){
    vec3 a=fract(p.xyx*vec3(.1031,.11369,.13787));
    a+=dot(a,a.yzx+19.19);
    return fract((a.x+a.y)*a.z);
}
// @mesh
layout(location=0) in vec3 base;
layout(location=1) in vec3 du;
layout(location=2) in vec3 dv;
layout(location=3) in uvec3 sizeRole;
layout(location=4) in uint index;
uniform vec4 pose;
uniform int pass;
uniform isampler2D actors;
uniform float sampleTime;
uniform bool cutaway;
uniform ivec4 firstCar;
uniform vec4 trains;
uniform vec4 navigation; // first boat, pose sample, inactive services, roughness
uniform vec4 weather;
out vec3 world;
flat out vec3 normal;
flat out uvec4 tile;
out vec2 address;
void main(){
    vec2 uv=vec2(gl_VertexID&1,gl_VertexID>>1);
    vec3 p=(base+du*uv.x+dv*uv.y)*.125;
    vec3 n=normalize(cross(du,dv));
    uint tag=sizeRole.z;
    if(tag==8u&&cutaway){
        gl_Position=vec4(2.,2.,2.,1.);
        return;
    }
    if(tag>=32u){
        int col=int(tag&32767u)-32;
        bool boat=col>=int(navigation.x);
        float frame=boat?navigation.y:sampleTime;
        bool rail=!boat&&col>=firstCar.x,reverseLamps=false;
        if(rail){
            int line=col>=firstCar.w?3:col>=firstCar.z?2:col>=firstCar.y?1:0;
            float trip=trains[line];
            if(trip==0.){
                gl_Position=vec4(2.,2.,2.,1.);
                return;
            }
            reverseLamps=trip<0.;
            frame=min(abs(trip)-1.,239.999);
        }
        int row=int(frame);
        ivec4 a=texelFetch(actors,ivec2(col,row),0);
        ivec4 b=texelFetch(actors,ivec2(col,row+1),0);
        float f=fract(frame);
        vec2 at=mix(vec2(a.xy),vec2(b.xy),f)*.125;
        // Keep each driver's game-day grade constant around the whole
        // approach. A distance threshold here made cars pop in mid-block.
        float boost=(a.w&1024)!=0?1.:(a.w&2048)!=0?.42:0.;
        float traffic=mix(activity.x,1.,activity.y*boost);
        bool hide=boat?activity.w>=.5 || (a.w&int(navigation.z))!=0:
            (a.w&512)!=0 || float(a.w&255)>traffic*255.;
        if(hide){
            gl_Position=vec4(2.,2.,2.,1.);
            return;
        }
        vec2 rad=vec2(a.z,b.z)*(3.14159265/32767.);
        vec2 rot=normalize(vec2(dot(cos(rad),vec2(1.-f,f)),dot(sin(rad),vec2(1.-f,f))));
        mat2 r=mat2(rot.x,rot.y,-rot.y,rot.x);
        if(boat){
            if((tag&32768u)!=0u){
                // Each double-ended ferry reverses without turning its hull.
                // Shorten the trail smoothly to zero while boarding.
                float speed=mix(float(a.w&255),float(b.w&255),f)/255.;
                p.y=(base.y+dv.y*uv.y*speed)*.125*((a.w&256)!=0?-1.:1.);
                p.x*=mix(.3,1.,speed);
                p.z=waterLevel+.095;
                tag=15u;
            }else{
                float phase=dot(at,weather.xy)*.085-(1.35+.39*navigation.w)*seconds;
                float heel=(a.w&2048)!=0?-.15*dot(rot,weather.xy):0.;
                float angle=heel+(.007+.019*navigation.w)*sin(phase*.81);
                mat2 tilt=mat2(cos(angle),sin(angle),-sin(angle),cos(angle));
                p.xz=tilt*p.xz;
                n.xz=tilt*n.xz;
                p.z+=waterLevel+(.095+.31*navigation.w)*sin(phase);
                tag=5u;
            }
        }else if(rail)tag=reverseLamps?35u:34u;
        else tag=(a.w&256)!=0?33u:32u;
        n.xy=r*n.xy;
        p.xy=at+r*p.xy;
    }else if(tag==14u){
        float u=dot(p.xy-park,vec2(.96126170,-.27563736))/1.5;
        float top=1.5*(56.-17.*u*u/(69.*69.));
        p.z=top+(p.z-top)*mix(4.5/13.,1.,smoothstep(10.,15.5,15.5+pose.w));
        p.xy+=pose.w*1.5*vec2(.27563736,.96126170);
        tag=13u;
    }else if(tag==11u){
        mat2 r=mat2(pose.x,pose.y,-pose.y,pose.x);
        p.xy=park+r*(p.xy-park);
        n.xy=r*n.xy;
    }else if(tag==12u || tag==13u){
        p.xy+=(tag==12u?pose.z:pose.w)*1.5*vec2(.27563736,.96126170);
    }else if(tag==5u){
        float bob=(.09+.19*navigation.w)*(1.-activity.w);
        p.z+=waterLevel+bob*sin(1.9*seconds+p.x*.07+p.y*.12);
    }
    world=p;
    normal=n;
    tile=uvec4(sizeRole.xy,tag,index);
    address=uv*vec2(sizeRole.xy);
    if(pass==1)p.z=waterLevel*2.-p.z;
    gl_Position=vec4(pass==2?shadowSpace(p):project(p),1.);
}
// @shadow
void main(){}
// @screen
void main(){
    vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(p*2.-1.,0.,1.);
}
// @lighting
#define SPRITE_CITY
/*ARCHITECTURE*/
/*TOWER*/
uniform float occupied;
uniform int arenaProgram,sharkMode;
uniform sampler2D shadowMap;
out vec4 color;
float sunlit(vec3 p,vec3 n){
    vec3 uv=.5+.5*shadowSpace(p+n*1.7+light.xyz*1.3);
    if(any(greaterThan(abs(uv.xy-.5),vec2(.498))))return .7;
    float z=texture(shadowMap,uv.xy).r;
    return smoothstep(-.00025,.0001,z-uv.z);
}
#ifdef DISTRICT_STUDY
// Lettering, team artwork and the other screen faces share one local sheet.
// Sample across curved panels with continuous u coordinates. Inset all
// samples by half a texel to protect the neighbouring sign at full zoom.
uniform sampler2D marquees;
vec4 artwork(int tile,vec2 xy){
    vec2 origin=vec2(tile%4,tile/4);
    vec2 pixels=vec2(512.,192.);
    vec2 st=(origin*pixels+8.5+clamp(xy,0.,1.)*(pixels-17.))/vec2(textureSize(marquees,0));
    return texture(marquees,st);
}

vec2 arenaAxes(vec2 p){
    return mat2(.8957,.44464,-.44464,.8957)*(p-vec2(646.,-96.));
}
vec3 arenaSign(vec3 p,vec3 norm,bool video){
    vec2 q=arenaAxes(p.xy);
    bool west=norm.x<-.6;
    float along=west?q.y:q.x;
    vec2 size=video?vec2(18.90,10.67):west?vec2(61.,3.):vec2(72.,4.);
    vec2 mid=video?vec2(2.,29.5):west?vec2(0.,42.5):vec2(2.,38.);
    vec2 xy=.5+(vec2(along,p.z)-mid)*vec2(1.,-1.)/size;
    float day=smoothstep(-9.,10.,light.w);
    vec3 support=mix(vec3(.046,.065,.108),vec3(.23,.256,.295),day);
    vec4 ink=artwork(video?5:4,xy);
    if(any(lessThan(xy,vec2(0)))||any(greaterThan(xy,vec2(1))))return support;
    if(video)return ink.rgb*(1.15-.28*day);
    float cell=hash(floor(vec2(along,p.z)*1.28));
    vec3 tint=cell<.25?vec3(1.,.34,.08):cell<.52?vec3(.99,.1,.28):
      cell<.75?vec3(.69,.32,1.):vec3(.22,.87,1.);
    if(arenaProgram==1)tint=mix(vec3(.11,.32,.91),vec3(.7,.91,1.),cell);
    if(arenaProgram==2)tint=cell<.16?vec3(.21,.04,.065):vec3(.87+.13*cell,.034+.17*cell,.11);
    return mix(support,tint*(1.24-.26*day),min(1.,ink.a*1.3));
}

#else
// The three LED faces point towards Maple Leaf Square and the expressway.
// Quantize in the arena's axes so the mosaics stay fixed on the narrow bands.
// The west video wall gets a slow sweep even when the floating board is off.
vec2 arenaAxes(vec2 p){
    return mat2(.8957,.44464,-.44464,.8957)*(p-vec2(646.,-96.));
}
vec3 arenaSign(vec3 p,vec3 norm,bool video){
    vec2 q=arenaAxes(p.xy);
    float along=norm.x<-.6?q.y:q.x;
    vec2 cell=floor(vec2(along,p.z)*.67);
    float panel=hash(cell);
    float k=video?(.5+.5*sin(.46*cell.x+.81*cell.y-seconds*1.65)):panel;
    vec3 tint;
    if(arenaProgram==1){
        tint=mix(vec3(.025,.17,.63),vec3(.37,.76,1.),k);
        if(panel>.89)tint=vec3(.82,.94,1.);
    }else if(arenaProgram==2){
        tint=mix(vec3(.81,.017,.052),vec3(1.,.22,.12),k);
        if(panel<.28)tint=vec3(.058,.039,.083);
    }else{
        tint=panel<.22?vec3(1.,.32,.076):panel<.52?vec3(.92,.071,.25):
             panel<.77?vec3(.56,.28,1.):vec3(.19,.78,.96);
    }
    return tint*(video?.52+.52*k:.78+.30*k);
}

#endif
vec3 arenaLight(vec3 p,float up){
    vec2 q=arenaAxes(p.xy);
    if(abs(q.x)>74.||abs(q.y)>59.)return vec3(0.);
    // Spill on the cladding below the LED ribbon. The low band of the
    // Galleria has its own warm light independent of the current fixture.
    vec3 hue=arenaProgram==2?vec3(.88,.05,.082):
        arenaProgram==1?vec3(.09,.37,1.):vec3(.46,.18,.74);
    float side=smoothstep(45.,56.,-q.x),front=smoothstep(43.,54.,q.y);
    float fascia=exp2(-.024*pow(abs(p.z-(38.+4.*side)),2.));
    float bay=.5+.5*cos((side>.5?q.y:q.x)*.598);
    float entrance=exp2(-.011*(p.z-5.)*(p.z-5.));
    float wash=fascia*.24*(1.-.65*up)*max(side,front);
    wash+=.14*side*exp2(-.0022*q.y*q.y-.01*(p.z-24.)*(p.z-24.));
    return hue*wash+vec3(.41,.25,.12)*entrance*(.15+.85*bay)*max(.34,max(side,front));
}

// Original top views, drawn in building coordinates. The sharks occupy the
// sloping roof faces and the seams stay visible through the dark paver fills.
float fishDistance(vec2 p){
    const int count=33;
    const vec2 v[count]=vec2[](
        vec2(-31.,-.6),vec2(-29.,-2.8),vec2(-24.,-4.7),vec2(-18.,-5.4),
        vec2(-15.,-5.5),vec2(-10.8,-8.3),vec2(-3.,-12.3),vec2(-4.,-9.8),
        vec2(-9.2,-4.9),vec2(-3.,-3.9),vec2(4.,-2.3),vec2(10.,-1.4),
        vec2(13.,-2.4),vec2(12.,-.9),vec2(19.,-.3),vec2(23.,-.65),
        vec2(32.,-5.7),vec2(30.,-1.8),vec2(26.,1.1),vec2(31.,5.5),
        vec2(27.1,4.1),vec2(22.,1.1),vec2(15.,2.4),vec2(9.,3.3),
        vec2(2.4,4.),vec2(-6.9,4.9),vec2(-2.4,11.2),vec2(-4.,11.3),
        vec2(-11.,7.7),vec2(-16.,5.3),vec2(-23.,4.4),vec2(-28.5,2.5),vec2(-30.6,1.3));
    float rr=20000.;
    bool inside=false;
    vec2 a=v[count-1];
    for(int i=0;i<count;i++){
        vec2 b=v[i],e=b-a,w=p-a;
        vec2 q=w-e*clamp(dot(w,e)/dot(e,e),0.,1.);
        rr=min(rr,dot(q,q));
        if((a.y>p.y)!=(b.y>p.y)&&p.x<a.x+w.y*e.x/e.y)inside=!inside;
        a=b;
    }
    return sqrt(rr)*(inside?-1.:1.);
}
void aquarium(inout vec3 d,inout vec3 n,vec3 p,vec3 norm){
#ifdef DISTRICT_STUDY
    // The Convention Centre's west atrium sits just beyond the aquarium.
    vec2 centre=p.xy-vec2(142.45,-39.1);
    float r=length(centre);
    if(r<17.85&&p.z>3.5){
        float angle=atan(centre.y,centre.x);
        float mullion=step(.12,fract(angle*3.34225+.01));
        float rim=step(.18,fract((p.z-3.)/5.));
        float glass=p.z>17.5?step(.21,fract(p.x/4.))*step(.14,fract(p.y/5.)):mullion*rim;
        n+=mix(vec3(.22,.25,.28),vec3(.62,.68,.67),glass)*(.89+.10*hash(floor(p.xy)));
    }
    if(r<26.&&p.z>6.7&&p.z<9.6&&centre.y>8.)n+=vec3(.23,.21,.18);
#endif
    vec2 q=mat2(.963,.269,-.269,.963)*(p.xy-vec2(76.0738,8.0827));
    if(abs(q.x)>60.||abs(q.y)>53.||p.z>32.)return;
    float u=q.x,v=q.y;
    float top=12.8+.035*u+.19*max(v+.23*u-4.,0.)+.22*max(v-.40*u-18.,0.);
    if(p.z>8.&&abs(p.z-top)<(norm.z>.5?3.:1.35)){
        bool south=q.y>0.;
        // Lock the two silhouettes to the roof's paver grid.
        vec2 paver=(floor(q/1.55)+.5)*1.55;
        vec2 s=(paver-(south?vec2(-5.,16.3):vec2(-.3,-12.35)))*(south?1.055:-1.11);
        s.y+=.0078*(s.x*s.x-254.)-.058*s.x;
        float f=fishDistance(s);
        float g=abs(f);
        float grout=hash(paver);
        d=mix(d,d*.425+.023*grout,1.-smoothstep(-.15,.14,f));
        n+=vec3(.013,.019,.029)*grout;
        // Blue and red are observed looks. Canada 150 split the colour
        // within each outline. There is no game or tower colour coupling.
        if(sharkMode!=3){
            vec3 blue=vec3(.125,.58,1.),red=vec3(1.,.065,.096);
            vec3 light=sharkMode==0?blue:sharkMode==1?red:
                ((s.x<0.)==south?red:vec3(.91,.96,1.));
            n+=light*(g<1.?.62:g<2.35?.13:0.);
        }
    }
#ifdef DISTRICT_STUDY
    if(norm.z<.45&&u< -15.&&v>7.&&p.z>1.3&&p.z<top-2.5){
        float mullion=step(.83,fract((u+v*.27+p.z*.18)/4.9));
        float light=.5+.5*sin((u+.53*v)*.15-seconds*.19);
        vec3 tint=mix(vec3(.09,.28,.94),vec3(.09,.88,1.),light);
        tint=mix(tint,vec3(.98,.19,.58),smoothstep(.68,1.,sin(v*.15+seconds*.19)));
        n=tint*(.24+.45*(1.-mullion))*(.78+.2*hash(floor(q*.3)));
        if(p.z<4.)n+=vec3(.45,.29,.09);
    }
    if(norm.z<.45&&u>30.&&p.z<9.){
        float downlight=pow(max(0.,cos(.67*(v+1.2))),8.)*exp2(-.082*(p.z-6.)*(p.z-6.));
        n+=vec3(.49,.48,.41)*downlight;
    }
#endif
}

// The curved south silos have low, spaced fixtures at their feet. The
// taller rectangular bank and the cap are kept out of this material.
uniform float siloLight;
vec3 maltWash(vec3 p){
    vec2 q=mat2(.848048,.529919,-.529919,.848048)*(p.xy-vec2(-716.293,851.276));
    vec2 centre=clamp(round(q/vec2(8.25,7.75)),vec2(-1.,-2.),vec2(1.,2.))*vec2(8.25,7.75);
    vec2 side=abs(q-centre)/4.25;
    float acrossBin=abs(q.x)>8.25?side.x:0.;
    float outer=max(acrossBin,q.y>15.5?side.y:0.);
    float beam=smoothstep(.37,.99,outer);
    float falloff=.91-.72*smoothstep(3.,32.,p.z);
    return vec3(.038,.55,.265)*falloff*siloLight*(.14+.86*beam);
}

// Vertically graded sky on the blue/teal glazing from authored models.
// Reflect the actual view ray in the face normal. Adjacent coplanar
// panels and their lake mirror share a continuous horizon, even on orbit.
void glaze(inout vec3 d,inout vec3 n,vec3 p,vec3 normal,uint material,
           float gold,float glass,float sun){
    if(material==0u||material==24u||glass<.015||abs(normal.z)>.24||p.z<4.)return;
    vec3 ray=reflect(-eye,normal);
    float height=smoothstep(6.,173.,p.z);
    float graze=1.-abs(dot(eye,normal));
    float cloud=clamp(sky.x+sky.y*.35,0.,1.);
    float shine=max(dot(normalize(vec3(ray.xy,.19+.34*height)),light.xyz),0.);
    float facing=.5+.5*dot(ray.xy,vec2(-.65,.76));
    float k=glass*(.18+.16*height+.08*graze);
    vec3 blue=mix(vec3(.48,.64,.77),vec3(.77,.88,.98),.55*height+.36*facing);
    vec3 dusk=mix(vec3(.58,.52,.68),vec3(1.,.73,.48),shine);
    vec3 reflected=mix(mix(blue,dusk,gold),vec3(.61,.68,.74),cloud);
    if(material==21u)reflected*=vec3(1.,.86,.55);
    float glint=pow(shine,17.)*(1.-cloud)*sun;
    // Preserve mullions, dark spandrels, signage and lit rooms.
    d=mix(d,reflected,k)+k*glint*vec3(.26,.24,.18);
    float quiet=1.-smoothstep(.17,.43,n.g);
    n+=k*quiet*vec3(.041,.082,.151)*(.35+.40*facing+.57*height);
}

// orbit_tower.py keeps the authored 320 slices. Use each slice's ink for
// concrete, glass and trim. Only the lifts and the light program move.
void towerInk(inout vec3 d,inout vec3 n,vec3 p,vec3 norm){
    const float pitch=553.33/320.;
    vec3 cell=(p-.55*norm)/pitch;
    float z=(floor(cell.z)+.5)*pitch;
    float on=1.-smoothstep(-6.,0.,light.w);
    if(z<318.){
        // These are the original GLASS and TEAL cells in the three cutouts.
        // Centre the rail in each bay, independently of grid orientation.
        bool glass=d.g-d.r>.11&&d.b-d.r>.20;
        if(!glass){
            if(d.r<.23)return;
            float key=d.r>.70?.425:d.r>.52?.275:.106;
            vec3 spill=fixture(shaftLamp,z)*key*(z<15.?.55:1.);
            n+=on*spill;
            return;
        }
        vec2 xy=floor(cell.xy+.5)*pitch;
        float bay=floor(mod(atan(xy.y,xy.x)-radians(36.),radians(360.))/radians(120.));
        float a=radians(96.+120.*bay);
        float side=dot(p.xy,vec2(-sin(a),cos(a)));
        if(abs(side)<.62||abs(side)>3.95){
            d=vec3(.29,.33,.40);
            n=vec3(.058,.077,.12);
            return;
        }
        float lane=step(0.,side);
        float light=z<10.?.18:z<22.?.52:1.;
        float rail=mod(floor(cell.z),5.)==0.?.56:1.;
        vec3 grid=fixture(shaftLamp,z)*(.82+.09*lane)*rail;
        n=mix(n,vec3(.057,.074,.106)+grid,on*light);
        // Six cabs. Each rides 58 s with 3 s ramps. Allow 4 s to turn
        // at each end. The shaft light program has its own 8/15 s clock.
        float t=mod(seconds+19.+63.*lane+19.5*bay,124.);
        float ride=clamp(min(t,124.-t)-2.,0.,58.);
        float travel=ride<3.?ride*ride/6.:ride>55.?55.-(58.-ride)*(58.-ride)/6.:ride-1.5;
        float cab=abs(p.z-(4.+342.*travel/55.));
        if(cab<3.4){
            n=cab<2.1?vec3(.99,.83,.56):vec3(.21,.27,.35);
            d=cab<2.1?vec3(.78,.77,.68):vec3(.29,.38,.49);
        }
        return;
    }
    if(z<370.){
        vec3 ring=fixture(deckLamp,z);
        // Two rows of restaurant glass separated by the original fascia.
        if(z>342.&&z<354.5){
            if(d.r>.80)d=vec3(.39,.59,.72);
            return;
        }
        // The stepped bowl takes broad patches of colour. The thin rim
        // above the dark belt is the brightest continuous part of the pod.
        float level=z<326.?.14:z<338.?(d.r>.82?.48:.31):z<342.?.77:
                    z<358.?.94:z<362.?.39:.11;
        if(d.r>d.g+.12)d=vec3(.73,.72,.71);
        n=mix(n,n*(level>.70?.21:.62)+ring*level,on);
        return;
    }
    if(z<437.){
        n+=on*fixture(skyLamp,z)*(d.r>.70?.65:d.r>.52?.43:.23);
        return;
    }
    if(z<451.){
        if(d.g-d.r>.11||d.g>.78)return;
        if(d.r>d.g+.12)d=vec3(.72);
        n=mix(n,n*.47+fixture(skyLamp,z)*(z>447.?.86:.41),on);
        return;
    }
    // Keep red obstruction lights independent of holiday colours.
    if(z>550.||abs(z-477.)<1.||abs(z-512.)<1.){
        n=mix(n,vec3(.99,.105,.065)*(.8+.2*cos(seconds*3.13)),on);
    }else{
        n=mix(n,.48*n+fixture(mastLamp,z)*(d.r>d.g+.12?.82:d.r>.82?.46:.30),on);
    }
    if(z>458.)d=mod(z-458.,30.)<14.?vec3(.91,.29,.21):vec3(.93,.91,.89);
}

// Sample the same world cell as the 2 m stack. Step just inside the wall
// before snapping, then use its street coordinates for the authored trim.
vec2 officeCell(vec3 p,vec3 norm,vec2 site){
    vec2 centre=2.*floor((p.xy-.1*norm.xy)*.5)+1.;
    return mat2(.9612617,.2756374,-.2756374,.9612617)*(centre-site);
}
// TD Terrace, 160 Front West. The building's own 2 m cells carry the
// corner and roof trim. The crown strips need a thinner mark in the
// indexed night palette. Keep them in local metres as the camera turns.
vec3 terraceLight(vec3 n,vec3 ink,vec3 p,vec3 norm){
    vec2 q=officeCell(p,norm,vec2(202.,-289.));
    if(abs(norm.z)>.35 || abs(q.y)>22.25 || abs(q.x)>34.25 || p.z<86.)return n;
    float u=abs(q.x),v=abs(q.y),z=p.z;
    // The sign interrupts the runs. Its LEDs are a separate pixel mesh.
    // Use a pixel footprint for stable coverage even from the harbour.
    float px=clamp(extent.y/(resolution.y*max(up.z,.45)),.16,4.);
    bool front=v>=20.;
    bool screen=front ? abs(q.x+20.)<7.4 && abs(z-216.5)<7.5 :
        v<7.4 && abs(z-(q.x>0.?204.:216.5))<7.5;
    bool trim=front && ink.r>.69;
    bool lip=front && ink.r>.55 && ink.b-ink.r<.14 && z>204.;
    if(trim||lip){
        vec3 warm=lip ? vec3(.74,.63,.47) : vec3(.46,.49,.49);
        return mix(n,warm,(lip?.68:.46)*smoothstep(96.,178.,z));
    }
    if(z>198. && (front||u>=26.)){
        float dist=abs(mod(z-197.,4.)-2.);
        float line=clamp((.68+px)*.5-dist,0.,min(px,.68))/px;
        // Quiet unoccupied glazing between green bands. No roof wash.
        n=mix(n,n*vec3(.68,.72,.77),smoothstep(201.,208.,z));
        // Recess the joins in the same 2 m grid as the stacked roof.
        float cell=floor((front?q.x:q.y)*.5);
        if(!screen && mod(cell,5.)!=0.)n=mix(n,vec3(.12,.455,.325),line);
    }
    if(v<14.15 && u>22.5 && (abs(z-95.)<5.1 || (q.x>0. && abs(z-193.)<5.1))){
        float rim=min(abs(z-99.),abs(z-197.));
        float glow=clamp((1.+px)*.5-rim,0.,min(px,1.))/px;
        n=max(n,vec3(.84,.68,.44)*glow);
    }
    return n;
}
// RBC Centre. The indexed night palette has no cobalt. The two end
// returns on the Simcoe blade are 2 m wide. Follow the masonry grid so
// their position stays fixed as the player turns around the office.
vec3 wellingtonLight(vec3 n,vec3 p,vec3 norm){
    vec2 q=officeCell(p,norm,vec2(102.,-335.));
    if(q.x<16.||q.x>=24.||p.z<52.||abs(norm.z)>.35)return n;
    bool end=q.y< -28.||q.y>=24.;
    if(p.z>=169.95){
        float rib=mod(floor(q.y*.5),4.)==0.?.84:1.;
        vec3 blue=end?vec3(.125,.31,.56):vec3(.10,.25,.475)*rib;
        return blue*(p.z>=181.95?.82:1.);
    }
    // A few cool glass panels suggest the blue return at close range.
    // The darker spandrels separate it from the illuminated screen.
    if(end && q.x<18. && mod(floor(p.z*.5),4.)==0.)
        return mix(n,vec3(.13,.23,.375),.53);
    return n;
}

vec3 grade(vec3 d,vec3 n,vec3 p,vec3 norm,uint role){
    vec3 ink=d;
    uint material=role>=17u&&role<=24u?role:0u;
    if(material!=0u)role=1u;
    float glass=material==21u?smoothstep(.14,.35,d.r-d.b):
        smoothstep(.07,.17,d.b-d.r)*smoothstep(.035,.12,d.g-d.r);
    glass*=smoothstep(.18,.36,d.g)*(1.-smoothstep(.73,.89,d.g));
    if(role==9u&&d.r>.64&&d.b<.27)return arenaSign(p,norm,d.g<.16);
    float day=smoothstep(-9.,10.,light.w);
    float direct=smoothstep(-2.,6.,light.w)*(1.-sky.x*.9);
    float gold=smoothstep(-5.,3.,light.w)*(1.-smoothstep(6.,19.,light.w))*(1.-.84*sky.x);
    float incidence=max(0.,dot(norm,light.xyz));
    float facing=dot(norm,vec3(-.54,.42,.73));
    float exposed=incidence>0. && direct>.0 ? sunlit(p,norm):0.;
    float sun=exposed*sqrt(incidence);
    // Include the podiums. On both street walls, keep the 2 m returns
    // visible without turning each tread into a full-height black stripe.
    bool frontWest=role==26u && abs(p.x-202.)<48. && abs(p.y+309.)<58.;
    bool wellington=role==26u && abs(p.x-80.)<60. && abs(p.y+330.)<48.;
    if((frontWest||wellington) && abs(norm.z)<.35){
        facing*=.58;
        sun*=.62;
    }
    float snow=season.w*(norm.z>.5?1.:.05);
    if(role==2u){
        d=mix(d,d*vec3(1.92,.72,.41),season.y*.9);
        d=mix(d,vec3(.35,.32,.28),.43*season.x);
    }
    // The indexed night atlas maps the two greens to grey-blue. Preserve
    // the daytime mowing stripes under white stadium floodlights.
    bool turf=role==4u&&p.z<8.&&d.g>max(d.r,d.b)+.1;
    if(turf)n=d*vec3(.78,1.,1.27);
    if(role==3u)towerInk(d,n,p,norm);
    // Canada House's two painted cap colours are absent from the city
    // night palette. Key off their day ink to tint just those 2 m cells.
    if(role==25u&&p.x<0.){
        if(d.r>d.g&&d.b>d.r)n=vec3(.391,.262,.58);
        if(d.b-d.r>.32)n=vec3(.229,.405,.62);
    }
    d=mix(d,vec3(.84,.89,.925),snow*(role==0u?.63:.79));
    // Let clear, grazing sunlight catch roof plates and the west faces.
    // A cooler fill keeps the street canyons separate from the lit edges.
    d*=vec3(.744,.762,.817)+.114*facing+.015*norm.z;
    d+=sun*direct*(vec3(.38,.32,.23)*d+.047);
    vec3 twilight=d*vec3(.80,.67,.74)+vec3(.041,.012,.014);
    float edge=exposed*mix(sqrt(incidence),1.,.84*max(0.,norm.z));
    vec3 honey=d*vec3(.825,.555,.355)+vec3(.46,.215,.102);
    d=mix(d,mix(twilight,honey,edge),gold);
    d*=mix(vec3(1.),vec3(.76,.82,.86),sky.x);
    if(role==33u && n.r>n.b*1.5)n.r*=1.5;
    if(role==34u||role==35u){
        n+=vec3(.09,.109,.132)*(.74+.7*norm.z);
        d*=1.18;
    }
    if(role==35u){
        // Swap cab and marker lamps on reversal. Preserve warm windows.
        if(d.r>.78&&d.g<.48&&d.b<.46)n=vec3(1.,.92,.67);
        else if(d.r>.96&&d.g>.89&&d.b<.74)n=vec3(1.,.18,.13);
    }
    if((role==7u||role==1u)&&p.z>145.&&n.r>.63&&n.g<.32){
        float pulse=.5+.5*cos(seconds*3.13+floor(p.x/60.));
        n=vec3(.49+.7*pulse,.037+.099*pulse,.046+.05*pulse);
    }
    // Only CIBC's diamond folds use this saturated ice-blue ink. Read
    // it before warm window spill and the time-of-night occupancy pass.
    bool brace=role==26u && n.g>.70 && n.b-n.r>.27;
    float bulb=smoothstep(.26,.72,max(n.r,n.g));
    n=n*(.93+.15*facing)+vec3(.009,.014,.029)+snow*vec3(.063,.098,.14);
    if(role!=3u&&!turf)n+=bulb*vec3(.17,.084,.027);
    if(material!=0u)glaze(d,n,p,norm,material,gold,glass,sun);
    if(day<1.){
        if(role==1u){
            n=windowLight(n,p,occupied,material)+crownLight(p,norm.z);
            if(material==24u)n+=maltWash(p);
            if(material==0u&&p.z<=51.&&abs(p.x-646.)<94.&&abs(p.y+96.)<88.)n+=arenaLight(p,norm.z);
        }else if(brace){
            float on=1.-smoothstep(-6.,0.,light.w);
            n=mix(vec3(.20,.28,.37),vec3(.435,.65,.835),on)*(.97+.06*facing);
        }else if(role==25u||role==26u){
            // The whole suite shares a palette entry. Change occupancy
            // together, without a second window grid or a glowing outline.
            float level=role==26u?tenancy.x:tenancy.z;
            n*=1.-(.5-.46*level)*bulb;
            if(frontWest)
                n=terraceLight(n,ink,p,norm);
            else if(wellington)
                n=wellingtonLight(n,p,norm);
        }else if(role==4u){
            n+=bowlLight(p.xy-park,p.z,activity.z);
        }else if(role>=10u&&role<14u){
            n+=domeLight(p.xy-park,p.z,activity.z);
        }
    }
    if(role==1u&&abs(p.x-88.)<92.&&abs(p.y-8.)<70.)aquarium(d,n,p,norm);
    if(role==1u&&p.z>9.7&&p.z<11.15&&norm.z>.5&&abs(p.x+89.)<17.){
        vec2 q=mat2(.962,.272,-.272,.962)*(p.xy-vec2(-89.4,-42.4));
        if(abs(q.x)<6.8&&abs(q.y)<26.4)
            n+=vec3(.082,.149,.267)*(.65+.35*cos(q.y*1.208))*(.49+.51*abs(q.x)/6.8);
    }
    vec3 rgb=mix(n,d,day);
    float wet=air.x*(norm.z>.9?.78:.11);
    rgb*=1.-wet*.22;
    rgb+=wet*vec3(.025,.04,.067)*(1.+bulb);
    return rgb;
}
uniform vec4 weather; // downwind east/south, freezing rain, hail
float vapour(vec2 p){
    vec2 i=floor(p),f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),
               mix(hash(i+vec2(0.,1.)),hash(i+1.),f.x),f.y);
}
vec3 atmosphere(vec3 rgb,vec3 p){
    float day=smoothstep(-8.,12.,light.w);
    float farSide=smoothstep(-600.,1450.,dot(focus-p,eye));
    float gold=(1.-smoothstep(.0,13.,abs(light.w-3.)))*(1.-sky.x);
    float fog=.045*farSide+sky.y*(.18+.69*farSide);
    vec3 tint=mix(vec3(.102,.143,.25),vec3(.73,.827,.896),day);
    tint+=gold*vec3(.27,.06,.02)+sky.w*vec3(.2,.065,-.059);
    vec2 wind=seconds*weather.xy;
    if(sky.x>.01||sky.y>.1){
        // World-space cloud shadows cross roofs and their mirror images.
        vec2 q=(p.xy-39.*wind)*.0028;
        float bank=.7*vapour(q+3.1)+.3*vapour(2.38*q+11.);
        float cloud=smoothstep(.72-sky.x,.98-sky.x,bank);
        rgb*=1.-day*cloud*(.174-.087*sky.x);
        // The cloud deck catches the warm city lights after dark.
        float glow=(1.-day)*sky.x*cloud*(.24+.76*bank)*(1.-.64*air.y);
        vec2 district=(p.xy-vec2(237.,-180.))*.00098;
        glow*=exp(-dot(district,district));
        rgb+=glow*vec3(.069,.041,.023);
        tint+=glow*vec3(.16,.11,.071);
        if(sky.z>.0){
            // A broken ceiling swallows the upper storeys first. Also
            // sample where the view ray crosses the deck above the street.
            float base=117.+154.*bank;
            float ceiling=smoothstep(base-68.,base+106.,p.z);
            vec2 ray=q+eye.xy*(.0028*(240.-p.z)/eye.z);
            float wisp=smoothstep(.32,.9,vapour(ray*1.35+4.));
            fog=.10+.23*farSide+.46*ceiling+.39*wisp;
            tint+=day*(wisp-.72)*.12;
        }else if(sky.y>.74){
            // Lake fog pours along streets and leaves the high decks clear.
            float base=61.+108.*bank+38.*smoothstep(120.,620.,p.y);
            float low=1.-smoothstep(base-74.,base+48.,p.z);
            fog=.068+.14*farSide+low*(.212+.23*farSide+.45*bank);
            tint+=day*(bank-.42)*.15;
        }else if(air.z>.6){
            float gust=vapour((p.xy-72.*wind+vec2(.26,-.35)*p.z)*.005);
            fog+=air.z*(.057+.29*gust*gust);
        }
        tint+=air.w*vec3(-.19,-.17,-.111)*day;
    }
    if(season.w>0.||weather.z>0.){
        // Freezing rain leaves a scattered glaze on exposed tops.
        // The harbour has independent surface ice.
        vec3 n=cross(dFdx(p),dFdy(p));
        float exposed=smoothstep(.7,.98,abs(n.z)/max(.00001,length(n)));
        if(p.z>waterLevel+1.&&exposed>0.){
            float grains=hash(floor(p.xy*.45));
            float patchiness=vapour(p.xy*.047);
            float grain=.16*grains+.84*patchiness;
            rgb*=1.-season.w*exposed*grain*vec3(.193,.137,.085);
            float shine=weather.z*exposed*(.09+.38*grain+.19*step(.74,grain));
            rgb=mix(rgb,mix(vec3(.18,.32,.44),vec3(.73,.92,1.),day),shine);
        }
        rgb*=1.+weather.z*vec3(-.082,.01,.096);
    }
    rgb=mix(rgb,tint,min(.966,fog));
    if(air.w>0.){
        // One softly lit patch of cloud, no alternating or full-frame flash.
        float age=mod(seconds,19.)-6.;
        vec2 d=(p.xy-vec2(350.,-215.))*.00112;
        rgb+=vec3(.114,.132,.19)*exp(-3.1*age*age-dot(d,d))*(.76+.24*fog);
    }
    return rgb;
}
// @faces
in vec3 world;
flat in vec3 normal;
flat in uvec4 tile;
in vec2 address;
uniform sampler2D material,glow,shoreMap;
uniform vec4 dialHands;
float clockHand(vec2 p,vec2 dir,float reach,float width){
    float dist=length(p-dir*clamp(dot(p,dir),-.09,reach));
    return 1.-smoothstep(width*.68,width*1.24,dist);
}
void main(){
    if(tile.z==15u){
        // A pair of diverging crests and a centre strip of prop wash.
        // Quantize the foam in world space so it holds still during orbits.
        vec2 cell=floor(world.xy*1.4);
        float seed=hash(cell),t=address.y,x=abs(2.*address.x-1.);
        float wave=sin(t*44.-seconds*3.3+seed*3.);
        float edge=abs(x-(.21+.71*t+.027*wave));
        float crest=1.-smoothstep(.028,.147,edge);
        float prop=(1.-smoothstep(.02,.22+.28*t,x))*(1.-t);
        float foam=(.91*crest+.72*prop)*(.86+.14*wave)*(1.-t*t);
        vec2 bank=texture(shoreMap,(world.xy-bounds.xy)/(bounds.zw-bounds.xy)).rg;
        if(seed>foam || bank.r<.5 || bank.g*255.-127.5+waterLevel*6.<.65)discard;
        float day=smoothstep(-8.,12.,light.w);
        vec3 rgb=mix(vec3(.15,.28,.37),vec3(.81,.96,.96),day)*(.7+.3*foam);
        color=vec4(atmosphere(rgb,world),1.);
        return;
    }
    uvec2 xy=min(uvec2(max(vec2(0.),address)),tile.xy-1u);
    int i=int(tile.w+xy.y*tile.x+xy.x);
    ivec2 at=ivec2(i%4096,i/4096);
    vec3 d=texelFetch(material,at,0).rgb;
    vec3 n=colour(texelFetch(glow,at,0),2);
    if(tile.z==16u){
        vec2 q=2.*address/vec2(tile.xy)-1.;
        float ink=max(clockHand(q,dialHands.xy,.415,.047),clockHand(q,dialHands.zw,.605,.032));
        d=mix(d,vec3(.10,.10,.13),ink);
        n=mix(n,vec3(.10,.06,.04),ink);
    }
    color=vec4(atmosphere(grade(d,n,world,normal,tile.z),world),1.);
}
// @pools
in vec3 world;
flat in uvec4 tile;
in vec2 address;
uniform sampler2D material,dark,shoreMap;
out vec4 color;
void main(){
    // Window spill and the two possible leading cabs share one local patch.
    // The existing depth buffer occludes light behind bridges and train bodies.
    uvec2 xy=min(uvec2(max(vec2(0.),address)),tile.xy-1u);
    int index=int(tile.w+xy.y*tile.x+xy.x);
    vec3 energy=texelFetch(material,ivec2(index%4096,index/4096),0).rgb;
    float beam=tile.z==35u?energy.b:energy.g;
    if(beam+energy.r==0.)discard;
    vec2 st=(world.xy-bounds.xy)/(bounds.zw-bounds.xy);
    if(texture(shoreMap,st).r>.5)discard;
    float steel=clamp(.79+colour(texture(dark,st),1).g*7.,1.,2.);
    vec3 rgb=energy.r*vec3(.6,.405,.208)+beam*steel*vec3(.28,.23,.14);
    float night=(1.-smoothstep(-9.,8.,light.w))*(1.-.55*sky.y);
    color=vec4(rgb*night,0.);
}
// @terrain
uniform sampler2D ground,dark,shoreMap;
void main(){
    vec2 uv=gl_FragCoord.xy/resolution;
    vec2 relative=(uv-.5)*extent;
    vec3 ray=focus+across*relative.x+up*relative.y;
    vec3 p=ray-eye*(ray.z/eye.z);
    vec2 st=(p.xy-bounds.xy)/(bounds.zw-bounds.xy);
    vec3 data=texture(shoreMap,st).rgb;
    float shore=data.g*255.-127.5;
    // Read dock IDs at exact texel centres while the bank distance stays
    // filtered. Sliding water can pass beneath the deck without covering it.
    float cover=texelFetch(shoreMap,ivec2(st*vec2(textureSize(shoreMap,0))),0).r;
    bool pier=cover>.1&&cover<.5;
    float depth=shore+waterLevel*6.;
    vec3 night=colour(texture(dark,st),1);
    vec3 rgb;
    if(!pier&&depth>0.){
        p.z=waterLevel;
        rgb=lakeColor(p.xy,depth,uv,night);
        rgb*=1.-.18*smoothstep(-1.,7.,light.w)*(1.-.87*sky.x)*(1.-sunlit(p,vec3(0.,0.,1.)));
    }else if(!pier&&shore>0.)rgb=lakeBed(p.xy,-depth);
    else{
        vec3 day=colour(texture(ground,st),0);
        if(light.w<10.&&data.b<=.8&&p.x> -153.&&p.x<455.&&abs(p.y)<140.){
            // Local pools from the entry canopy, aquarium doors, convention
            // centre and Grand Trunk. Apply only to paved ground at night.
            vec2 plaza=mat2(.96126,.27564,-.27564,.96126)*p.xy;
            vec3 glow=vec3(0.);
            if(abs(plaza.x)<97.&&abs(plaza.y)<90.){
                vec2 t=plaza-vec2(-4.,29.);
                float approach=exp2(-t.x*t.x*.0023-t.y*t.y*.0012);
                float stair=exp2(-.028*pow(abs(abs(plaza.x+3.)-11.),2.)-.006*pow(abs(plaza.y-53.),2.));
                float glass=exp2(-.0020*pow(abs(plaza.x-38.),2.)-.004*pow(abs(plaza.y-55.),2.));
                float pools=.78-.13*cos(.31*t.x)+.07*sin(.49*t.y)+.065*hash(floor(p.xy));
                glow+=vec3(.68,.495,.294)*(.54*approach*pools+.31*stair);
                glow+=vec3(.055,.24,.48)*glass;
            }
            vec2 circle=p.xy-vec2(146.,-26.);
            glow+=vec3(.17,.155,.127)*exp2(-dot(circle,circle)*.0011);
            vec2 tr=mat2(.96126,.27564,-.27564,.96126)*(p.xy-vec2(330.,55.));
            if(abs(tr.x-37.)<18.&&abs(tr.y)<85.){
                float at=tr.x-37.;
                float centre=exp2(-at*at*.015)*(1.-smoothstep(35.,65.,abs(tr.y)));
                glow+=vec3(.18,.143,.097)*centre*(.68+.32*cos(.164*tr.y));
            }
            night+=glow;
        }
        rgb=grade(day,night,p,vec3(0.,0.,1.),data.b>.8?2u:0u);
    }
    gl_FragDepth=.5+.5*project(p).z;
    color=vec4(atmosphere(rgb,p),1.);
}
// @particles
uniform sampler2D shoreMap;
uniform vec4 weather;
uniform vec3 field; // world tile size, tile opacity, instance count
uniform int kind;
out vec4 ink;
out vec2 coord;
float randomUnit(uint x){
    x^=x>>16u; x*=0x7feb352du; x^=x>>15u; x*=0x846ca68bu; x^=x>>16u;
    return float(x>>8u)*(1./16777216.);
}
void main(){
    vec2 corner=vec2(gl_VertexID&1,gl_VertexID>>1)*2.-1.;
    coord=corner;
    float i=float(gl_InstanceID);
    if(kind==6){
        // A festive drawing in world space. Each point has a short trail
        // and curves down over time. Reflect the same sprites in the lake.
        float group=floor(i/360.);
        float trail=mod(i,4.);
        uint index=uint(floor(i/4.));
        float offset=group*1.32;
        float cycle=(seconds+offset+.92)/4.65;
        float age=fract(cycle)*4.65;
        float t=max(0.,age-.044*trail);
        uint batch=uint(floor(cycle))*21u+uint(group)*1171u;
        float seed=randomUnit(batch);
        vec3 centre=vec3(-286.+group*452.+(seed-.5)*105.,
            902.+randomUnit(batch+2u)*166.,208.+randomUnit(batch+6u)*132.);
        float a=randomUnit(index*7u+batch+77u)*6.2831853;
        float h=2.*randomUnit(index*7u+batch+220u)-1.;
        float r=sqrt(max(0.,1.-h*h));
        vec3 dir=vec3(r*cos(a),r*sin(a),h);
        float fade=randomUnit(index*7u+batch+528u);
        float spread=(.68+.32*fade)*(104.+seed*76.)*(1.-exp(-1.43*t));
        vec3 p=centre+dir*spread+vec3(4.,1.,-8.*t)*t;
        vec3 tint=seed<.23?vec3(1.,.37,.51):seed<.51?vec3(.34,.89,1.):
            seed<.78?vec3(1.,.77,.31):vec3(.79,.50,1.);
        tint=mix(tint,vec3(1.,.98,.83),.09+.58*step(.79,fade));
        float alpha=(1.-smoothstep(1.24+fade,2.55+fade,age))*smoothstep(.00,.22,t);
        alpha*=.86+.14*cos(7.*age+18.*fade);
        float sz=clamp(resolution.x/extent.x*2.4,1.14,4.);
        if(field.x<0.){
            p.z=2.*waterLevel-p.z;
            sz*=2.;
            alpha*=.64;
        }
        ink=vec4(tint,alpha*(1.-.204*trail)*(1.-.79*sky.y));
        gl_Position=vec4(project(p)+vec3(2.*sz*corner/resolution,0.),1.);
        return;
    }
    if(kind==5){
        // Small depth-tested lights on the modelled antenna tips.
        float wave=.5+.5*cos(seconds*3.13+floor(field.x/60.));
        float size=clamp(resolution.x/extent.x*4.6,3.1,9.)*(.80+.3*wave);
        ink=vec4(1.,.135,.082,(1.-smoothstep(-7.,4.,light.w))*(.51+.49*wave)*(1.-.68*sky.y));
        gl_Position=vec4(project(field)+vec3(2.*size*corner/resolution,-.00053),1.);
        return;
    }
    if(kind==3){
        // Local bursts stay below the roof and are depth tested against the bowl.
        vec3 seed=vec3(hash(vec2(i,9.)),hash(vec2(i,21.)),hash(vec2(i,53.)));
        float t=fract(seed.x+seconds*.31);
        float a=seed.y*6.283185;
        float r=18.+30.*seed.z+5.*sin(t*9.);
        vec3 p=vec3(park+r*vec2(cos(a),sin(a)),7.+30.*(4.*t*(1.-t)));
        float angle=seconds*5.+a;
        vec2 size=vec2(1.35+1.2*abs(sin(angle)),1.08)*clamp(resolution.x/extent.x*.53,.52,1.55);
        ink=vec4(seed.z<.34?vec3(1.,.76,.15):seed.z<.68?vec3(.12,.7,1.):vec3(1.,.98,.93),.98);
        vec2 delta=mat2(cos(angle),sin(angle),-sin(angle),cos(angle))*(size*corner);
        gl_Position=vec4(project(p)+vec3(2.*delta/resolution,0.),1.);
        return;
    }
    uint id=uint(gl_InstanceID)*4u+uint(kind)*529031u+uint(field.x)*929u;
    vec4 seed=vec4(randomUnit(id),randomUnit(id+1u),randomUnit(id+2u),randomUnit(id+3u));
    bool rain=kind==0, snow=kind==1, leaf=kind==4;
    float phase=seed.w*6.283185;
    float height=leaf?46.:645.;
    float speed=rain?mix(79.,327.,air.y):snow?26.:leaf?12.:354.;
    float fall=speed*(.73+.55*seed.w);
    float t=fract(seed.z+seconds*fall/height);
    float z=height*(1.-t);
    if(leaf)z=9.*(1.-t)+(12.+37.*seed.y)*sin(3.141593*t);
    float bend=rain?.53:snow?1.37:leaf?4.8:.24;
    vec2 drift=weather.xy*fall*bend;
    float a=seconds*1.68+phase;
    vec2 flutter=vec2(sin(a),cos(1.17*a))*(leaf?6.:snow?3.:0.);
    vec2 travel=drift*(seconds+.115*sin(seconds*1.57))+flutter;
    // Wrap *around* the view at this height. A falling drop keeps its
    // world XY plus wind drift, so gravity remains visible on screen.
    vec2 centre=focus.xy+eye.xy*((z-focus.z)/eye.z);
    vec2 xy=centre+mod(seed.xy*field.x+travel-centre+.5*field.x,field.x)-.5*field.x;
    vec3 p=vec3(xy,z);
    vec3 v=vec3(drift*(1.+.18055*cos(seconds*1.57)),-fall);
    vec2 projected=vec2(dot(v,across),dot(v,up));
    float motion=length(projected);
    vec2 along=motion>.01?projected/motion:vec2(0.,-1.);
    float near=smoothstep(-440.,740.,dot(p-focus,eye));
    float scale=clamp(resolution.x/1160.,.75,1.62)*(.84+.29*near);
    float opacity=field.y*(1.-smoothstep(.91,1.,i/field.z));
    opacity*=smoothstep(.0,.12,t)*(1.-smoothstep(.984,1.,t));
    opacity*=.76+.24*near;
    float day=smoothstep(-8.,12.,light.w);
    vec2 size;
    if(rain){
        size=vec2(.65+.18*seed.w,clamp(motion*.022,1.05,10.));
        ink=vec4(.7,.85,.96,(.305+.24*air.y+.19*seed.w)*(.87+.13*day));
    }else if(snow){
        along=vec2(cos(a),sin(a));
        size=vec2(.8+1.46*seed.w);
        ink=vec4(.965,.99,1.,.59+.36*seed.w);
    }else if(leaf){
        vec2 st=(p.xy-bounds.xy)/(bounds.zw-bounds.xy);
        vec3 ground=textureLod(shoreMap,st,0.).rgb;
        opacity*=1.-smoothstep(0.,31.,ground.g*255.-127.5);
        opacity*=.83+.17*ground.b;
        float tilt=2.1*a;
        along=vec2(cos(tilt),sin(tilt));
        size=vec2(.97+1.92*abs(sin(tilt)),3.11+1.6*seed.w);
        vec3 green=mix(vec3(.29,.54,.12),vec3(.91,.81,.27),seed.y);
        vec3 dry=mix(vec3(.86,.23,.09),vec3(1.,.77,.16),seed.w);
        ink=vec4(mix(green,dry,.31+.69*season.y)*(.72+.28*day),1.);
    }else{
        size=vec2(1.06+.62*seed.w,1.47+motion*.0038);
        ink=vec4(.77,.94,1.,.91);
    }
    ink.a*=opacity;
    size*=scale;
    vec2 delta=vec2(-along.y,along.x)*(size.x*corner.x)+along*(size.y*corner.y);
    float dt=(rain||kind==2)?size.y*corner.y*extent.x/(resolution.x*max(1.,motion)):0.;
    gl_Position=vec4(project(p)+vec3(2.*delta/resolution,-dt*dot(v,eye)/4096.),1.);
}
// @tint
in vec4 ink;
in vec2 coord;
uniform int kind;
out vec4 color;
void main(){
    color=ink;
    vec2 d=abs(coord);
    if(kind==5){
        color.a*=min(1.,.52*exp(-3.7*dot(d,d))+.8*(1.-smoothstep(.14,.26,length(d))));
    }else if(kind==0){
        color.a*=(.66+.34*coord.y)*(1.-.4*d.x*d.x);
    }else if(kind==1){
        if(d.x+d.y>1.31)discard;
    }else if(kind==2){
        // Bright falling pellet with a narrow blue-white trail.
        if(length(vec2(coord.x,1.62*(coord.y-.3)))>1.){
            if(d.x>.34||coord.y>.3)discard;
            color.a*=.39;
        }else if(coord.y>.07)color.rgb=vec3(.993,1.,1.);
    }else if(kind==4){
        if(d.x+.82*d.y>1.12)discard;
        if(coord.x<-.12)color.rgb*=.66;
    }
}

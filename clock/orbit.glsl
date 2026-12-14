#version 300 es
// Voxel faces in east/south/up metres. The portfolio lens shifts the axis.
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
// xy = off-axis offset, z = inverse horizontal distance, w = portfolio mix.
// Keeping vertical lines parallel preserves the tower and window alignment.
uniform vec4 harbourLens;
vec2 forwardAxis(){return vec2(-across.y,across.x);}
vec4 clipPoint(vec3 world){
    vec3 p=world-focus;
    float w=1.-harbourLens.z*dot(p.xy,forwardAxis());
    vec2 screen=vec2(dot(p,across),dot(p,up))*2./extent;
    return vec4(screen+harbourLens.xy*w,-dot(p,eye)/4096.,w);
}
vec3 project(vec3 world){
    vec4 clip=clipPoint(world);
    return clip.xyz/max(.0001,clip.w);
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
    gl_Position=pass==2?vec4(shadowSpace(p),1.):clipPoint(p);
}
// @shadow
void main(){}
// @screen
void main(){
    vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(p*2.-1.,0.,1.);
}
// @lighting
/*ARCHITECTURE*/
/*TOWER*/
uniform float occupied;
uniform int arenaProgram;
uniform sampler2D shadowMap;
out vec4 color;
float sunlit(vec3 p,vec3 n){
    vec3 uv=.5+.5*shadowSpace(p+n*1.7+light.xyz*1.3);
    if(any(greaterThan(abs(uv.xy-.5),vec2(.498))))return .7;
    float z=texture(shadowMap,uv.xy).r;
    return smoothstep(-.00025,.0001,z-uv.z);
}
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

vec3 grade(vec3 d,vec3 n,vec3 p,vec3 norm,uint role){
    if(role==9u&&d.r>.64&&d.b<.27)return arenaSign(p,norm,d.g<.16);
    float day=smoothstep(-9.,10.,light.w);
    float direct=smoothstep(-2.,6.,light.w)*(1.-sky.x*.9);
    float gold=smoothstep(-5.,3.,light.w)*(1.-smoothstep(6.,19.,light.w))*(1.-.84*sky.x);
    float incidence=max(0.,dot(norm,light.xyz));
    float facing=dot(norm,vec3(-.54,.42,.73));
    float exposed=incidence>0. && direct>.0 ? sunlit(p,norm):0.;
    float sun=exposed*sqrt(incidence);
    float snow=season.w*(norm.z>.5?1.:.05);
    if(role==2u){
        d=mix(d,d*vec3(1.92,.72,.41),season.y*.9);
        d=mix(d,vec3(.35,.32,.28),.43*season.x);
    }
    // The indexed night atlas maps the two greens to grey-blue. Preserve
    // the daytime mowing stripes under white stadium floodlights.
    bool turf=role==4u&&p.z<8.&&d.g>max(d.r,d.b)+.1;
    if(turf)n=d*vec3(.78,1.,1.27);
    // Replace rose spill on the original shaft before applying daylight
    // and sunset. The elevator glazing and the restaurant keep their ink.
    if(role==3u&&p.z<318.&&n.r>max(n.g+.025,n.b*.8)){
        float grey=.60+.17*clamp(d.r,0.,1.);
        d=grey*vec3(1.,.99,.97);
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
    if(role==3u){
        // Neutralize baked pink spill on the concrete and deck trim.
        if(d.r>d.g+.08 && gold<.05 && ((p.z>=318.&&p.z<332.)||p.z>354.6))
            d=vec3(.68,.665,.65)*(.83+.25*sun);
        if(day<1.)n=mix(n,towerLight(n,p),1.-smoothstep(-6.,0.,light.w));
        if(p.z>458.)d=mix(d,mod(p.z-458.,30.)<14.?vec3(.91,.29,.21):vec3(.93,.91,.89),.82);
        if(p.z>6.&&p.z<342.){
            for(int i=0;i<3;i++){
                float a=radians(96.+120.*float(i));
                vec2 dir=vec2(cos(a),sin(a));
                float distance=dot(p.xy,dir), side=dot(p.xy,vec2(-dir.y,dir.x));
                if(distance>4.8&&distance<8.7&&abs(side)<3.4&&abs(side)>.4){
                    float t=mod(seconds-25.5+step(0.,side)*30.+9.5*float(i),60.);
                    float x=min(26.,t<30.?t:60.-t);
                    float progress=(x<3.?x*x/6.:x>23.?23.-(26.-x)*(26.-x)/6.:x-1.5)/23.;
                    if(abs(p.z-(6.+336.*progress))<3.5){
                        n=side>0.?vec3(1.,.68,.26):vec3(.45,.87,1.);
                        d=n*.84;
                    }
                }
            }
        }
    }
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
    // A few occupied offices change brightness over a minute. Anchor each
    // suite to the building, so it moves with the geometry and its reflection.
    if(role==1u && abs(norm.z)<.1 && p.z>15. && day<1. && harbourLens.w>0.){
        vec2 suite=floor(p.xy/5.)+floor(p.z/3.8)*vec2(4.,11.);
        float seed=hash(suite);
        float lit=smoothstep(.28,.58,max(n.g,n.r));
        float phase=6.2831853*(seed*37.+seconds*(1.+floor(seed*31.))/60.);
        n*=1.-.22*harbourLens.w*lit*step(seed,.085)*(.5+.5*sin(phase));
    }
    float bulb=smoothstep(.26,.72,max(n.r,n.g));
    n=n*(.93+.15*facing)+vec3(.009,.014,.029)+snow*vec3(.063,.098,.14);
    if(role!=3u&&!turf)n+=bulb*vec3(.17,.084,.027);
    if(day<1.){
        if(role==1u){
            n=windowLight(n,p,occupied)+crownLight(p,norm.z);
            if(p.z<=51.&&abs(p.x-646.)<94.&&abs(p.y+96.)<88.)n+=arenaLight(p,norm.z);
        }else if(role==4u){
            n+=bowlLight(p.xy-park,p.z,activity.z);
        }else if(role>=10u&&role<14u){
            n+=domeLight(p.xy-park,p.z,activity.z);
        }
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
    float distanceBack=dot(focus-p,eye);
    float farSide=mix(smoothstep(-600.,1450.,distanceBack),
                      smoothstep(-325.,1120.5,distanceBack),harbourLens.w);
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
    if(harbourLens.w>0.){
        // Let the distant blocks recede a little without washing out the shore.
        float edge=smoothstep(1340.,1983.,max(-p.x,-p.y));
        float haze=.23*smoothstep(160.,2230.,distanceBack)+.32*edge;
        vec3 horizon=mix(vec3(.112,.147,.227),vec3(.57,.68,.80),day);
        rgb=mix(rgb,horizon,harbourLens.w*haze);
    }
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
    // Ground intersection of the same ray used by clipPoint and Camera.ground.
    vec2 relative=(uv-.5-.5*harbourLens.xy)*extent;
    float along=-(relative.y+focus.z*up.z)/(eye.z-harbourLens.z*relative.y);
    float side=relative.x*(1.-harbourLens.z*along);
    vec3 p=vec3(focus.xy+across.xy*side+forwardAxis()*along,0.);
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
        rgb=grade(day,night,p,vec3(0.,0.,1.),data.b>.8?2u:0u);
    }
    gl_FragDepth=clamp(.5+.5*project(p).z,0.,1.);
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

// @harbourGlow
uniform highp sampler2D negative;
out vec4 exposed;
void main(){
  vec2 uv=gl_FragCoord.xy/resolution;
  vec2 texel=1./vec2(textureSize(negative,0));
  vec3 lightSum=vec3(0.);
  for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
   vec3 c=textureLod(negative,uv+vec2(float(i),float(j))*texel*1.18,.28).rgb;
   float peak=max(c.r,max(c.g,c.b));
   float cut=.4+.37*smoothstep(-6.,4.,light.w);
   lightSum+=c*smoothstep(cut-.13,cut+.32,peak);
  }
  exposed=vec4(lightSum*.111111,1.);
}
// @harbourFinish
uniform highp sampler2D negative, halation;
out vec4 exposed;
vec3 tonemap(vec3 rgb){
  vec3 c=max(vec3(0.),rgb);
  float y=dot(c,vec3(.24,.68,.08));
  vec3 high=c+(c-y)*(.185+.15*(1.-smoothstep(.0,.65,y)));
  float day=smoothstep(-8.,10.,light.w);
  float sunset=exp(-.011*pow(abs(light.w-2.),2.))*(1.-sky.x);
  float sh=1.-smoothstep(.0,.45,y);
  high+=vec3(-.008,.006,.019)*sh;
  high+=vec3(.034,.002,-.03)*.16*(.48+.7*y);
  high*=mix(vec3(1.06,1.,.993),vec3(1.,.982,.965),day);
  high*=1.048;
  high+=(.023+.037*sunset)*sin(clamp(high,0.,1.)*3.14159);
  high=mix(high,(high*.94+.047)*high*1.28,vec3(.115,.136,.16));
  high+=vec3(.003,.007,.017)*sh;
  return min(high,mix(high,vec3(1.)-.135*exp(-(max(high,.865)-.865)*7.407),step(.865,high)));
}
void main(){
 vec2 uv=gl_FragCoord.xy/resolution;
 vec3 base=textureLod(negative,uv,0.).rgb;
 vec3 rgb=base;
 vec3 haze=textureLod(halation,uv,1.35).rgb*.44+textureLod(halation,uv,2.84).rgb*.41+textureLod(halation,uv,4.5).rgb*.46+textureLod(halation,uv,5.75).rgb*.37;
 vec3 b=haze*.46;
 rgb+=b*(1.-rgb*.64);
 float vignette=1.-.21*smoothstep(.18,.794,length(uv-.5));
 rgb=tonemap(rgb)*vignette;
 float grain=(hash(gl_FragCoord.xy)-.5)*.008;
 exposed=vec4(mix(base,rgb+grain,harbourLens.w),1.);
}

#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
uniform sampler2D day, night, surface, heights, dome, roofMap;
uniform vec4 roofMotion;
uniform float eventGlow;
uniform vec2 origin, rotation, atlas;
uniform float zoom, squash, pitch;
uniform vec3 sun;              // normalized horizontal E/S, altitude in degrees
uniform vec4 season;           // winter, autumn, spring, snow study
uniform float occupied,cloudiness;
out vec4 color;

/*SURFACE_HEIGHT*/
/*ARCHITECTURE*/
float band(float a,float b,float c,float d,float x) {
    return smoothstep(a,b,x)*(1.-smoothstep(c,d,x));
}
float hash(vec2 xy) {
    vec3 p=fract(xy.xyx*vec3(.1031,.1030,.0973));
    p+=dot(p,p.yzx+33.33);
    return fract((p.x+p.y)*p.z);
}
// Ballpark-local axes point along the base line (u) and towards home (d).
// All dimensions below use ballpark.py's 1.5 m voxels. Matching 3D panels
// use the same two parabolic spans and the same rotation around the drum.
const vec2 centre=vec2(-170.3575,102.0361);
const mat2 bowlAxes=mat2(.9612617,.2756374,-.2756374,.9612617);
const float capCurve=15./(71.*71.);
const float rearCurve=16./(64.5*64.5);
const float frontCurve=17./(69.*69.);
vec2 swing(){return vec2(-roofMotion.y,roofMotion.x);}

vec2 worldAt(vec2 p,float z){
    vec2 v=(p-origin)/zoom;
    v.y=(v.y+z)/squash;
    return mat2(rotation.x,-rotation.y,rotation.y,rotation.x)*v;
}

// Signed edge distances soften the penumbra independently of travel speed.
float obstruction(float edge,float delta){
    return smoothstep(-.8,.8,edge)*smoothstep(.3,2.7,delta);
}
float roofShadow(vec2 q,float z){
    float r=length(q), h=44.-capCurve*dot(q,q)-z;
    float a=obstruction(min(71.-r,-q.y-30.),h);
    float b=obstruction(min(71.-r,dot(swing(),q)-30.),h+3.);
    float c=obstruction(min(64.5-abs(q.x),16.5-abs(q.y-roofMotion.z+15.5)),
                        51.-rearCurve*q.x*q.x-z);
    float d=obstruction(min(69.-abs(q.x),16.5-abs(q.y-roofMotion.w-15.5)),
                        56.-frontCurve*q.x*q.x-z);
    return max(max(a,b),max(c,d));
}

// Intersect a screen ray o + v*z with z = peak - k*r². The barrel
// vaults have no curvature in d. The foremost intersection wins.
float skin(vec2 o,vec2 v,float peak,float k){
    float a=k*dot(v,v), b=.5+k*dot(o,v), c=k*dot(o,o)-peak;
    return (-b+sqrt(max(0.,b*b-a*c)))/a;
}
float rib(float spacing,float x){
    float d=abs(mod(x+spacing*.5,spacing)-spacing*.5);
    return 1.-smoothstep(.09,.51,d);
}
// Height, membrane reflectance, light and subpixel coverage. Carry coverage
// separately so a moving edge never blends the bowl into the upper skin.
void layer(inout vec4 hit,float z,float value,float lamp,float edge){
    if(z<=hit.x||edge<=-.42)return;
    float a=smoothstep(-.42,.42,edge);
    float cover=a+(1.-a)*hit.a;
    hit=vec4(z,mix(hit.yz,vec2(value,lamp),a/max(.0001,cover)),cover);
}

// The straight tracks hang on two fixed decks outside the curved bowl.
// Their skirts keep the field sealed along the shorter rear arch.
void rail(inout vec4 hit,vec2 o,vec2 v,float u){
    vec2 nearPlane=(vec2(u+3.75,32.)-o)/v;
    bool longWall=nearPlane.x<nearPlane.y;
    float z=min(nearPlane.x,nearPlane.y);
    vec2 q=o+v*z;
    float drop=28.5-z;
    float inside=longWall?min(32.-q.y,q.y+63.):3.75-abs(q.x-u);
    if(inside>=-.42 && drop>=0. && drop<28.5){
        float column=abs(mod(q.y+3.,8.)-4.);
        float mask=drop<3.5 || !longWall ? inside:min(inside,1.2-column);
        float value=.415+.115*rib(2.,drop)-.09*step(2.,drop);
        float lamp=.38*band(.7,1.1,1.7,2.,drop)*step(1.2,column);
        layer(hit,z,value,lamp,mask);
    }
    q=o+v*28.5;
    float d=abs(q.x-u);
    float edge=min(3.75-d,min(32.-q.y,q.y+63.));
    layer(hit,28.5,.48+.22*rib(3.,q.x)-.08*rib(4.,q.y),0.,edge);
}

// Quarter-domes. The fixed north cap and the moving south cap have the
// same centre of curvature, but the latter runs on the higher circular rail.
void cap(inout vec4 hit,vec2 o,vec2 v,vec2 axis,float peak){
    float u=dot(v,v), b=dot(o,v);
    float det=b*b-u*(dot(o,o)-71.*71.);
    float rim=(-b+sqrt(max(0.,det)))/u;
    float facing=dot(axis,v);
    float cut=facing<-.0001?(30.-dot(axis,o))/facing:1.e4;
    float side=min(rim,cut);
    vec2 q=o+v*side;
    float drop=peak-capCurve*dot(q,q)-side;
    bool fascia=cut<rim;
    float lip=fascia?2.6:peak-43.;
    if(det>=0. && side>hit.x && drop>=0. && drop<lip+.42){
        float edge=fascia?71.-length(q):dot(q,axis)-30.;
        float lamps=fascia?0.:pow(.5+.5*cos(atan(q.y,q.x)*24.),6.);
        layer(hit,side,.38-.05*step(1.,drop),lamps*.17,min(edge,lip-drop));
    }
    float z=skin(o,v,peak,capCurve);
    q=o+v*z;
    float along=dot(q,axis);
    float edge=min(71.-length(q),along-30.);
    if(edge<-.42)return;
    float across=dot(q,vec2(axis.y,-axis.x));
    float radius=length(q);
    float web=atan(across,along)*61.;
    // The standing seams and radial battens stay attached to the leaves.
    float ink=.735-.10*pow(radius/71.,2.)-.066*q.x/71.;
    ink-=.07*rib(8.,web)+.048*rib(8.,radius)+.055*rib(2.,z);
    ink+=.04*rib(8.,web+.74)+.065*(1.-smoothstep(.2,1.5,edge));
    ink-=.088*band(1.,1.6,2.,2.6,edge);
    layer(hit,z,ink,0.,edge);
}

void vault(inout vec4 hit,vec2 o,vec2 v,float shift,float halfSpan,float peak,float k){
    // Both planes have positive camera-facing components at this fixed yaw.
    vec2 nearPlane=(vec2(halfSpan,shift+16.5)-o)/v;
    bool end=nearPlane.x<nearPlane.y;
    float side=min(nearPlane.x,nearPlane.y);
    vec2 q=o+v*side;
    float drop=peak-k*q.x*q.x-side;
    float width=halfSpan-abs(q.x);
    float depth=16.5-abs(q.y-shift);
    if(side>hit.x && drop>=0. && side>28. && min(width,depth)>=-.42){
        // End housings and the leading box truss. The seals span the
        // last sliver of sky as the higher arch meets the southern leaf.
        float seal=smoothstep(10.,15.5,shift);
        float thickness=end?peak-k*q.x*q.x-28.:mix(4.5,13.,seal);
        float brace=abs(drop-2.-2.*abs(mod(q.x,8.)-4.)/4.);
        float value=.49+.072*(1.-smoothstep(.15,.8,brace))+.026*rib(3.,drop);
        value+=.14*(1.-smoothstep(.15,1.8,drop));
        value+=.065*(1.-smoothstep(.1,.74,abs(drop-4.)));
        float lamp=.82*(1.-smoothstep(.63,2.23,abs(drop-1.6)))*
            (1.-smoothstep(2.,2.75,abs(mod(q.x+9.,18.)-9.)));
        if(end){
            value+=.065*rib(4.,q.y-shift);
            lamp=.23*band(5.,6.,7.,8.,drop)*(1.-rib(6.,q.y-shift));
        }
        layer(hit,side,value,lamp,min(thickness-drop,end?depth:width));
    }
    float z=skin(vec2(o.x,0.),vec2(v.x,0.),peak,k);
    q=o+v*z;
    float d=q.y-shift;
    float edge=min(halfSpan-abs(q.x),16.5-abs(d));
    if(edge<-.42)return;
    float ink=.817-.094*q.x/halfSpan-.105*pow(abs(q.x)/halfSpan,2.);
    ink-=.103*rib(10.,q.x)+.029*rib(8.,d)+.036*rib(2.,z);
    ink+=.05*rib(10.,q.x+.86)+.038*(1.-smoothstep(.3,1.3,edge));
    ink-=.039*band(1.1,1.7,2.3,2.85,edge);
    layer(hit,z,ink,0.,edge);
}

vec4 panels(vec2 p,float z){
    vec2 o=bowlAxes*(worldAt(p,0.)-centre)/1.5;
    vec2 v=bowlAxes*rotation.yx/squash;
    vec4 hit=vec4(z/1.5,0.,0.,0.);
    rail(hit,o,v,-66.7);
    rail(hit,o,v,66.7);
    cap(hit,o,v,vec2(0.,-1.),44.);
    cap(hit,o,v,swing(),47.);
    vault(hit,o,v,roofMotion.z-15.5,64.5,51.,rearCurve);
    vault(hit,o,v,roofMotion.w+15.5,69.,56.,frontCurve);
    hit.x*=1.5;
    return hit;
}

// Project the receiving voxel back to survey metres. Look up-sun along
// the two-metre skyline. Near samples resolve parapets, far ones towers.
// Three soft comparisons keep the shadow edge quiet as the sun moves.
float sunlight(vec2 pixel,float z,vec2 normal) {
    vec2 world=worldAt(pixel,z);
    vec2 here=(world+normal*2.4-atlas)/pitch;
    float slope=tan(radians(max(2.,sun.z)));
    float cover=0.;
    vec2 extent=vec2(textureSize(heights,0));
    // Grazing light through the moving arches otherwise resolves as a row
    // of flashing stripes. Refine only the stadium and its immediate rim.
    bool closeUp=dot(world-centre,world-centre)<143.*143.;
    int samples=closeUp?96:24;
    for(int i=0;i<samples;++i){
        float f=float(i)*(24./float(samples));
        float dist=4.+f*2.+f*f*.68;
        float h=texture(heights,(here+sun.xy*dist/pitch)/extent).r*510.;
        vec2 local=world+sun.xy*dist-centre;
        float panel=0.;
        float ray=z+slope*dist;
        if(dot(local,local)<143.*143. && ray<85.){
            // Strip the parked roof from the static canopy. Preserve the
            // rising seating tiers and drum underneath.
            float radius=length(local);
            if(radius<110.)h=min(h,4.5+37.5*smoothstep(61.,103.,radius));
            panel=roofShadow(bowlAxes*local/1.5,ray/1.5);
        }
        float block=max(panel,smoothstep(1.,5.+dist*.022,h-ray));
        cover=max(cover,block*(1.-smoothstep(265.,410.,dist)));
    }
    return (1.-cover)*smoothstep(-.8,5.,sun.z);
}
void main(){
    ivec2 xy=ivec2(gl_FragCoord.x, float(textureSize(day,0).y)-gl_FragCoord.y);
    vec2 p=vec2(xy)+.5;
    vec3 D=texelFetch(day,xy,0).rgb, N=texelFetch(night,xy,0).rgb;
    vec3 meta=texelFetch(surface,xy,0).rgb;
    int m=int(round(meta.r*255.));
    float z=surfaceHeight(meta);
    ivec2 tile=xy-ivec2(0,600);
    bool region=all(greaterThanEqual(tile,ivec2(0))) && all(lessThan(tile,textureSize(roofMap,0)));
    float stadium=0.;
    if(m==187 && region){
        // The original static plates hold an old partly open roof. Replace
        // exactly its footprint with an unobstructed stadium and backdrop.
        vec2 mask=texelFetch(roofMap,tile,0).rg;
        D=texelFetch(dome,tile,0).rgb;
        N=texelFetch(dome,tile+ivec2(textureSize(roofMap,0).x,0),0).rgb;
        z=mask.r*(255./4.);
        stadium=(z*2.+1.)/255.;
        if(mask.g<.5)m=0;
    }
    float alt=sun.z;
    float lit=smoothstep(-9.,10.,alt);
    float dawn=smoothstep(.0,.4,sun.x);
    float gold=band(-4.,1.,5.,18.,alt);
    float blue=band(-11.,-5.,-2.,5.,alt);
    bool wall=m>0 && m<=180;
    bool roof=m==181;
    bool tree=m==184;
    bool park=m==183;
    float angle=radians(float(m-1)*2.);
    vec2 normal=wall?vec2(cos(angle),sin(angle)):vec2(0.);
    float facing=wall?max(0.,dot(normal,sun.xy)):1.;
    float beam=alt>-.8?sunlight(p,z,normal):0.;
    float exposure=facing*beam;
    float key=smoothstep(-2.,6.,alt)*(1.-.79*cloudiness);
    gold*=1.-.9*cloudiness;
    // Cool diffuse stone and warmer direct light, leaving the midnight
    // edition's cast shadows intact when the sun is below the horizon.
    vec3 tint=mix(vec3(.81,.87,.98),vec3(1.17,1.11,1.035),exposure);
    D*=mix(vec3(1.),tint,key);
    float winter=season.x;
    D*=mix(vec3(1.),vec3(.934,.999,1.077),winter);
    if(tree||park){
        float variation=hash(floor(p/7.));
        D=mix(D,D.g*vec3(1.45,.79,.32),season.y*(tree?.68+.29*variation:.32));
        D=mix(D,D.g*vec3(.91,1.12,.54),season.z*.48);
        D=mix(D,D.g*vec3(.86,.93,1.03),winter*.77);
    }
    if(m==189){
        // A light dusting on deck ledges. Keep the glass and moving ring clear.
        float dust=season.w*(.30+.16*hash(floor(p*.5)));
        D=mix(D,vec3(.78,.86,.96)*(.72+.28*exposure),dust);
        N+=dust*vec3(.11,.16,.22)*(.48+1.6*N.b);
    }
    if(roof||park||tree){
        float fall=season.w*(tree?.36:(park?.65:.73));
        float frost=fall*(.74+.26*hash(floor(p*.5)));
        D=mix(D,vec3(.76,.85,.95)*(.61+.39*exposure)+.17*D,frost);
        N+=frost*vec3(.108,.157,.224)*(.38+3.*N.b);
    }
    // Keep dawn diffuse over the tracks, and let individual panes reflect
    // the evening sky. The visible sides of this camera look mostly east.
    float pane=wall?smoothstep(.24,.52,D.b)*(.48+.52*meta.b):0.;
    float glint=gold*mix(.28,1.,smoothstep(0.,95.,z))*(.2+.8*beam)*(roof?.79:(.23+.77*facing)+pane*.62);
    vec3 warm=mix(vec3(.33,.115,-.037),vec3(.19,.11,.06),dawn);
    D+=glint*warm*smoothstep(.09,.38,D.g);
    D*=mix(vec3(1.),vec3(1.085,.856,.80),gold*(1.-dawn));
    vec3 city=mix(N,D,lit);
    city+=blue*vec3(.038,.053,.123)*(.5+city.b);
    float haze=(m==188||park?1.:.23)*(1.-smoothstep(2.,95.,z));
    city+=dawn*(blue*.55+gold*.75)*haze*vec3(.088,.14,.173);
    // Separate threshold ranges. An illuminated voxel and its halo share
    // the same underlying city plate. Neighbouring floors wake in cohorts.
    if(m==185||m==0||m==188){
        float lamp=1.-smoothstep(-2.7,2.6,alt);
        city=mix(city,max(city,N),lamp*smoothstep(.19,.5,N.r));
    }else if((m==182 || wall || roof)&&lit<1.){
        vec3 world=vec3(worldAt(p,z),z);
        float threshold=-1.25-4.7*meta.b;
        float on=1.-smoothstep(threshold-2.,threshold+2.,alt);
        float glow=(m==182?1.:smoothstep(.26,.59,N.r));
        vec3 quiet=min(N,vec3(.087,.124,.19));
        vec3 windows=mix(quiet,windowLight(N,world,occupied,0u),on);
        city=mix(city,mix(windows,D,lit),glow*(1.-smoothstep(0.,7.,alt)));
        city+=(1.-lit)*crownLight(world,roof?1.:0.);
    }
    if(m==187){
        city+=(1.-lit)*bowlLight(worldAt(p,z)-centre,z,eventGlow);
    }
    if(region){
        vec4 panel=panels(p,z);
        if(panel.a>0.){
            float shine=alt>-.8?sunlight(p,panel.x,vec2(0.)):0.;
            float v=panel.y;
            vec3 shell=vec3(.94,1.,1.055)*v*(.77+.32*shine);
            shell+=gold*vec3(.14,.046,.01)*shine;
            shell=mix(shell,vec3(.88,.935,1.)*(.79+.19*shine),season.w*.62*smoothstep(.42,.69,v));
            vec3 steel=vec3(.32,.44,.59)*v*v+vec3(.018,.04,.079);
            steel+=domeLight(worldAt(p,panel.x)-centre,panel.x,eventGlow);
            steel+=panel.z*vec3(.40,.58,.76)*(.65+.35*eventGlow);
            steel+=season.w*vec3(.06,.08,.104)*v;
            city=mix(city,mix(steel,shell,lit)+blue*vec3(.022,.038,.083),panel.a);
            if(panel.a>.5)stadium=(panel.x*2.+1.)/255.;
        }
    }
    // RGB is the lit city. The fourth channel is read only by precipitation.
    color=vec4(city,stadium);
}

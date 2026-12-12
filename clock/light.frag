#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
uniform sampler2D day, night, surface, heights, dome, roofMap;
uniform int roofFrame;
uniform float eventGlow;
ivec2 tile(){return ivec2(roofFrame%12,roofFrame/12);}
uniform vec2 origin, rotation, atlas;
uniform float zoom, squash, pitch;
uniform vec3 sun;              // normalized horizontal E/S, altitude in degrees
uniform vec4 season;           // winter, autumn, spring, snow study
uniform float occupied,cloudiness;
out vec4 color;

/*SURFACE_HEIGHT*/
float band(float a,float b,float c,float d,float x) {
    return smoothstep(a,b,x)*(1.-smoothstep(c,d,x));
}
float hash(vec2 xy) {
    vec3 p=fract(xy.xyx*vec3(.1031,.1030,.0973));
    p+=dot(p,p.yzx+33.33);
    return fract((p.x+p.y)*p.z);
}
// Project the receiving voxel back to survey metres. Look up-sun along
// the two-metre skyline. Near samples resolve parapets, far ones towers.
// Three soft comparisons keep the shadow edge quiet as the sun moves.
float sunlight(vec2 pixel,float z,vec2 normal) {
    vec2 v=(pixel-origin)/zoom;
    v.y=(v.y+z)/squash;
    vec2 world=mat2(rotation.x,-rotation.y,rotation.y,rotation.x)*v;
    vec2 here=(world+normal*2.4-atlas)/pitch;
    float slope=tan(radians(max(2.,sun.z)));
    float cover=0.;
    vec2 extent=vec2(textureSize(heights,0));
    for(int i=0;i<24;++i){
        float f=float(i);
        float dist=4.+f*2.+f*f*.68;
        float h=texture(heights,(here+sun.xy*dist/pitch)/extent).r*510.;
        vec2 local=world+sun.xy*dist-vec2(-170.3575,102.0361);
        if(length(local)<110.){
            ivec2 ij=ivec2(floor(local/2.+64.));
            float panel=texelFetch(roofMap,tile()*128+ij,0).r*255.;
            h=max(panel,min(39.,h));
        }
        float block=smoothstep(1.,5.+dist*.022,h-z-slope*dist);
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
    }else if(m==182 || wall || roof){
        float threshold=-1.25-4.7*meta.b;
        float on=1.-smoothstep(threshold-2.,threshold+2.,alt);
        float office=smoothstep(occupied-.13,occupied+.13,fract(meta.b*5.73));
        float glow=(m==182?1.:smoothstep(.26,.59,N.r));
        vec3 quiet=min(N,vec3(.087,.124,.19));
        vec3 windows=mix(quiet,N,on*(1.-.75*office));
        city=mix(city,mix(windows,D,lit),glow*(1.-smoothstep(0.,7.,alt)));
    }
    if(m==187){
        // The bowl sits behind the moving shell, with a soft event wash
        // along the concourse. The three moving leaves share a depth test.
        ivec2 at=xy-ivec2(24,616);
        vec3 panel=texelFetch(dome,tile()*336+at,0).rgb;
        float height=panel.b*255.;
        float gate=band(865.,899.,935.,968.,p.y);
        city+=eventGlow*(1.-lit)*gate*vec3(.13,.083,.032);
        if(height>0. && height>=min(z-2.,37.)){
            float v=panel.r;
            float shine=alt>-.8?sunlight(p,height,vec2(0.)):0.;
            vec3 shell=vec3(.94,1.,1.055)*v*(.77+.32*shine);
            shell+=gold*vec3(.14,.046,.01)*shine;
            shell=mix(shell,vec3(.88,.935,1.)*(.79+.19*shine),season.w*.62*smoothstep(.42,.69,v));
            vec3 steel=vec3(.32,.44,.59)*v*v+vec3(.018,.04,.079);
            steel+=panel.g*vec3(.40,.58,.76)*(.65+.35*eventGlow);
            steel+=season.w*vec3(.06,.08,.104)*v;
            city=mix(steel,shell,lit)+blue*vec3(.022,.038,.083);
        }
    }
    color=vec4(city,1.);
}

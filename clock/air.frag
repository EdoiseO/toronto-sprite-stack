#version 300 es
precision highp float;
precision highp sampler2D;
uniform sampler2D city,surface,night,field;
uniform vec4 sky,water,wind;
uniform float squall,depthSlope;
/*SURFACE_HEIGHT*/
out vec4 color;
float hash(vec2 p) {
    vec3 b=fract(p.xyx*vec3(.1031,.1030,.0973));
    b+=dot(b,b.yzx+33.33);
    return fract((b.x+b.y)*b.z);
}
float noise(vec2 p) {
    vec2 f=fract(p); f=f*f*(3.-2.*f);
    vec2 i=floor(p);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
               mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
void main(){
    vec2 size=vec2(textureSize(city,0)),uv=gl_FragCoord.xy/size;
    vec2 point=vec2(uv.x,1.-uv.y),p=point*size;
    vec3 rgb=texture(city,uv).rgb;
    vec3 meta=texture(surface,point).rgb;
    int mat=int(round(meta.r*255.));
    float height=surfaceHeight(meta);
    // Use the actual moving roof in the mist and freezing-rain passes.
    float stadium=texelFetch(field,ivec2(gl_FragCoord.xy),0).a;
    if(stadium>0.){
        height=stadium*(255./2.)-.5;
        mat=187;
    }
    float t=wind.x, w=wind.y, daylight=smoothstep(-8.,11.,wind.z);
    vec2 advect=vec2(t*w*74.,t*3.);
    vec2 air=(floor(p*.33)*3.-advect)*vec2(.0021,.0037);
    float cloud=noise(air)*.68+noise(air*2.37+.16*t*.12)*.32;
    float ground=1.-smoothstep(5.,190.,height);
    float bright=max(max(rgb.r,rgb.g),rgb.b);
    float protect=smoothstep(.35,.95,bright)*(1.-daylight);
    float cover=smoothstep(.01,1.,sky.x);
    float broken=4.*cover*(1.-cover);
    float shade=clamp(cover+broken*(cloud-.5)*1.65,0.,1.);
    vec3 steel=vec3(.78,.88,1.04);
    rgb*=mix(vec3(1.),steel,shade*(.32+.68*daylight)*(1.-protect));
    rgb*=1.-.17*shade*daylight;
    if(mat==184 && abs(w)>.3){
        // Dapple the canopy in short windswept bands.
        rgb*=.96+.18*noise((p-advect*1.65)*.052);
    }
    if(water.x>0.){
        bool hard=mat==0||mat==188||mat==185;
        float wet=water.x;
        float grain=hash(floor(p*vec2(.6,.29)));
        if(hard){
            // Patchy asphalt with broken glints pulled towards the camera.
            // Sample the actual passing headlights and permanent lamp cores.
            vec3 shine=vec3(0.);
            for(int i=1;i<=7;++i){
                float d=float(i);
                vec2 q=uv+vec2((grain-.5)*2.,d*d*.63)/size;
                vec3 lamp=texture(city,q).rgb;
                float energy=smoothstep(.23,.86,max(lamp.r,lamp.g));
                shine=max(shine,lamp*energy*(1.-.10*d));
            }
            vec3 base=texture(night,point).rgb;
            float pool=smoothstep(.09,.34,base.r);
            float streak=.32+.68*grain;
            rgb*=1.-wet*.30*(1.-protect);
            rgb+=wet*streak*(shine*.84+pool*vec3(.27,.154,.064)*(1.-daylight)
                           +vec3(.045,.082,.13)*(.35+.65*daylight));
        }else if(mat==181||mat==187){
            rgb=mix(rgb,rgb*vec3(.74,.85,.96),.57*wet);
        }
        if(water.y>0. && (mat==181||mat==188||mat==184||mat==187||hard)){
            vec2 down=vec2(0.,2.)/size;
            float s=texture(field,uv-down).a;
            float other=s>0.?s*(255./2.)-.5:surfaceHeight(texture(surface,point+down).rgb);
            float edge=abs(other-height)/510.;
            float sheen=.25+.75*pow(.5+.5*sin(p.x*.025+p.y*.011+t*.38),6.);
            rgb+=water.y*vec3(.29,.44,.55)*sheen*
                 (.135+.8*smoothstep(.003,.035,edge)+.47*step(.947,grain));
        }
        if((hard||mat==181||mat==187) && water.z>0.){
            // Intermittent tiny impacts on horizontal surfaces.
            vec2 cell=floor(p/16.);
            float seed=hash(cell);
            vec2 q=mod(p,16.)-vec2(3.+seed*10.,4.+hash(cell+15.)*8.);
            float age=fract(t*1.7+seed*51.);
            float ring=1.-smoothstep(.45,1.25,abs(length(q*vec2(1.,1.84))-age*13.));
            if(age<.28 && seed<.27*water.z)rgb+=ring*(.28-age)*vec3(.57,.83,1.);
        }
    }
    if(sky.y>0.){
        float drift=noise((p-advect*.61)*vec2(.0031,.011));
        float depth=mix(.62,1.,1.-point.y);
        float veil=mix(.16+.84*ground,.12,sky.z);
        veil=mix(veil,.50+.5*depth,sky.w);
        // Snow fills the air between the viewer and every visible surface.
        // Measure that path along the camera axis, including on tall facades.
        float path=clamp(depth-.38*height/(size.y*depthSlope),.38,1.);
        float airborne=smoothstep(0.,.95,squall);
        veil=mix(veil,path,.36*squall+.61*airborne);
        float density=sky.y*veil*(.44+.41*cloud+.30*drift);
        vec3 fog=mix(vec3(.22,.29,.405),vec3(.765,.826,.88),daylight);
        fog=mix(fog,mix(vec3(.34,.22,.20),vec3(.94,.774,.607),daylight),sky.w);
        // The same moving bank crosses buildings, street lamps and antenna.
        float bank=noise((p-advect*1.8)*vec2(.0019,.006));
        float squallMask=smoothstep(.55,.99,squall);
        fog+=vec3(.080,.070,.064)*squallMask*(1.-.78*daylight);
        density+=squallMask*path*(.15+.26*smoothstep(.24,.86,bank));
        // Low stratus drifts across the whole scene, enveloping high floors.
        // Leave the lower streets open beneath its undulating base.
        float stratus=0.;
        if(sky.z>0.){
            float base=174.+(drift-.5)*162.+(cloud-.5)*105.;
            // Sight lines to the blocks behind the bank pass through it too.
            float sheet=1.-smoothstep(.32,.74,point.y+.23*(drift-.5)+.19*(bank-.5));
            float column=smoothstep(base-65.,base+98.,height);
            stratus=sky.z*mix(.68*column,1.,sheet*(.61+.33*cloud));
            density=mix(density,.72+.19*bank,stratus);
            fog+=vec3(.110,.077,.049)*(1.-daylight)*sky.z*(.48+.52*drift);
        }
        // Scatter the local colour of lit windows and beacons through the bank.
        float scatter=max(stratus,airborne);
        if(scatter>.0 && daylight<1.){
            vec3 lamps=vec3(0.);
            for(int i=0;i<4;i++){
                vec2 d=vec2((i&1)==0?-1.:1.,(i&2)==0?-1.:1.);
                vec3 s=textureLod(city,uv+d*3.5/size,0.).rgb;
                lamps+=max(s-vec3(.32),0.);
            }
            fog+=scatter*(1.-daylight)*lamps*.085;
        }
        float escape=mix(.78,.22,scatter);
        rgb=mix(rgb,fog,clamp(density*(1.-protect*escape),0.,.94));
    }
    if(wind.w>0.){
        // One localized, slow cloud illumination per 19 seconds, no strobe.
        float age=mod(t,19.)-6.;
        float glow=exp(-age*age*1.6)*exp(-dot((point-vec2(.84,.13))*vec2(5.,4.),
                                                (point-vec2(.84,.13))*vec2(5.,4.)));
        rgb+=vec3(.18,.205,.29)*glow*(.5+.65*cloud);
    }
    color=vec4(rgb,1.);
}

#version 300 es
precision highp float;
precision highp sampler2D;
uniform vec4 motion; // seconds, projected wind, solar elevation, compact screen
uniform float amount;
uniform int kind;
uniform sampler2D surface,city;
flat out vec2 particle;
out vec4 tint;
out vec2 local;
flat out int form;
float hash(uint n){
    n ^= n>>16; n*=0x7feb352du; n^=n>>15; n*=0x846ca68bu; n^=n>>16;
    return float(n)/4294967296.;
}
void main(){
    uint id=uint(gl_InstanceID)*13u+uint(kind)*131071u;
    float layer=hash(id),near=pow(layer,3.),phase=6.283*hash(id+1u);
    vec2 initial=vec2(hash(id+2u),hash(id+3u));
    vec2 size=vec2(textureSize(surface,0));
    float t=motion.x,w=motion.y;
    if(kind==4){
        // Six small bursts rise from the stands, then fall towards the turf.
        // Anchor the trajectories in the fixed camera's registered bowl.
        float angle=6.283185*(float(gl_InstanceID%6)/6.+.03+.15*(initial.x-.5));
        vec2 radial=vec2(cos(angle),sin(angle));
        float age=fract(t*(.18+.08*layer)+initial.y);
        float lift=1.-pow(1.-min(age/.25,1.),2.);
        float descent=max(0.,age-.25)/.75;
        float height=23.+(11.+9.*layer)*lift-(29.+9.*layer)*descent;
        vec2 offset=radial*(109.-(35.+44.*hash(id+6u))*sqrt(age));
        offset+=vec2(-radial.y,radial.x)*(sin(phase+t*2.9)*6.+(hash(id+7u)-.5)*45.*age);
        vec2 p=vec2(195.9,847.3)+offset*vec2(1.,.76148)-vec2(0.,height*1.44);
        float flip=phase+t*(3.5+hash(id+8u)*2.);
        vec2 corner=vec2(gl_VertexID&1,gl_VertexID>>1)-.5;
        vec2 paper=corner*vec2(1.+2.*abs(cos(flip)),4.8)*(1.+motion.w*.53);
        p+=mat2(cos(flip),-sin(flip),sin(flip),cos(flip))*paper;
        vec2 pos=p/size*2.-1.;
        gl_Position=vec4(pos.x,-pos.y,0.,1.);
        float dye=hash(id+9u);
        vec3 ink=dye<.31?vec3(.15,.56,1.):dye<.5?vec3(1.,.22,.18):
                 dye<.69?vec3(1.,.8,.29):vec3(.95,1.,1.);
        tint=vec4(ink,smoothstep(0.,.04,age)*(1.-smoothstep(.74,1.,age)));
        particle=vec2(p.y,height);
        local=corner*2.;
        form=kind;
        return;
    }
    float daylight=smoothstep(-6.,10.,motion.z);
    float cycle=6.283*(t-initial.x*2.)/18.;
    float gust=.5+.5*cos(cycle+1.48);
    float scale=.72+.6*hash(id+4u);
    float fall=(12.+30.*near)*scale;
    float sway=(8.+8.*layer)*sin(phase+t*(.63+.52*hash(id+5u)));
    float drift=w*(48.+101.*near);
    float width=1.6+4.6*near,length=width,angle=0.;
    float opacity=(.46+.42*layer)*(.84+.24*gust);
    float depth=29.+layer*735.;
    float gustIntegral=t+.96*sin(cycle+1.48);
    if(kind==0){
        fall=(355.+525.*near)*scale;
        width=1.25+1.36*near;
        length=(5.+17.*layer)*(.62+.68*amount);
        drift=w*fall*(.19+.33*hash(id+6u));
        angle=atan(drift*(.67+.67*gust),fall);
        opacity=(.19+.32*near)*(.58+.47*amount);
        sway=0.;
    }else if(kind==2){
        fall=(230.+155.*near)*scale;
        width=2.4+2.3*near;length=width*1.24;
        angle=atan(drift,fall);
    }else if(kind==3){
        depth=5.+28.*layer;
        drift*=1.65;
        angle=phase+3.*t;
        fall=9.*scale;
        width=3.+3.*near;length=width*1.8;
        opacity*=.8;
        sway+=14.*sin(t*2.3+phase);
    }else{
        drift+=scale*4.;
        if(amount>.8)drift*=1.52;
        opacity*=.74+.28*sin(t*1.3+phase);
    }
    vec2 travel=vec2(drift*gustIntegral+sway,fall*t+sin(phase+t)*2.);
    // Wrap out of view. A flake's path and illumination persist across frames.
    vec2 p=mod(initial*(size+96.)+travel,size+96.)-48.;
    vec2 uv=clamp(p/size,vec2(.001),vec2(.999));
    particle=vec2(p.y,depth);
    vec2 q=vec2(uv.x,1.-uv.y);
    vec3 light=textureLod(city,q,0.).rgb;
    light=max(light,textureLod(city,q+vec2(0.,.004),0.).rgb);
    light=max(light,textureLod(city,q-vec2(.003,0.),0.).rgb);
    float shine=smoothstep(.14,.68,light.r)*(1.-daylight);
    float warm=shine*smoothstep(.01,.17,light.r-light.b);
    vec3 ink=mix(vec3(.75,.86,1.),vec3(.99,1.,1.),.68*layer+.32*daylight);
    ink=mix(ink,vec3(1.,.85,.59),warm);
    // Sunlit flakes carry a blue shadow against pale winter rooftops.
    if(kind==1 && daylight>.3){
        ink=mix(ink,vec3(.27,.41,.59),.85*smoothstep(.58,.85,light.b));
    }
    opacity+=opacity*shine;
    if(kind==3)ink=mix(vec3(.79,.42,.13),vec3(.81,.73,.3),hash(id+7u))*(.51+.49*daylight);
    vec2 corner=vec2(gl_VertexID&1,gl_VertexID>>1)-.5;
    vec2 d=corner*vec2(width,length)*(1.+motion.w*.84);
    vec2 offset=mat2(cos(angle),-sin(angle),sin(angle),cos(angle))*d;
    vec2 pos=((p+offset)/size)*2.-1.;
    gl_Position=vec4(pos.x,-pos.y,0.,1.);
    tint=vec4(ink,opacity);
    local=corner*2.;form=kind;
}

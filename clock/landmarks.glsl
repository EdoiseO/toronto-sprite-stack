// @signs
layout(location=0) in vec3 position;
layout(location=1) in vec3 pigment;
layout(location=2) in vec3 materialUV;
uniform int landmarkPass;
flat out float surface;
flat out vec3 tint;
out vec2 uv;
out vec3 where;
void main(){
    surface=materialUV.x;
    uv=materialUV.yz;
    where=position;
    tint=pigment;
    vec3 p=position;
    if(landmarkPass==1)p.z=2.*waterLevel-p.z;
    if(surface>=20.&&surface<32.){
        // The colour magnitude carries a radius in survey metres.
        float radius=max(pigment.r,max(pigment.g,pigment.b));
        tint=pigment/radius;
        p+=radius*(across*(uv.x-.5)+up*(uv.y-.5))+eye*.14;
    }
    gl_Position=vec4(landmarkPass==2?shadowSpace(p):project(p),1.);
}
// @signLight
flat in float surface;
flat in vec3 tint;
in vec2 uv;
in vec3 where;
uniform vec4 beacon; // condition, temperature trend, animation, rink season
vec3 forecast(float t){
    vec3 bulb=beacon.x<.5?vec3(.11,1.,.37):beacon.x>2.5?vec3(.98,1.,1.):vec3(1.,.07,.12);
    // Frozen and reduced-motion scenes always show the lit phase.
    if(beacon.x>1.5&&beacon.z>.5)bulb*=.18+.82*smoothstep(-.45,.42,cos(t*4.4));
    return bulb;
}
void main(){
    float night=1.-smoothstep(-5.,9.,light.w);
    float t=seconds*beacon.z;
    int kind=int(surface+.5);
    vec3 rgb=tint;
    if(kind>=20&&kind<32){
        vec2 delta=uv*2.-1.;
        float glow=exp(-dot(delta,delta)*4.5)*night;
        if(kind==21)rgb=forecast(t);
        color=vec4(rgb,glow*(kind==21?.44:.21)*(1.-sky.y*.83));
        return;
    }
    #ifdef DISTRICT_STUDY
    if(kind>=32){
        int id=kind-32;
        vec2 xy=vec2(uv.x,1.-uv.y);
        if(id>=9&&id<=12){
            // Ten-second creative slots. Freeze on pause and reduced motion.
            int slot=int(floor(t*.1))%4;
            id=9+(id-9+slot)%4;
        }
        vec4 print=artwork(id,xy);
        if(print.a<.15)discard;
        rgb=print.rgb;
        if(id==36){
            // The two vinyl discs are stationary. A chase along successive
            // groups of neon tubes suggests rotation. Keep labels steady.
            vec2 p=(xy-vec2(.5,111./192.))*vec2(2.04,2.94);
            float r=length(p);
            if(r<.966){
                if(r<.347){
                    if(rgb.r<.45)rgb=vec3(.91,.055,.075)*(.72+.25*night);
                }else{
                    float f=(r-.347)*13.;
                    float band=floor(f);
                    float phase=atan(p.y,p.x)*3.+band*.76-t*3.3;
                    float chase=mix(.19,1.,smoothstep(-.31,.57,cos(phase)));
                    float beam=1.-smoothstep(.06,.22+min(.31,fwidth(f)),abs(fract(f)-.5));
                    rgb+=vec3(1.,.86,.74)*(.13+.87*night)*chase*(.18+beam);
                }
            }
        }
        if(id==32){
            float ray=sin(xy.x*21.+xy.y*2.8+.57*t+sin(xy.y*5.-.35*t));
            rgb+=vec3(.16,.5,.53)*smoothstep(.66,1.,ray)*(1.-xy.y)*rgb.g;
        }
        if(id==3||id==5||id==21||(id>=9&&id<=13)||(id>=22&&id<=26)||
           id==30||id==31||id==32||id==34){
            vec2 px=fract(xy*vec2(166.,94.));
            float mesh=1.-smoothstep(.002,.009,fwidth(uv.x));
            float dots=.85+.15*smoothstep(.02,.2,min(px.x,px.y));
            rgb*=mix(1.,dots,mesh);
            rgb+=.06*night*pow(max(0.,sin(xy.x*4.+xy.y-.41*t)),6.);
        }
        rgb*=mix(.87,1.17,night);
    }else
    #endif
    if(kind==0){
        rgb*=mix(.86-.2*sky.x,.195,night);
        if(season.w>.05)rgb=mix(rgb,vec3(.8,.86,.94)*(1.-.66*night),.31*season.w);
    }else if(kind==1){
        rgb*=mix(.83,1.15,night);
    }else if(kind==2){
        rgb=forecast(t)*(.87+.13*uv.y);
    }else if(kind==3){
        if(abs(beacon.y)>.5&&beacon.z>.5){
            float band=fract((where.z-78.)/15.-beacon.y*t*.67);
            rgb*=.19+.81*smoothstep(.06,.9,band);
        }else rgb*=.82;
    }else if(kind==4){
        // The pylon has a slow band of brighter diodes on event evenings.
        float sweep=fract(uv.x*.67+uv.y*.24-.23*t);
        rgb*=.7+.25*uv.y+.25*activity.z;
        rgb+=vec3(.06,.12,.21)*smoothstep(.76,.96,sweep)*activity.z;
    }else if(kind==5||kind==6){
        // Continuous, world-anchored ripples under all seven light trails.
        vec2 d=where.xy-vec2(286.,-1090.);
        vec2 pool=vec2(dot(d,vec2(.96126,-.27564)),dot(d,vec2(.27564,.96126)))-vec2(1.,18.);
        float glint=sin(pool.y*3.3+sin(pool.x*1.1+t)*1.3+t*.8)*cos(pool.x*.82+pool.y*.45-t);
        vec3 water=mix(vec3(.26,.52,.64),vec3(.045,.12,.205),night);
        vec3 ice=mix(vec3(.82,.91,.97),vec3(.29,.42,.54),night);
        rgb=mix(water+.025*glint,ice+.026*cos(length(pool)*.93),beacon.w);
        rgb+=night*.075*smoothstep(.29,.51,length(pool/35.));
        if(kind==6){
            float ripple=.56+.28*sin(uv.y*51.+uv.x*4.+t)+.16*sin(uv.y*103.-t);
            float path=(1.-smoothstep(.06,.46,abs(uv.x-.5+.04*sin(uv.y*41.+t))))*(1.-uv.y);
            rgb+=tint*path*mix(ripple,.32,beacon.w)*(.18+.82*night);
        }
    }else if(kind==7){
        rgb*=.7+.19*night;
    }else if(kind==8){
        rgb*=.89-.43*night;
    }else if(kind==9){
        vec2 tile=abs(fract(uv*vec2(24.,20.))-.5);
        float seam=smoothstep(.45,.49,max(tile.x,tile.y));
        rgb*=(.8-.47*night)*(1.-.18*seam);
    }
    color=vec4(atmosphere(rgb,where),1.);
}

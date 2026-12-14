// Lake Ontario. Inputs are east / south metres, water-side distance from
// the current bank, lower-left screen UV and the dark waterfront plate.
uniform highp sampler2D lakeReflection;
uniform vec4 lakeWind;  // seconds, roughness, downwind east / south
uniform vec4 lakeWater; // level, ice, rain, hail
uniform vec4 lakeSun;   // unit east / south / up, degrees above horizon
uniform vec4 lakeAir;   // cloud, snow cover, mist, pixels per metre
uniform vec3 lakeView;  // ground to camera

vec3 lakeRand(vec2 p){
    vec3 v=fract(p.xyx*vec3(.1031,.1030,.0973));
    v+=dot(v,v.yxz+33.33);
    return fract((v.xxy+v.yzz)*v.zyx);
}
float lakeNoise(vec2 p){
    vec2 i=floor(p),f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(lakeRand(i).r,lakeRand(i+vec2(1.,0.)).r,f.x),
               mix(lakeRand(i+vec2(0.,1.)).r,lakeRand(i+1.).r,f.x),f.y);
}

// A damp gravel strip is exposed at low water. The source map has no
// bathymetry, so this small reveal is an artistic shoreline cross section.
vec3 lakeBed(vec2 p,float exposed){
    float pebble=lakeRand(floor(p)).r;
    float dry=smoothstep(0.,3.4,exposed);
    vec3 gravel=mix(vec3(.20,.22,.22),vec3(.45,.403,.326),dry);
    gravel+=.08*step(.83,pebble)-.045*step(pebble,.14);
    return mix(gravel*.22,gravel,smoothstep(-9.,9.,lakeSun.w));
}

// Irregular shards. The two closest seeds give an inexpensive distance
// proxy for pressure cracks. The seed also controls the tint of each floe.
vec4 lakeCells(vec2 q){
    vec2 i=floor(q),f=fract(q);
    float first=9.,second=9.,tint=0.;
    float neighbour=0.,tone=0.;
    for(int y=-1;y<=1;++y)for(int x=-1;x<=1;++x){
        vec2 tile=vec2(x,y);
        vec3 seed=lakeRand(i+tile);
        vec2 r=tile+.1+.8*seed.xy-f;
        float d=dot(r,r);
        if(d<first){
            second=first;first=d;
            neighbour=tint;tint=seed.z;
            tone=seed.x;
        }else if(d<second){
            second=d;neighbour=seed.z;
        }
    }
    return vec4(sqrt(second)-sqrt(first),tint,fract(tint+neighbour),tone);
}

// Separate fast ice on the shore, wind-driven floes and solid winter cover.
// A solid sheet is anchored in world space. No wave, sparkle or ripple is
// visible under it, even when the user switches from a storm to Frozen.
vec4 lakeIce(vec2 p,float shore,float day,float gold){
    float amount=lakeWater.y;
    bool sheet=amount>.99;
    float bank=1.-smoothstep(4.,72.,shore);
    // The shelf stays put while the free floes drift at constant speed.
    // Varying the speed per pixel would stretch floes after a long session.
    float iceEdge=amount*(8.+48.*lakeNoise(p*.022))-shore;
    bool attached=sheet||iceEdge>=0.;
    vec2 drift=(.3+.47*lakeWind.y)*lakeWind.x*lakeWind.zw;
    vec2 q=attached?p:p-drift;
    float frost=lakeNoise(q*.021);
    float eddy=lakeNoise(q*.007+51.);
    float fleck=lakeRand(floor(q*.65)).g;
    vec2 bend=vec2(frost, lakeNoise(q*.032+18.))-.5;
    vec2 fine=vec2(lakeNoise(q*.11),lakeNoise(q*.083+53.))-.5;
    vec2 warped=q+bend*(sheet?21.:11.)+fine*3.7;
    vec4 cell=lakeCells(warped/(sheet?99.:38.));
    float density=amount*1.35-.34+.26*bank+1.04*(eddy-.5);
    float gap=attached?0.:.035+.18*cell.w+.048*fine.x;
    bool chip=false;
    if(!attached&&(cell.y>density||cell.x<gap)){
        // Fragments move a little faster than the large floating pans.
        vec4 shard=lakeCells((warped-.29*drift)/11.);
        if(shard.y>density*.24||shard.x<.23)return vec4(0.);
        cell=shard;gap=.23;chip=true;
    }
    float rim=1.-smoothstep(gap,gap+(attached?.037:.097),cell.x);
    float split=1.-smoothstep(.004,.022,cell.x);
    float grain=(step(.8,fleck)-step(fleck,.19))*.019;
    float snow=lakeAir.y*(.38+.62*smoothstep(.2,.65,frost));
    vec3 rgb=mix(vec3(.37,.57,.69),vec3(.74,.83,.88),.8*frost+.2*cell.w);
    rgb+=.036*(floor(5.*eddy)-2.)+grain;
    rgb+=.022*floor(4.*lakeNoise(q*vec2(.009,.09)+q.yx*vec2(.008,.036)));
    rgb=mix(rgb,vec3(.90,.943,.964)+grain,.78*snow);
    if(attached){
        // A few broken stress lines reach all the way across the sheet.
        // Other joints disappear under windblown snow and refrozen water.
        float stress=smoothstep(.16,.63,cell.z+.37*fine.x-.28*snow);
        rgb+=stress*(rim*vec3(.21,.166,.129)-split*vec3(.383,.32,.225));
        if(sheet&&cell.x<.37){
            vec4 hair=lakeCells(warped/37.);
            rgb+=.094*step(.72,hair.z)*(1.-smoothstep(.01,.045,hair.x))
                 *(1.-smoothstep(.07,.37,cell.x));
        }
    }else{
        rgb+=rim*vec3(.206,.157,.105);
        rgb-=vec3(.11,.118,.083)*(1.-smoothstep(.0,.033,cell.x-gap));
        if(chip)rgb+=.087;
    }
    if(!sheet)rgb+=.13*(1.-smoothstep(.35,1.4,abs(iceEdge)));
    rgb*=mix(vec3(.195,.267,.37),vec3(.98,1.,1.),day);
    rgb+=gold*vec3(.17,.056,.02)*(.6+.4*eddy);
    return vec4(rgb,1.);
}

// Vary both impact position and timing per patch. An expanding ring has a
// dark inner trough. Hail throws a second crown and leaves a bright core.
vec2 lakeDrops(vec2 p,float t,float amount,float hail,float pixel){
    float width=mix(15.,22.,hail);
    vec2 tile=floor(p/width);
    vec3 seed=lakeRand(tile+7.);
    float beat=t*(1.12+seed.x*.85)+seed.y;
    vec3 event=lakeRand(tile+floor(beat)*vec2(13.,37.));
    vec2 delta=(fract(p/width)-(.32+.36*event.xy))*width;
    float age=fract(beat),r=length(delta)+.29*sin(dot(p,vec2(.7,1.5))-t*2.3);
    float gate=step(event.z,(.75-.31*hail)*amount)*(1.-smoothstep(.05,.86,age));
    float crest=.5+age*width*.36;
    float rim=1.-smoothstep(.06,.74*pixel,abs(r-crest));
    float inner=1.-smoothstep(.1,.84*pixel,abs(r-crest+1.16*pixel));
    float crown=1.-smoothstep(.1,1.36*pixel,abs(r-crest*.46));
    float splash=(1.-smoothstep(0.,.36,age))*(1.-smoothstep(.65,1.8*pixel,r));
    return gate*vec2((.215+.12*hail)*rim-.118*inner+.19*hail*crown,
                     (.31+.6*hail)*splash);
}

// Low night sky and the warmer horizon reflected across the open harbour.
vec3 reflectedSky(float h){
  float sundown=exp2(-.013*pow(abs(light.w+0.7),2.))*(1.-sky.x*.67);
  float day=smoothstep(-8.,13.,light.w);
  vec3 cool=mix(vec3(.022,.038,.121),vec3(.121,.478,.763),day);
  vec3 low=mix(vec3(.29,.197,.38),vec3(1.,.785,.573),day);
  vec3 line=mix(vec3(.182,.149,.318),vec3(.975,.88,.764),day);
  vec3 dome=mix(cool,vec3(.175,.125,.368),sundown*.78);
  low=mix(low,vec3(1.,.432,.244),sundown*.9);
  line=mix(line,vec3(1.,.693,.388),sundown*.94);
  float airDepth=max(0.,h+.016);
  vec3 result=mix(dome,low,exp(-airDepth*7.9));
  result=mix(result,line,exp(-airDepth*24.));
  result+=vec3(.155,.21,.292)*exp(-airDepth*4.2)*day*(1.-sundown);
  vec3 cloud=mix(vec3(.064,.088,.158),vec3(.52,.63,.74),day)+(.13+.13*day)*exp(-airDepth*4.);
  result=mix(result,cloud,smoothstep(.15,1.,sky.x)*.92);
  result=mix(result,mix(vec3(.161,.187,.255),vec3(.695,.815,.887),day),sky.y*.82);
  return result;
}


vec3 lakeColor(vec2 worldXY,float shore,vec2 uv,vec3 nightTexel){
    vec2 p=(floor(worldXY*2.)+.5)*.5;
    float harbour=harbourLens.w;
    vec3 view=normalize(lakeView+(focus-vec3(worldXY,waterLevel))*(harbour/7350.));
    float sun=lakeSun.w,cloud=lakeAir.x;
    float day=smoothstep(-9.,10.,sun);
    float gold=smoothstep(-5.,1.,sun)*(1.-smoothstep(5.,18.,sun))*(1.-.86*cloud);
    float blue=smoothstep(-11.,-5.,sun)*(1.-smoothstep(-2.,5.,sun));
    float t=lakeWind.x,rain=lakeWater.z,hail=lakeWater.w;
    float pixel=clamp(1./max(.1,lakeAir.w),.69,1.75);
    vec2 hits=vec2(0.);
    if(rain+hail>0.)hits=lakeDrops(p,t,max(rain,hail),hail,pixel);
    if(lakeWater.y>.001){
        vec4 shard=lakeIce(p,shore,day,gold);
        if(shard.a>.5)return shard.rgb+hits.y*hail*vec3(.46,.6,.76);
    }

    vec2 along=lakeWind.zw;
    vec2 crosswind=vec2(-along.y,along.x);
    vec2 q=vec2(dot(p,along),dot(p,crosswind));
    float bank=(1.-smoothstep(2.,98.-36.*lakeWater.x,shore))*(1.-.33*lakeWater.x);
    float fetch=smoothstep(1.,57.,shore);
    float gust=lakeNoise(q*vec2(.008,.014)-vec2(.043*t,0.));
    float rough=lakeWind.y*(.56+.44*fetch)*(.65+.55*gust);
    float detail=smoothstep(.22,1.3,lakeAir.w*sqrt(max(.1,view.z)));
    float drift=lakeNoise(q*vec2(.029,.017)-vec2(.081*t,.013*t));
    float chop=lakeNoise(q*vec2(.086,.033)-vec2(.199*t,-.024*t));
    // Cross the prevailing swell with shorter wave trains. Each frequency
    // advances approximately at sqrt(g * wave number), in radians / second.
    vec4 phase=vec4(.139*q.x+.027*q.y, .261*q.x-.074*q.y,
                    .546*q.x+.111*q.y, 1.04*q.x-.32*q.y)
        +vec4(4.*gust,3.*drift,6.*drift+2.*chop,6.*chop)
        -t*vec4(1.18,1.63,2.34,3.27);
    vec4 waves=sin(phase);
    vec4 slopes=cos(phase);
    vec4 weight=vec4(.38,.29,.21,.12*detail);
    float ridge=dot(waves,weight);
    vec2 slope=along*dot(slopes,weight)+crosswind*dot(slopes,vec4(.12,-.23,.2,-.16*detail));
    slope*=.09+.5*rough;
    vec3 normal=normalize(vec3(-slope,1.));
    vec3 ray=reflect(-view,normal);
    float grazing=clamp(1.-ray.z,0.,1.);
    vec2 ahead=normalize(view.xy+vec2(.00001));
    vec2 acrossView=vec2(ahead.y,-ahead.x);
    float direction=max(0.,dot(-ahead,lakeSun.xy));
    float glow=gold*(1.-smoothstep(.26,.87,cloud));
    float toward=smoothstep(.22,.998,direction);
    float sunDot=max(0.,dot(ray,lakeSun.xyz));
    float sparkle=.5+.26*sin(q.x*.91+q.y*.39+4.1*drift-3.11*t)+.24*waves.w;
    float fleck=mix(.53,sparkle,detail);
    float chopMark=smoothstep(.48,.66,chop+.21*waves.z);
    float glint=smoothstep(.56,.7,ridge+chop*.24);
    float trough=1.-smoothstep(-.46,-.24,ridge);
    float streak=glint*chopMark*(.2+.8*smoothstep(.39,.71,fleck));
    float textureTone=(ridge*.52+chop*.26+.22*drift-.24);
    textureTone=floor(textureTone*9.+.5)/9.;

    // Blue-green shelves give way to deeper cobalt. Keep the colour steps
    // broad enough to read against the pixel-art piers and tiny boats.
    vec3 noon=mix(vec3(.077,.266,.365),vec3(.158,.41,.442),bank);
    noon=mix(noon,vec3(.196,.293,.353)+bank*vec3(.031,.045,.054),cloud*.8);
    vec3 base=mix(vec3(.031,.083,.138)+bank*vec3(.037,.059,.071),noon,day);
    base+=blue*vec3(.061,.061,.142);
    base+=vec3(.092,.126,.15)*grazing*(.28+.72*day);
    base+=vec3(.064,.099,.106)*(gust-.5)*(.33+.67*day);
    base+=vec3(.1,.145,.176)*textureTone*(.23+1.06*rough)*(.44+.56*day);
    base+=.029*(step(.7,fleck)-step(fleck,.26))*(.24+.76*day);
    base-=vec3(.028,.041,.046)*trough*(.36+rough);

    // The sunset moves from a cool violet sky reflection into copper
    // where the wave slopes face the sun. Keep shaded troughs blue.
    // A small spread of reflected azimuths gives a band of light even
    // in the orthographic view. Track the sun as the camera turns.
    float offAxis=dot(acrossView,lakeSun.xy+.54*slope)-.78*(uv.x-.5);
    float spread=offAxis/(.171+.29*rough);
    float amber=glow*(.078+toward*(.099+.764*exp(-spread*spread)))
                *(.34+.66*smoothstep(.5,.98,sunDot));
    float warmth=smoothstep(.611,.934,.42+.47*ridge+.19*chopMark+.21*drift-.32*trough);
    vec3 copper=mix(vec3(.674,.228,.163),vec3(1.,.584,.237),warmth);
    base=mix(base,vec3(.249,.147,.268)+.09*ridge,.41*glow);
    base=mix(base,copper,amber*(.112+.733*warmth));

    // Sample the real mirrored city, offset by the world-space slopes.
    // Distortion grows toward grazing views and in open, gusty water.
    vec2 shift=vec2(dot(slope,acrossView),dot(slope,ahead));
    vec2 offset=shift*mix(vec2(.029,.078)*(.7+.66*grazing),
                          vec2(.027,.049)*(.72+.67*grazing),harbour);
    offset.y+=(chop-.5)*(.002+.018*rough);
    vec4 mirror=textureLod(lakeReflection,clamp(uv+offset,.001,.999),0.);
    vec3 reflection=mirror.rgb*mix(vec3(.71,.84,.92),vec3(.87,.928,.987),harbour);
    float strength=mix((.46+.3*grazing)*(1.-.48*rough),
                       (.59+.32*grazing)*(1.-.41*rough),harbour)*(1.-.19*rain);
    if(harbour>0.)base=mix(base,reflectedSky(max(.034,abs(ray.z)))*vec3(.86,.91,.978),
                            harbour*(.16+.45*grazing)*(1.-.66*rough));
    vec3 rgb=mix(base,reflection,strength*mirror.a);
    rgb+=max(vec3(0.),mirror.rgb-.28)*mirror.a*(1.-day)*(.12+.49*chopMark);
    vec3 lights=max(nightTexel-vec3(.083,.143,.202),vec3(0.));
    vec3 path=max(vec3(0.),mirror.rgb-mirror.a);
    float shiver=.23+.91*chopMark+.5*glint+.21*waves.z+.42*fleck;
    rgb+=(.92*lights*smoothstep(1.,6.,shore)+path)*(1.-day)*max(0.,shiver);

    // Trace a short, broken trail below lit windows and moving ferries.
    // Jitter in world space to avoid stamping repeated silhouettes.
    if(day<1.){
        float reach=length(view.xy)*lakeAir.w/(2.*float(textureSize(lakeReflection,0).y));
        vec2 skim=uv+vec2(.49*offset.x,0.);
        float grit=lakeRand(floor(p*vec2(.67,1.73))).x;
        vec3 tail=vec3(0.);
        for(int i=0;i<4;i++){
            float d=float(i)+.19+.98*fract(grit+float(i)*.618)+.25*waves.w;
            vec2 at=skim+vec2(0.,3.57*d*reach);
            vec4 source=textureLod(lakeReflection,at,0.);
            float lit=smoothstep(.42,.87,max(source.r,source.g));
            tail+=source.rgb*lit*source.a*max(0.,1.-.237*d)*step(at.y,1.);
        }
        rgb+=(1.-day)*(.1+.23*shiver)*tail;
    }

    // Sun glitter breaks into short flickering bands. On stormy days the
    // highest crests turn white, with small run-up lines along the quays.
    float shine=smoothstep(.9,.999,sunDot)*(.11+.22*chopMark);
    float flash=smoothstep(.992,1.,sunDot)*(.016+.43*streak+.085*step(.81,sparkle));
    vec3 tint=mix(vec3(.83,.934,1.),vec3(1.,.599,.137),glow);
    vec3 specular=mix(vec3(1.,.946,.83),vec3(1.,.699,.30),glow);
    float direct=smoothstep(-1.,6.,sun)*(1.-.98*cloud);
    rgb+=specular*(.25*shine+.83*flash)*direct*(1.-.77*mirror.a);
    rgb+=tint*streak*(.058+.081*day+.29*amber)*(1.-.63*cloud);
    rgb+=amber*chopMark*glint*vec3(.077,.027,.013);
    float whitecap=smoothstep(.42,.94,rough)*glint*smoothstep(.37,.63,drift+.17*waves.w);
    float wash=shore-(1.05+1.28*max(0.,lakeWater.x)+3.65*rough)
                      *(1.+.52*waves.y+.27*waves.z);
    float foam=(1.-smoothstep(.0,1.45,abs(wash)))*(.14+.42*rough+.12*drift+.19*lakeWater.x);
    foam+=.16*(1.-smoothstep(.0,1.7,shore));
    vec3 froth=mix(vec3(.206,.322,.396),vec3(.753,.863,.887),day);
    rgb=mix(rgb,froth,clamp(foam+.69*whitecap,0.,.9));
    rgb+=vec3(.65,.843,1.)*(hits.x+hits.y)*(.33+.67*day);
    return clamp(rgb,0.,1.);
}

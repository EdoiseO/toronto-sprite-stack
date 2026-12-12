#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
uniform sampler2D surface,dome;
uniform int pose;
uniform float depthSlope;
flat in vec2 particle;
in vec4 tint;
in vec2 local;
flat in int form;
out vec4 color;
/*SURFACE_HEIGHT*/
void main(){
    // Test the whole footprint. A distant flake can be partially hidden
    // by a silhouette while a nearby one continues across it.
    ivec2 pos=ivec2(gl_FragCoord.x,float(textureSize(surface,0).y)-gl_FragCoord.y);
    vec3 meta=texelFetch(surface,pos,0).rgb;
    float z=surfaceHeight(meta);
    if(int(round(meta.r*255.))==187){
        ivec2 at=pos-ivec2(24,616)+336*ivec2(pose%12,pose/12);
        z=max(z,texelFetch(dome,at,0).b*255.);
    }
    float gap=particle.y-z+(particle.x-float(pos.y)-.5)*depthSlope;
    float visibility=smoothstep(0.,10.,gap);
    if(form==3)visibility*=1.-smoothstep(0.,28.,z);
    vec2 d=abs(local);
    float a=1.;
    if(form==0)a=(1.-.62*d.x)*(.22+.78*smoothstep(-1.,.7,local.y));
    if(form==1)a=1.-.84*step(.45,min(d.x,d.y));
    if(form==2)a=1.-.83*step(1.,dot(d,d));
    if(form==3)a=1.-step(1.12,d.x+d.y);
    color=vec4(tint.rgb,min(.94,tint.a*visibility)*a);
}

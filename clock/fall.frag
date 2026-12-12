#version 300 es
precision highp float;
in vec4 tint;
in vec2 local;
flat in int form;
out vec4 color;
void main(){
    vec2 d=abs(local);
    float a=1.;
    if(form==0)a=(1.-.62*d.x)*(.22+.78*smoothstep(-1.,.7,local.y));
    if(form==1)a=1.-.84*step(.45,min(d.x,d.y));
    if(form==2)a=1.-.83*step(1.,dot(d,d));
    if(form==3)a=1.-step(1.12,d.x+d.y);
    color=vec4(tint.rgb,tint.a*a);
}

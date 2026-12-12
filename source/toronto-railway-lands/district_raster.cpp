// Small direct-to-scene compositor for the original Night Avenue voxel DDA.
#include "../night-avenue/avenue_raycast.cpp"
#include <vector>

extern "C" void district_floor(uint8_t* canvas, int width, int height,
                                const uint8_t* atlas, const uint8_t* cut, int aw, int ah,
                                double west, double north, double mpp,
                                double offx, double offy, double zoom, double squash, double c, double s) {
    for(int y=0;y<height;++y){
        const double yr=(y+.5-offy)/(zoom*squash);
        double east=c*(.5-offx)/zoom+s*yr, south=-s*(.5-offx)/zoom+c*yr;
        for(int x=0;x<width;++x,east+=c/zoom,south-=s/zoom){
            const int ax=int(std::floor((east-west)/mpp)), ay=int(std::floor((south-north)/mpp));
            if(ax<0||ax>=aw||ay<0||ay>=ah||!cut[ay*aw+ax]) continue;
            std::memcpy(canvas+3*(y*width+x),atlas+3*(ay*aw+ax),3);
        }
    }
}

// Recover the frontmost building identity at the voxel DDA's actual hit.
// Packed source columns hold a parcel, a tower above its podium, and the split elevation.
static void visible_buildings(std::vector<uint32_t>& visible, std::vector<uint32_t>& planes,
        const uint32_t* plan, const std::vector<uint8_t>& rgba, const std::vector<uint8_t>& faces,
        const std::vector<float>& hits, int cols,int rows,
        int w,int d,double ca,double sa,double squash,double scale,double cx,double by) {
    visible.resize(cols*rows);planes.resize(cols*rows);
    for(int y=0;y<rows;y++) {
        const double gy=(y+.5-by)/(scale*squash);
        for(int x=0;x<cols;x++) {
            const int i=y*cols+x;
            if(!rgba[i*4+3]) { visible[i]=0;continue; }
            const double gx=(x+.5-cx)/scale;
            const double z=hits[i]/scale-1e-5;
            const int ix=std::clamp(int(std::floor(ca*gx+sa*(gy+z/squash)+w*.5)),0,w-1);
            const int iy=std::clamp(int(std::floor(-sa*gx+ca*(gy+z/squash)+d*.5)),0,d-1);
            const uint32_t cell=plan[iy*w+ix], parcel=cell>>20;
            const uint32_t tower=z>=(cell&255)?(cell>>8)&4095:parcel;
            visible[i]=(parcel<<12)|tower;
            const auto face=faces[i];
            planes[i]=(uint32_t(face)<<16)|uint32_t(face==0?ix:(face==1?iy:std::max(0,int(std::floor(z)))));
        }
    }
}

static bool building_seam(int i,int j,const uint32_t* ids,const uint32_t* planes,const float* hits,double scale) {
    const uint32_t a=ids[i],b=ids[j];
    if(!a||!b||a==b) return false;
    const float delta=hits[i]-hits[j];
    // A threshold in the middle of a continuous tower wall is not a silhouette.
    if((a>>12)==(b>>12)) return planes[i]!=planes[j] && delta>std::max(1.5,scale*1.1);
    return delta>1e-4 || (std::abs(delta)<=1e-4 && a<b);
}

extern "C" void district_sprite(uint8_t* canvas, uint8_t* glow, float* depth, uint16_t* owners,
        int sw,int sh, const uint8_t* vox,int w,int d,int h,
        double ca,double sa,double squash,double scale,double cx,double by,double baseZ,
        double faceX,double faceY,double brightness,double mist,int outline,int ident,
        const uint8_t* cut,int aw,int ah,double west,double north,double mpp,
        double camc,double cams,double offx,double offy,double zoom,int clip,const uint32_t* regionPlan,int lightPass,uint8_t* surfaces){
    const double dx=.5*scale*(std::abs(ca)*w+std::abs(sa)*d);
    const double dy=.5*scale*squash*(std::abs(sa)*w+std::abs(ca)*d);
    const int x0=std::max(0,int(std::floor(cx-dx))-2);
    const int y0=std::max(0,int(std::floor(by-dy-h*scale))-2);
    const int x1=std::min(sw,int(std::ceil(cx+dx))+2);
    const int y1=std::min(sh,int(std::ceil(by+dy))+2);
    if(x0>=x1||y0>=y1)return;
    const int cols=x1-x0, rows=y1-y0, n=cols*rows;
    static thread_local std::vector<uint8_t> color,faces;
    static thread_local std::vector<float> hits;
    color.resize(n*4); std::fill(color.begin(),color.end(),0);
    faces.resize(n); hits.resize(n);
    avenue_cast(vox,w,d,h,ca,sa,squash,scale,cx-x0,by-y0,cols,rows,
                color.data(),faces.data(),hits.data());
    static thread_local std::vector<uint32_t> buildingIds,hitPlanes;
    if(regionPlan && outline)
        visible_buildings(buildingIds,hitPlanes,regionPlan,color,faces,hits,cols,rows,w,d,ca,sa,squash,scale,cx-x0,by-y0);
    const double lum[3]={faceX,faceY,1.};
    const double fog[3]={61.,77.,93.};
    for(int y=0;y<rows;++y) for(int x=0;x<cols;++x){
        const int i=y*cols+x;
        const auto* src=color.data()+4*i;
        bool edge=!src[3];
        float z=0;
        if(edge){
            if(!outline)continue;
            float nearZ=-2;
            if(x>0 && color[4*(i-1)+3])nearZ=std::max(nearZ,hits[i-1]);
            if(x+1<cols && color[4*(i+1)+3])nearZ=std::max(nearZ,hits[i+1]);
            if(y>0 && color[4*(i-cols)+3])nearZ=std::max(nearZ,hits[i-cols]);
            if(y+1<rows && color[4*(i+cols)+3])nearZ=std::max(nearZ,hits[i+cols]);
            if(nearZ<0)continue;
            z=float(nearZ+baseZ-.12);
        }else z=float(hits[i]+baseZ);
        const int ix=(y0+y)*sw+x+x0;
        if(z<depth[ix])continue;
        if(clip){
            const double xr=(x+x0+.5-offx)/zoom, yr=(y+y0+.5-offy+z)/(squash*zoom);
            const int ax=int(std::floor((camc*xr+cams*yr-west)/mpp));
            const int ay=int(std::floor((-cams*xr+camc*yr-north)/mpp));
            if(ax<0||ax>=aw||ay<0||ay>=ah||!cut[ay*aw+ax])continue;
        }
        auto* dst=canvas+3*ix; auto* lit=glow+3*ix;
        if(edge){
            if(outline==2){ dst[0]=9;dst[1]=14;dst[2]=24; }
            else if(lightPass==1){ dst[0]=29;dst[1]=36;dst[2]=48; }
            else { dst[0]=26;dst[1]=32;dst[2]=45; }
            std::memset(lit,0,3);
        }else{
            const bool lamp=(src[3]==254);
            const double value=lamp?1.:lum[faces[i]]*brightness;
            if(lightPass==1 && !lamp) {
                // Window and masonry albedos share a warm north-west key. Reflected
                // skylight is cooler on the far wall. Haze follows world depth,
                // projecting each hit down to its ground ordinate before mixing.
                const int face=faces[i];
                const double sun=face==2?.86:std::clamp((lum[face]-.765)/.19,0.,1.);
                const double tint[3]={.973+.077*sun,.997+.009*sun,1.068-.124*sun};
                const double groundY=(y+y0+.5+z)/sh;
                const double far=std::clamp((.90-groundY)/.78,0.,1.);
                const double air=.018+.147*far;
                const double haze[3]={141.,157.,174.};
                const bool rim=outline && zoom>1.13 && (
                    (x>0 && !color[4*(i-1)+3]) || (x+1<cols && !color[4*(i+1)+3]) ||
                    (y>0 && !color[4*(i-cols)+3]) || (y+1<rows && !color[4*(i+cols)+3]));
                const double ink[3]={29.,36.,48.};
                for(int j=0;j<3;++j) {
                    const double surface=src[j]*value*tint[j]*(1-air)+haze[j]*air;
                    dst[j]=uint8_t(std::clamp(rim?.63*surface+.37*ink[j]:surface,0.,255.));
                    lit[j]=0;
                }
            } else {
                for(int j=0;j<3;++j){
                    dst[j]=uint8_t(std::clamp((src[j]*value*(lamp?1.:(j==0?.91:(j==1?.97:1.07))))*(1-mist)+fog[j]*mist,0.,255.));
                    lit[j]=lamp?src[j]:0;
                }
            }
            if(regionPlan && outline) {
                const auto* ids=buildingIds.data();
                const auto touches=[&](int j){return building_seam(i,j,ids,hitPlanes.data(),hits.data(),scale);};
                if((x>0 && touches(i-1)) || (x+1<cols && touches(i+1))
                      || (y>0 && touches(i-cols)) || (y+1<rows && touches(i+cols))) {
                    const uint8_t ink[3]={29,36,48};
                    for(int j=0;j<3;j++) {
                        dst[j]=std::min(dst[j],ink[j]);
                        lit[j]=0;
                    }
                }
            }
        }
        depth[ix]=z;
        if(owners)owners[ix]=ident;
        // The clock needs the visible face, never hidden snow or lights.
        if(surfaces)surfaces[ix]=edge?0:(src[3]==254?4:faces[i]+1);
    }
}

// The virtual image lies below the source in an orthographic water mirror.
// Rasterize its broken wavelets in screen space, sampling the surveyed wet
// mask for every pixel. The following voxel pass occludes them behind piers.
extern "C" void harbour_glints(uint8_t* out,int w,int h,const uint8_t* wet,int aw,int ah,
    double west,double north,double step,double c,double s,double offx,double offy,
    double zoom,double squash,const double* lights,int count) {
    for (int i=0;i<count;++i) {
        const double* a=lights+8*i;
        double cx=offx+zoom*(c*a[0]-s*a[1]);
        double cy=offy+zoom*squash*(s*a[0]+c*a[1]);
        const bool tower=a[6]==0;
        const double length=tower?std::min(95.,17.+a[2]*1.32):(a[6]==1?14.:23.);
        const int rows=tower?14:6;
        if(cx < -14 || cx>w+14 || cy>h+12 || cy+zoom*length<0) continue;
        for(int n=0;n<rows;++n) {
            double wave=(n+.55+.2*std::sin(39.*a[7]+n*5.31))/rows;
            double center=cx+zoom*(.45+wave*2.3)*std::sin(a[7]*29+n*2.18);
            double sy=cy+zoom*(.8+wave*length);
            int y=int(std::floor(sy));if(y<0||y>=h)continue;
            double half=zoom*(.64+wave*(tower?3.1:1.65))*(.85+.25*std::sin(24*a[7]+n));
            double energy=(tower?.33:.53)*std::pow(1.-wave,1.18)*(.75+.25*std::sin(n*4.4+a[7]*18));
            for(int x=std::max(0,int(std::floor(center-half)));x<=std::min(w-1,int(std::ceil(center+half)));++x){
                double hx=(x+.5-offx)/zoom,hy=(y+.5-offy)/(zoom*squash);
                int ax=int(std::floor((c*hx+s*hy-west)/step)),ay=int(std::floor((-s*hx+c*hy-north)/step));
                if(ax<0||ay<0||ax>=aw||ay>=ah||wet[ay*aw+ax]!=128)continue;
                double coverage=std::clamp(half+.5-std::abs(x+.5-center),0.,1.);
                for(int j=0;j<3;++j){auto& v=out[3*(y*w+x)+j];v=uint8_t(std::min(255.,v+(255.-v)*coverage*energy*a[3+j]/255.));}
            }
        }
    }
}

// Trace each source towards the viewer until it meets the visible-facing water.
// Drawing compact wave crests there keeps reflected light glued to its emitter
// when the camera turns, including lamps set back from a stone quay.
extern "C" void harbour_ripples(uint8_t* out,int w,int h,const uint8_t* wet,int aw,int ah,
    double west,double north,double step,double c,double s,double offx,double offy,
    double zoom,double squash,const double* lights,int count) {
    auto water=[&](double x,double y){
        double gx=(x-offx)/zoom,gy=(y-offy)/(zoom*squash);
        int ix=int(std::floor((c*gx+s*gy-west)/step)),iy=int(std::floor((-s*gx+c*gy-north)/step));
        return ix>=0 && ix<aw && iy>=0 && iy<ah && wet[iy*aw+ix]==128;
    };
    for(int i=0;i<count;++i){
        const double* a=lights+8*i;
        double cx=offx+zoom*(c*a[0]-s*a[1]), cy=offy+zoom*squash*(s*a[0]+c*a[1]);
        int kind=int(a[6]);
        if(cx<-8 || cx>w+8 || cy>h+6)continue;
        double maxSetback=(kind==0?92.:(kind==1?6.5:17.))*zoom;
        double shore=cy;
        while(shore-cy<=maxSetback && !water(cx,shore))shore+=std::max(.7,zoom*.8);
        if(shore-cy>maxSetback || shore+zoom*18<0)continue;
        double run=(kind==0?12.+a[7]*5.:7.+a[7]*5.)*zoom;
        int lines=(kind==0?5:4)+int(a[7]*2.99);
        for(int k=0;k<lines;++k){
            double t=double(k)/(lines-1);
            if(k && k+1<lines)t+=.035*std::sin(k*4.1+a[7]*33.);
            double middle=cx+zoom*(.28+t*1.5)*std::sin(43.*a[7]+k*2.5);
            double ypos=shore+zoom*.9+run*t;
            double half=zoom*(1.45+1.25*std::sin(a[7]*7.+k*1.7)*std::sin(a[7]*7.+k*1.7))*(1.-.20*t);
            double dy=zoom*(k==0?.96:.70);
            double amount=(.67-.45*t)*(.82+.18*std::cos(a[7]*17.+k*2.));
            for(int y=std::max(0,int(std::floor(ypos-dy)));y<std::min(h,int(std::ceil(ypos+dy)));++y)
            for(int x=std::max(0,int(std::floor(middle-half)));x<std::min(w,int(std::ceil(middle+half)));++x){
                double coverage=std::clamp(half+.5-std::abs(x+.5-middle),0.,1.)*
                    std::clamp(dy+.5-std::abs(y+.5-ypos),0.,1.);
                if(!coverage || !water(x+.5,y+.5))continue;
                auto* dst=out+3*(y*w+x);
                for(int j=0;j<3;++j){
                    double reflected=a[3+j]*amount;
                    dst[j]=uint8_t(dst[j]+std::max(0.,reflected-dst[j])*coverage);
                }
            }
        }
    }
}

// Shared-elevation compositing for the very thin geometry of street lamps.
// All coordinates are world metres. The head and arm follow the same height
// test as a passing car, train, overpass or building at that screen pixel.
extern "C" void street_fixtures(uint8_t* out,uint8_t* glow,float* depth,int w,int h,
        const double* fixtures,int count,double offx,double offy,double zoom,double squash,
        double c,double s,uint16_t* owners) {
    auto atX=[&](double x,double y){return offx+zoom*(c*x-s*y);};
    auto atY=[&](double x,double y,double z){return offy+zoom*(squash*(s*x+c*y)-z);};
    for(int n=0;n<count;++n) {
        const double* q=fixtures+8*n;
        const double z0=q[4], z1=z0+q[5];
        double hx=atX(q[0],q[1]),hy=atY(q[0],q[1],z1);
        if(hx<-8 || hx>w+8 || hy<-22*zoom || hy>h+4)continue;
        double fx=atX(q[2],q[3]),foot=atY(q[2],q[3],z0),shoulder=atY(q[2],q[3],z1-.6);
        const bool neutral=q[6]>0, path=q[7]==1., local=q[7]==2.;
        auto pixel=[&](int x,int y,double z,const double* color,double weight,bool luminous){
            if(x<0 || x>=w || y<0 || y>=h || weight<=0.)return;
            int i=y*w+x;
            if(depth[i]>z*zoom+.12)return;
            auto* dst=out+3*i;auto* light=glow+3*i;
            for(int j=0;j<3;++j){
                dst[j]=uint8_t(std::clamp(dst[j]+(color[j]-dst[j])*weight,0.,255.));
                if(luminous)light[j]=std::max(light[j],uint8_t(color[j]*weight));
                else light[j]=uint8_t(light[j]*(1-weight));
            }
            if(weight>.55){depth[i]=float(z*zoom);if(owners)owners[i]=65000;}
        };
        const double metal[3]={34,33,32};
        int px=int(std::floor(fx));
        for(int y=std::max(0,int(std::floor(shoulder)));y<std::min(h,int(std::ceil(foot)));++y){
            double z=z0+(foot-(y+.5))/zoom;
            pixel(px,y,z,metal,std::min(.85,.38*zoom),false);
        }
        int steps=std::max(1,int(std::ceil(std::hypot(hx-fx,hy-shoulder))));
        for(int k=0;k<steps;++k){
            double t=double(k)/steps;
            pixel(int(std::floor(fx+t*(hx-fx))),int(std::floor(shoulder+t*(hy-shoulder))),z1-.6+t*.6,metal,.56,false);
        }
        // The warm centre is nearly white-hot. The light on the asphalt keeps
        // the stronger sodium colour after the head is resolved to 1–2 pixels.
        // Small fixtures lose prominence in a wide shot. At street scale their
        // resolved centres remain bright enough to read separately from the pool.
        const double proximity=std::clamp((zoom-1.47)/1.1,0.,1.);
        const double wideGain=path?.57:(local?.69:.80);
        const double gain=wideGain+(1.-wideGain)*proximity;
        const double amber[3]={255*gain,224*gain,168*gain},
                     white[3]={238*gain,243*gain,232*gain};
        double radius=std::clamp(zoom*(path?.69:.87),.75,2.8);
        for(int y=int(std::floor(hy-radius));y<=int(std::ceil(hy+radius));++y)
        for(int x=int(std::floor(hx-radius));x<=int(std::ceil(hx+radius));++x){
            double d=std::hypot(x+.5-hx,y+.5-hy);
            double weight=std::clamp(radius+.45-d,0.,1.);
            pixel(x,y,z1,neutral?white:amber,weight,true);
        }
    }
}

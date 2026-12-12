// Orthographic first-hit traversal of a dense z/y/x RGBA voxel array.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

extern "C" void avenue_cast(const uint8_t* volume, int w, int d, int h,
                            double c, double s, double squash,
                            double scale, double centerX, double baseline,
                            int cols, int rows, uint8_t* rgba,
                            uint8_t* faces, float* heights) {
    const double infinity = std::numeric_limits<double>::infinity();
    const double z0 = h + 1.;
    const int dims[3] = {w, d, h};
    double v[3] = {-s/squash, -c/squash, -1.};
    double delta[3];
    int sign[3];
    for (int i=0; i<3; ++i) {
        if (std::abs(v[i]) < 1e-10) v[i] = 0;
        sign[i] = (v[i] > 0) - (v[i] < 0);
        delta[i] = sign[i] ? 1./std::abs(v[i]) : infinity;
    }
    // Restrict the loop to the projection of the enclosing prism; Python
    // has already cleared the wider proof canvas and marked it transparent.
    const double halfX = scale*(std::abs(c)*w + std::abs(s)*d)/2.;
    const double halfY = scale*squash*(std::abs(s)*w + std::abs(c)*d)/2.;
    const int left = std::max(0, int(std::floor(centerX - halfX)) - 1);
    const int right = std::min(cols, int(std::ceil(centerX + halfX)) + 1);
    const int top = std::max(0, int(std::floor(baseline - halfY - h*scale)) - 1);
    const int bottom = std::min(rows, int(std::ceil(baseline + halfY)) + 1);
    for (int py=top; py<bottom; ++py) {
        const double gy = (py+.5-baseline)/(scale*squash);
        for (int px=left; px<right; ++px) {
            const double gx = (px+.5-centerX)/scale;
            const double origin[3] = {c*gx+s*gy+w/2.+s*z0/squash,
                                      -s*gx+c*gy+d/2.+c*z0/squash, z0};
            double enter = -infinity, leave = infinity;
            int face = 0;
            for (int i=0; i<3; ++i) {
                if (!sign[i]) {
                    if (origin[i] < 0 || origin[i] >= dims[i]) leave = -infinity;
                    continue;
                }
                const double near = -origin[i]/v[i], far = (dims[i]-origin[i])/v[i];
                const double low = std::min(near,far);
                if (low > enter) {enter = low; face = i;}
                leave = std::min(leave,std::max(near,far));
            }
            if (leave <= enter+1e-8) continue;
            int pos[3];
            double next[3];
            for (int i=0; i<3; ++i) {
                const int cell = int(std::floor(origin[i]+(enter+1e-7)*v[i]));
                pos[i] = std::clamp(cell,0,dims[i]-1);
                next[i] = sign[i] ? (pos[i]+(sign[i]>0)-origin[i])/v[i] : infinity;
            }
            while (true) {
                const auto* texel = volume+4*((pos[2]*d+pos[1])*w+pos[0]);
                if (texel[3]) {
                    const int ix = py*cols+px;
                    std::memcpy(rgba+4*ix,texel,4);
                    faces[ix] = uint8_t(face);
                    heights[ix] = float(scale*std::clamp(z0-enter,0.,double(h)));
                    break;
                }
                // Move through all simultaneous crossings and give z, then y,
                // precedence at edges, matching studio.cast_volume shading.
                enter = std::min(next[0],std::min(next[1],next[2]));
                for (int i=0; i<3; ++i) {
                    if (std::abs(next[i]-enter) < 1e-8) {
                        face = i;
                        pos[i] += sign[i];
                        next[i] += delta[i];
                    }
                }
                if (pos[0]<0 || pos[0]>=w || pos[1]<0 || pos[1]>=d || pos[2]<0 || pos[2]>=h) break;
            }
        }
    }
}

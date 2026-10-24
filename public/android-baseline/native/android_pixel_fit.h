#pragma once
#include <cstdint>
// Host presentation only: uniform native-texel scaling, never crop the image.
struct SrwAndroidPixelRect { int x,y,w,h; };
inline SrwAndroidPixelRect srw_android_pixel_fit(int sw,int sh,int ow,int oh) {
    if(sw<=0||sh<=0||ow<=0||oh<=0)return {0,0,0,0};
    int k=ow/sw<oh/sh?ow/sw:oh/sh;
    int w,h;
    if(k>=1){w=sw*k;h=sh*k;}
    else if(std::int64_t(ow)*sh<=std::int64_t(oh)*sw){w=ow;h=int(std::int64_t(sh)*ow/sw);if(h<1)h=1;}
    else {h=oh;w=int(std::int64_t(sw)*oh/sh);if(w<1)w=1;}
    return {(ow-w)/2,(oh-h)/2,w,h};
}

"""Apply Android-only nearest/integer presentation to an isolated host main copy."""
from pathlib import Path
import argparse,shutil
ap=argparse.ArgumentParser();ap.add_argument('--main',required=True,type=Path);a=ap.parse_args()
p=a.main;t=p.read_text();original=t
anchor='#include <vector>\n'
assert t.count(anchor)==1
t=t.replace(anchor,anchor+'#if defined(__ANDROID__)\n#include "android_pixel_fit.h"\n#endif\n')
anchor='    /* Match GL depth24 nearest present — linear AA fringes short FMV bands\n'
assert t.count(anchor)==1
t=t.replace(anchor,'''#if defined(__ANDROID__)
    // Use actual drawable pixels, not SDL's fractional 640x480 logical upscale.
    // Each source texel becomes an equal integer block when it fits the output.
    // Undersized output uses nearest fit instead of cropping.
    SDL_RenderSetLogicalSize(sdl_renderer, 0, 0);
    SDL_RenderSetScale(sdl_renderer, 1.0f, 1.0f);
    SDL_RenderSetViewport(sdl_renderer, nullptr);
    int android_ow=0, android_oh=0;
    if(SDL_GetRendererOutputSize(sdl_renderer,&android_ow,&android_oh)==0) {
        const auto fit=srw_android_pixel_fit(src_w,src_h,android_ow,android_oh);
        if(fit.w>0 && fit.h>0)dst={fit.x,fit.y,fit.w,fit.h};
    }
    SDL_SetTextureScaleMode(sdl_texture, SDL_ScaleModeNearest);
#else
'''+anchor)
anchor='    /* Always clear black: hot-path RenderClear used to inherit the backend\n'
assert t.count(anchor)==1;t=t.replace(anchor,'#endif\n'+anchor)
anchor='    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, g_video_aa ? "1" : "0");'
assert t.count(anchor)==1;t=t.replace(anchor,'#if defined(__ANDROID__)\n    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, "0");\n#else\n'+anchor+'\n#endif')
anchor='                host_osd_set_status(osd);'
assert t.count(anchor)==1;t=t.replace(anchor,'#if !defined(__ANDROID__)\n'+anchor+'\n#endif')
p.write_text(t);shutil.copyfile(Path(__file__).with_name('android_pixel_fit.h'),p.with_name('android_pixel_fit.h'))
print('Android nearest/integer presentation applied; other platforms retain old code')

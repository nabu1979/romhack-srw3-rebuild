"""Apply diagnostic-only Android callback/present counters to the reviewed host main."""
from pathlib import Path
import argparse,hashlib,shutil
ap=argparse.ArgumentParser();ap.add_argument('--main',required=True,type=Path);a=ap.parse_args();p=a.main;t=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='1a2fe12115613c8b09e33caa9fb5f04d42c304a8f9e19f1df0325791f3e15006','Unexpected pre-telemetry host source'
needle='#include "android_pixel_fit.h"';assert t.count(needle)==1
t=t.replace(needle,needle+'\n#include "android_frame_telemetry.h"\nstatic SrwAndroidFrameTelemetry s_android_frame_telemetry;')
needle='static NetplayVblankEpilogue sdl_vblank_present_body(void) {\n';assert t.count(needle)==1
t=t.replace(needle,needle+'#if defined(__ANDROID__)\n    s_android_frame_telemetry.vblank();\n#endif\n')
needle='    if (fps_telemetry_enabled() && !psx_netplay_in_load_barrier()) {';assert t.count(needle)==1
t=t.replace(needle,r'''#if defined(__ANDROID__)
    if (fps_telemetry_enabled()) {
        const auto sample=s_android_frame_telemetry.sample(SDL_GetPerformanceCounter(),SDL_GetPerformanceFrequency());
        if(sample.ready) {
            std::fprintf(stderr,"[ANDROID-PERF] monotonic_seconds=%.6f window_seconds=%.6f vblank_callbacks_per_second=%.3f software_present_completed_per_second=%.3f vblank_callbacks_total=%llu software_present_completed_total=%llu wall_window_includes_pauses=1\n",
                sample.monotonic_seconds,sample.window_seconds,sample.vblank_per_second,sample.present_per_second,
                static_cast<unsigned long long>(sample.vblank_total),static_cast<unsigned long long>(sample.present_total));
            std::fflush(stderr);
        }
    }
#else
'''+needle)
needle='    /* Host-stack-usage profile sample — frame counter is now current, and we are';assert t.count(needle)==1
t=t.replace(needle,'#endif\n\n'+needle)
needle='        SDL_RenderPresent(sdl_renderer);\n        const Uint64 t1 = SDL_GetPerformanceCounter();';assert t.count(needle)==1
t=t.replace(needle,'        SDL_RenderPresent(sdl_renderer);\n#if defined(__ANDROID__)\n        s_android_frame_telemetry.presented();\n#endif\n        const Uint64 t1 = SDL_GetPerformanceCounter();')
p.write_text(t);shutil.copyfile(Path(__file__).with_name('android_frame_telemetry.h'),p.with_name('android_frame_telemetry.h'))
print('Independent Android diagnostic counters applied; debug/guest frame state untouched')

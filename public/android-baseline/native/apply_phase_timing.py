"""Diagnostic wall-time buckets only; apply to isolated main before reviewed integration."""
from pathlib import Path
import argparse,hashlib,shutil
a=argparse.ArgumentParser();a.add_argument('--main',type=Path,required=True);p=a.parse_args().main
t=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='5c06106081b40d65d3496037a45ea204beb8ede6118364a25a412d5ee7be3da0'
old='#include "android_frame_telemetry.h"'
new='#include "android_frame_telemetry.h"\n#include "android_phase_timing.h"\nstatic SrwAndroidPhaseTiming s_android_phase_timing;'
assert t.count(old)==1
t=t.replace(old,new)
old='    s_android_frame_telemetry.vblank();'
new='    s_android_frame_telemetry.vblank();\n    s_android_phase_timing.enter(SDL_GetPerformanceCounter());\n    struct AndroidTimingExit { ~AndroidTimingExit(){s_android_phase_timing.leave(SDL_GetPerformanceCounter());} } android_timing_exit;'
assert t.count(old)==1
t=t.replace(old,new)
old='        if(sample.ready) {'
new='        const auto phase_sample=s_android_phase_timing.sample(sample.ready,SDL_GetPerformanceFrequency());\n        if(sample.ready) {'
assert t.count(old)==1
t=t.replace(old,new)
old='audio_ratio_correction=%.6f\\n",'
new='audio_ratio_correction=%.6f guest_between_vblank_ms=%.3f sw_prepare_upload_ms=%.3f present_wait_ms=%.3f pacer_wait_ms=%.3f timing_partial_wall_intervals=1\\n",'
assert t.count(old)==1
t=t.replace(old,new)
old='audio_available,audio_legacy,audio_rate,audio_fill,audio_target,\n                static_cast<unsigned long long>(audio_underruns),static_cast<unsigned long long>(audio_drops),audio_correction);'
new='audio_available,audio_legacy,audio_rate,audio_fill,audio_target,\n                static_cast<unsigned long long>(audio_underruns),static_cast<unsigned long long>(audio_drops),audio_correction,\n                phase_sample.ms[0],phase_sample.ms[1],phase_sample.ms[2],phase_sample.ms[3]);'
assert t.count(old)==1
t=t.replace(old,new)
old='            g_frame_report_wait_ticks += waited;'
new='            g_frame_report_wait_ticks += waited;\n#if defined(__ANDROID__)\n            s_android_phase_timing.add(SrwAndroidPhaseTiming::pacer_wait,0,waited);\n#endif'
assert t.count(old)==1
t=t.replace(old,new)
old='        w = di.width; h = di.height;'
new='        w = di.width; h = di.height;\n#if defined(__ANDROID__)\n        android_sw_prepare_begin = SDL_GetPerformanceCounter();\n#endif'
assert t.count(old)==1
t=t.replace(old,new)
old='    NetplayVblankEpilogue ep{};'
new='    NetplayVblankEpilogue ep{};\n#if defined(__ANDROID__)\n    Uint64 android_sw_prepare_begin=0;\n#endif'
assert t.count(old)==1
t=t.replace(old,new)
old='        const Uint64 t0 = SDL_GetPerformanceCounter();\n        SDL_RenderPresent(sdl_renderer);'
new='        const Uint64 t0 = SDL_GetPerformanceCounter();\n#if defined(__ANDROID__)\n        if(android_sw_prepare_begin) s_android_phase_timing.add(SrwAndroidPhaseTiming::sw_prepare_upload,android_sw_prepare_begin,t0);\n#endif\n        SDL_RenderPresent(sdl_renderer);'
assert t.count(old)==1
t=t.replace(old,new)
old='        const Uint64 t1 = SDL_GetPerformanceCounter();\n        latency_ring_mark(LAT_SWAP_END);'
new='        const Uint64 t1 = SDL_GetPerformanceCounter();\n#if defined(__ANDROID__)\n        s_android_phase_timing.add(SrwAndroidPhaseTiming::present_wait,t0,t1);\n#endif\n        latency_ring_mark(LAT_SWAP_END);'
assert t.count(old)==1
t=t.replace(old,new)
p.write_text(t)
shutil.copyfile(Path(__file__).with_name('android_phase_timing.h'),p.with_name('android_phase_timing.h'))

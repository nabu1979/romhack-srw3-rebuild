"""Add Android audio-health observation only; no audio/guest pacing adjustment."""
from pathlib import Path
import argparse,hashlib
a=argparse.ArgumentParser();a.add_argument('--main',type=Path,required=True);p=a.parse_args().main
t=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='b3a4a229ac2bcf0db18e3d80a6f7b3c8c82ec47a485659283c902992a4957af7'
old='    rab_stats st;\n    rab_get_stats(&s_drc, &st);\n    *fill_ms = st.last_fill_ms;\n    *target_ms = s_drc.cfg.target_ms;'
new='    rab_stats st;\n#if defined(__ANDROID__)\n    /* Callback mutates plain stats; copy under its existing device lock only. */\n    psx_sdl_audio_lock(sdl_audio_device);\n#endif\n    rab_get_stats(&s_drc, &st);\n    const double sampled_target_ms = s_drc.cfg.target_ms;\n#if defined(__ANDROID__)\n    psx_sdl_audio_unlock(sdl_audio_device);\n#endif\n    *fill_ms = st.last_fill_ms;\n    *target_ms = sampled_target_ms;'
assert t.count(old)==1
t=t.replace(old,new)
old='        if(sample.ready) {\n            std::fprintf(stderr,"[ANDROID-PERF]'
new='        if(sample.ready) {\n            double audio_fill=0.0,audio_target=0.0,audio_correction=0.0;\n            uint64_t audio_underruns=0,audio_drops=0;\n            int audio_legacy=0,audio_rate=0;\n            const int audio_available=psx_audio_out_stats(&audio_fill,&audio_target,\n                &audio_underruns,&audio_drops,&audio_correction,&audio_legacy,&audio_rate);\n            std::fprintf(stderr,"[ANDROID-PERF]'
assert t.count(old)==1
t=t.replace(old,new)
old='wall_window_includes_pauses=1\\n",'
new='wall_window_includes_pauses=1 audio_available=%d audio_legacy=%d audio_host_rate_hz=%d audio_last_fill_ms=%.3f audio_target_ms=%.3f audio_underrun_events_total=%llu audio_overflow_source_frames_total=%llu audio_ratio_correction=%.6f\\n",'
assert t.count(old)==1
t=t.replace(old,new)
old='static_cast<unsigned long long>(sample.present_total));'
new='static_cast<unsigned long long>(sample.present_total),\n                audio_available,audio_legacy,audio_rate,audio_fill,audio_target,\n                static_cast<unsigned long long>(audio_underruns),static_cast<unsigned long long>(audio_drops),audio_correction);'
assert t.count(old)==1
t=t.replace(old,new)
p.write_text(t)
print("Android audio snapshot: locked copy, unlocked log; processing unchanged")

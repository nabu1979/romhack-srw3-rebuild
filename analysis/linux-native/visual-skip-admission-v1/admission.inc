/* Optional host-only admission classification. No guest-derived fields. */
enum class SrwVisualAdmission {
    ready, accepted, reentrant, renderer, aspect, surface, resume_present,
    render_pass, menu, rewind, pause, ui_capture, restore_guard, dynres, smooth,
    interpolation, audio_device, audio_bridge, render_thread, present_thread,
    frame_generation, xr, netplay, replay, headless, other_fast_forward,
    hard_mute, debug_override, lease, title_health, begin_transition,
    unsupported_build
};
static const char* srw_visual_admission_label(SrwVisualAdmission value) {
    switch (value) {
#define SRW_ADMISSION_LABEL(x) case SrwVisualAdmission::x: return #x;
        SRW_ADMISSION_LABEL(ready) SRW_ADMISSION_LABEL(accepted)
        SRW_ADMISSION_LABEL(reentrant) SRW_ADMISSION_LABEL(renderer)
        SRW_ADMISSION_LABEL(aspect) SRW_ADMISSION_LABEL(surface)
        SRW_ADMISSION_LABEL(resume_present) SRW_ADMISSION_LABEL(render_pass)
        SRW_ADMISSION_LABEL(menu) SRW_ADMISSION_LABEL(rewind)
        SRW_ADMISSION_LABEL(pause) SRW_ADMISSION_LABEL(ui_capture)
        SRW_ADMISSION_LABEL(restore_guard) SRW_ADMISSION_LABEL(dynres)
        SRW_ADMISSION_LABEL(smooth) SRW_ADMISSION_LABEL(interpolation)
        SRW_ADMISSION_LABEL(audio_device) SRW_ADMISSION_LABEL(audio_bridge)
        SRW_ADMISSION_LABEL(render_thread) SRW_ADMISSION_LABEL(present_thread)
        SRW_ADMISSION_LABEL(frame_generation) SRW_ADMISSION_LABEL(xr)
        SRW_ADMISSION_LABEL(netplay) SRW_ADMISSION_LABEL(replay)
        SRW_ADMISSION_LABEL(headless) SRW_ADMISSION_LABEL(other_fast_forward)
        SRW_ADMISSION_LABEL(hard_mute) SRW_ADMISSION_LABEL(debug_override)
        SRW_ADMISSION_LABEL(lease) SRW_ADMISSION_LABEL(title_health)
        SRW_ADMISSION_LABEL(begin_transition) SRW_ADMISSION_LABEL(unsupported_build)
#undef SRW_ADMISSION_LABEL
    }
    return "unsupported_build";
}
struct SrwVisualAdmissionCounters { uint64_t attempts{}, accepted{}, refused{}; };
static SrwVisualAdmissionCounters s_srw_visual_admission_counters;
static SrwVisualAdmission s_srw_visual_last_admission = SrwVisualAdmission::ready;
static void srw_visual_admission_record(SrwVisualAdmission result) {
    s_srw_visual_last_admission = result;
    if (result != SrwVisualAdmission::ready) {
        srw_visual_skip_counter_inc(s_srw_visual_admission_counters.attempts);
        srw_visual_skip_counter_inc(result == SrwVisualAdmission::accepted
            ? s_srw_visual_admission_counters.accepted : s_srw_visual_admission_counters.refused);
    }
    static const bool audit = []() {
        const char* value = std::getenv("PSX_SRW_VISUAL_SCOPE_AUDIT");
        return value && std::strcmp(value, "1") == 0;
    }();
    if (audit) {
        std::fprintf(stderr, "[srw-visual-admission] result=%s attempts=%llu accepted=%llu refused=%llu\n",
            srw_visual_admission_label(result),
            (unsigned long long)s_srw_visual_admission_counters.attempts,
            (unsigned long long)s_srw_visual_admission_counters.accepted,
            (unsigned long long)s_srw_visual_admission_counters.refused);
        std::fflush(stderr);
    }
}
static SrwVisualAdmission srw_visual_admission_capability(
    const srw3::visual_skip::Capability& c, SrwVisualAdmission input) {
    using srw3::visual_skip::Renderer;
    if (c.renderer != Renderer::software_sdl2) return SrwVisualAdmission::renderer;
    if (!c.aspect_4_3) return SrwVisualAdmission::aspect;
    if (!c.input_supported) return input;
#define SRW_ADMISSION_CAP(field, label) if (c.field) return SrwVisualAdmission::label;
    SRW_ADMISSION_CAP(render_thread, render_thread)
    SRW_ADMISSION_CAP(present_thread, present_thread)
    SRW_ADMISSION_CAP(frame_generation, frame_generation)
    SRW_ADMISSION_CAP(xr, xr) SRW_ADMISSION_CAP(netplay, netplay)
    SRW_ADMISSION_CAP(replay, replay) SRW_ADMISSION_CAP(headless, headless)
    SRW_ADMISSION_CAP(other_fast_forward, other_fast_forward)
    SRW_ADMISSION_CAP(other_hard_mute, hard_mute)
#undef SRW_ADMISSION_CAP
    return SrwVisualAdmission::lease;
}

/* Private runtime insertion: software SDL2 output scope, no guest hooks. */
static srw3::visual_skip::HostOutputScope s_srw_visual_scope;
static std::atomic<int> s_srw_visual_audio_quiet{0};
static bool s_srw_visual_redraw = false;
struct SrwVisualScopeCounters { uint64_t begin{}, normal_end{}, cancel{}; };
static SrwVisualScopeCounters s_srw_visual_counters;
enum class SrwVisualTransition { begin, normal_end, cancel };
static void srw_visual_skip_counter_inc(uint64_t& value) {
    if (value != UINT64_MAX) ++value;
}
static void srw_visual_skip_record(SrwVisualTransition transition) {
    if (transition == SrwVisualTransition::begin) srw_visual_skip_counter_inc(s_srw_visual_counters.begin);
    else if (transition == SrwVisualTransition::normal_end) srw_visual_skip_counter_inc(s_srw_visual_counters.normal_end);
    else srw_visual_skip_counter_inc(s_srw_visual_counters.cancel);
    // Explicit process-local test opt-in. No guest/token/address/input fields.
    static const bool audit = []() {
        const char* value = std::getenv("PSX_SRW_VISUAL_SCOPE_AUDIT");
        return value && std::strcmp(value, "1") == 0;
    }();
    if (audit) {
        std::fprintf(stderr, "[srw-visual-scope] begin=%llu normal_end=%llu cancel=%llu\n",
            (unsigned long long)s_srw_visual_counters.begin,
            (unsigned long long)s_srw_visual_counters.normal_end,
            (unsigned long long)s_srw_visual_counters.cancel);
        std::fflush(stderr);
    }
}
static srw_visual_title_health_fn s_srw_visual_title_health = nullptr;
static bool s_srw_visual_checking_health = false;
static bool s_srw_visual_health_reentered = false;
extern "C" int srw_visual_skip_host_register_title_health(srw_visual_title_health_fn callback) {
    if (s_srw_visual_checking_health) { s_srw_visual_health_reentered = true; return 0; }
    if (!callback) return 0;
    if (callback == s_srw_visual_title_health) return 1;
    if (s_srw_visual_scope.active() || s_srw_visual_title_health) return 0;
    s_srw_visual_title_health = callback;
    return 1;
}
static bool srw_visual_skip_title_healthy(void) {
    if (s_srw_visual_checking_health) { s_srw_visual_health_reentered = true; return false; }
    if (!s_srw_visual_title_health) return false;
    s_srw_visual_checking_health = true;
    s_srw_visual_health_reentered = false;
    const int healthy = s_srw_visual_title_health();
    s_srw_visual_checking_health = false;
    return healthy == 1 && !s_srw_visual_health_reentered;
}


static bool srw_visual_skip_audio_quiet(void) {
    return s_srw_visual_audio_quiet.load(std::memory_order_acquire) != 0;
}
extern "C" uint64_t srw_visual_skip_host_timeline_serial(void) {
    return s_srw_visual_scope.timeline_serial();
}
extern "C" int srw_visual_skip_host_active(void) {
    return s_srw_visual_scope.active() ? 1 : 0;
}
struct SrwVisualHostOps {
    void catch_up() noexcept { spu_catch_up(); }
    void quiet(bool value) noexcept {
        s_srw_visual_audio_quiet.store(value ? 1 : 0, std::memory_order_release);
    }
    void drop_output() noexcept { spu_output_flush(); }
    void flush_host() noexcept {
        if (sdl_audio_device) {
            if (audio_legacy_mode()) {
                // SDL_ClearQueuedAudio owns its queue lock; do not nest one.
                psx_sdl_audio_clear(sdl_audio_device);
            } else {
                psx_sdl_audio_lock(sdl_audio_device);
                if (s_drc_ready) (void)srw3::visual_skip::reset_drc_output(s_drc);
                psx_sdl_audio_unlock(sdl_audio_device);
            }
        }
        sdl_audio_fadein_left = 0;
        g_audio_unmute_resync = 1;
    }
    void reanchor() noexcept {
        s_frame_pacer = FramePacer{0};
        s_fps_last_time = 0;
        s_fps_last_frame = 0;
        smooth_60_reset();
        s_disabled_frame_presented = false;
        s_force_present_after_load = true;
        s_srw_visual_redraw = false;
        sdl_audio_fadein_left = sdl_audio_fade_samples;
    }
};
static void srw_visual_skip_cancel_host(bool new_timeline) {
    SrwVisualHostOps host;
    const bool was_active = s_srw_visual_scope.active();
    s_srw_visual_scope.cancel(host, new_timeline);
    if (was_active) srw_visual_skip_record(SrwVisualTransition::cancel);
}
static srw3::visual_skip::Capability srw_visual_skip_capability(void) {
    using namespace srw3::visual_skip;
    Capability c;
#if !defined(PSX_SDL3) && !defined(PSX_SDL_NO_RENDER) && !defined(PSX_SDL_NO_AUDIO) && !defined(PSX_WEB)
    c.renderer = !g_gl_active && !g_vk_active && gr_backend() == GR_BACKEND_SOFTWARE
        ? Renderer::software_sdl2 : Renderer::unknown;
    c.aspect_4_3 = g_video_aspect_num > 0 && g_video_aspect_den > 0 &&
        static_cast<int64_t>(g_video_aspect_num) * 3 ==
        static_cast<int64_t>(g_video_aspect_den) * 4;
    c.input_supported = sdl_window && sdl_renderer && sdl_texture && s_sw_hold_valid &&
        !s_force_present_after_load && !g_psx_render_pass_active &&
        !savestate_menu_open && !psx_rewind_is_open() && !psx_host_pause_depth() &&
        !psx_host_ui_capture_active() && g_savestate_input_guard_max_until == 0 &&
        !g_video_dynres && !g_smooth_60fps.load(std::memory_order_acquire) &&
        !g_frame_interpolation && sdl_audio_device &&
        (audio_legacy_mode() || (s_drc_ready && srw3::visual_skip::drc_reset_valid(s_drc)));
    c.render_thread = g_render_thread != 0;
    c.present_thread = g_present_thread != 0;
    c.frame_generation = g_frame_generation != 0;
    c.xr = psx_openxr_session_active() != 0;
    c.netplay = psx_netplay_active() != 0;
    c.replay = psx_netplay_is_resimulating() || psx_selfcheck_resim_active() ||
               psx_selfcheck_input_locked();
    c.headless = g_headless != 0;
    const Uint8* keys = SDL_GetKeyboardState(nullptr);
    uint8_t host_keys[SDL_NUM_SCANCODES];
    psx_keybinds_host_keys(keys, host_keys);
    c.other_fast_forward = g_manual_turbo_latched || g_turbo_loads_enabled || g_auto_skip_fmv ||
        g_mod_native_vblank_rate ||
        (host_hotkey_input_focused() &&
         host_keymap_down(HOST_KEYMAP_TURBO, host_keys, (int)SDL_GetModState())) ||
        hotkey_shortcut_down(PSX_ASSIST_BIND_FAST_FORWARD, g_hotkey_pad_fast_forward);
    c.other_hard_mute = s_audio_gate != AUDIO_GATE_NORMAL || g_turbo_audio_sink_active;
#ifndef PSX_NO_DEBUG_TOOLS
    c.other_fast_forward = c.other_fast_forward || debug_server_turbo_enabled();
    c.input_supported = c.input_supported && !debug_server_input_override_pending();
#endif
#endif
    return c;
}
extern "C" int srw_visual_skip_host_begin(uint64_t epoch, uint64_t battle,
                                           uint64_t prompt, uint64_t serial) {
    SrwVisualHostOps host;
    const srw3::visual_skip::Lease lease{{epoch, battle, prompt}, serial};
    if (s_srw_visual_checking_health) { s_srw_visual_health_reentered = true; return 0; }
    const auto cap = srw_visual_skip_capability();
    if (!s_srw_visual_scope.can_begin(lease, cap) || !srw_visual_skip_title_healthy()) return 0;
    if (!s_srw_visual_scope.begin(lease, cap, host)) return 0;
    srw_visual_skip_record(SrwVisualTransition::begin);
    return 1;
}
extern "C" int srw_visual_skip_host_end(uint64_t epoch, uint64_t battle,
                                         uint64_t prompt, uint64_t serial) {
    if (s_srw_visual_checking_health) { s_srw_visual_health_reentered = true; return 0; }
    SrwVisualHostOps host;
    if (!s_srw_visual_scope.end({{epoch, battle, prompt}, serial}, host)) return 0;
    srw_visual_skip_record(SrwVisualTransition::normal_end);
    return 1;
}
extern "C" int srw_visual_skip_host_cancel(uint64_t epoch, uint64_t battle,
                                            uint64_t prompt, uint64_t serial) {
    if (s_srw_visual_checking_health) { s_srw_visual_health_reentered = true; return 0; }
    SrwVisualHostOps host;
    if (!s_srw_visual_scope.end({{epoch, battle, prompt}, serial}, host)) return 0;
    srw_visual_skip_record(SrwVisualTransition::cancel);
    return 1;
}
static void srw_visual_skip_check_title_health(void) {
    if (s_srw_visual_checking_health) { s_srw_visual_health_reentered = true; return; }
    if (s_srw_visual_scope.active() && !srw_visual_skip_title_healthy())
        srw_visual_skip_cancel_host(false);
}
static void srw_visual_skip_check_capability(void) {
    srw_visual_skip_check_title_health();
    if (s_srw_visual_scope.active() && !srw3::visual_skip::supported(srw_visual_skip_capability()))
        srw_visual_skip_cancel_host(false);
}
static void srw_visual_skip_note_event(const SDL_Event& event) {
    if (!s_srw_visual_scope.active()) return;
#if !defined(PSX_SDL3)
    if (event.type == SDL_WINDOWEVENT &&
        (event.window.event == SDL_WINDOWEVENT_EXPOSED ||
         event.window.event == SDL_WINDOWEVENT_RESIZED ||
         event.window.event == SDL_WINDOWEVENT_SIZE_CHANGED)) s_srw_visual_redraw = true;
#endif
    if (event.type == SDL_CONTROLLERDEVICEREMOVED || event.type == SDL_QUIT)
        srw_visual_skip_cancel_host(false);
}
static void srw_visual_skip_present_held_if_needed(void) {
    if (!s_srw_visual_redraw) return;
    s_srw_visual_redraw = false;
#ifndef PSX_SDL_NO_RENDER
    if (sdl_renderer && sdl_texture && s_sw_hold_valid) {
        SDL_SetRenderDrawColor(sdl_renderer, 0, 0, 0, 255);
        SDL_RenderClear(sdl_renderer);
        SDL_RenderCopy(sdl_renderer, sdl_texture, &s_sw_hold_src, &s_sw_hold_dst);
        host_osd_draw_sdl(sdl_renderer);
        SDL_RenderPresent(sdl_renderer);
    }
#endif
}

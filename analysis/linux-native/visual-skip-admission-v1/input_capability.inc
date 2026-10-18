    // Preserve the original && order and short-circuit behavior exactly.
    c.input_supported = [&]() {
#define SRW_INPUT_REQUIRE(condition, label) if (!(condition)) { if (input_reason) *input_reason = SrwVisualAdmission::label; return false; }
        SRW_INPUT_REQUIRE(sdl_window && sdl_renderer && sdl_texture && s_sw_hold_valid, surface)
        SRW_INPUT_REQUIRE(!s_force_present_after_load, resume_present)
        SRW_INPUT_REQUIRE(!g_psx_render_pass_active, render_pass)
        SRW_INPUT_REQUIRE(!savestate_menu_open, menu)
        SRW_INPUT_REQUIRE(!psx_rewind_is_open(), rewind)
        SRW_INPUT_REQUIRE(!psx_host_pause_depth(), pause)
        SRW_INPUT_REQUIRE(!psx_host_ui_capture_active(), ui_capture)
        SRW_INPUT_REQUIRE(g_savestate_input_guard_max_until == 0, restore_guard)
        SRW_INPUT_REQUIRE(!g_video_dynres, dynres)
        SRW_INPUT_REQUIRE(!g_smooth_60fps.load(std::memory_order_acquire), smooth)
        SRW_INPUT_REQUIRE(!g_frame_interpolation, interpolation)
        SRW_INPUT_REQUIRE(sdl_audio_device, audio_device)
        SRW_INPUT_REQUIRE(audio_legacy_mode() || (s_drc_ready && srw3::visual_skip::drc_reset_valid(s_drc)), audio_bridge)
#undef SRW_INPUT_REQUIRE
        return true;
    }();

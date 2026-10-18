static bool same_cap(const srw3::visual_skip::Capability& a,const srw3::visual_skip::Capability& b) {
    return a.renderer==b.renderer && a.aspect_4_3==b.aspect_4_3 && a.input_supported==b.input_supported &&
        a.render_thread==b.render_thread && a.present_thread==b.present_thread && a.frame_generation==b.frame_generation &&
        a.xr==b.xr && a.netplay==b.netplay && a.replay==b.replay && a.headless==b.headless &&
        a.other_fast_forward==b.other_fast_forward && a.other_hard_mute==b.other_hard_mute;
}
static void admission_test() {
    const auto quiet_events=events.size(); const auto samples=canonical_samples;
    // Compare the actual patched capability against the exact prior source.
    for (unsigned i=0;i<1024;++i) {
        s_force_present_after_load=(i&1)!=0; fake_rewind=(i>>1)&1; fake_pause=(i>>2)&1;
        fake_ui=(i>>3)&1; g_savestate_input_guard_max_until=(i>>4)&1;
        g_smooth_60fps=(i>>5)&1; g_frame_interpolation=(i>>6)&1;
        fake_override=(i&128)?0x7fff:-1; fake_turbo=(i>>8)&1; fake_netplay=(i>>9)&1;
        capability_calls.clear(); const auto a=reference_capability();const auto calls=capability_calls;
        capability_calls.clear();SrwVisualAdmission reason=SrwVisualAdmission::unsupported_build;
        const auto b=srw_visual_skip_capability(&reason);
        check(same_cap(a,b),"capability truth table unchanged");
        check(calls==capability_calls,"capability getter order and count unchanged");
        check(consuming_getter_calls==0,"admission never consumes debug sample or restore guard");
    }
    s_force_present_after_load=false;fake_rewind=fake_pause=fake_ui=0;
    g_savestate_input_guard_max_until=0;g_smooth_60fps=0;g_frame_interpolation=0;
    fake_override=-1;fake_turbo=fake_netplay=0;
    auto category=[](){SrwVisualAdmission reason=SrwVisualAdmission::unsupported_build;
        const auto c=srw_visual_skip_capability(&reason);return srw_visual_admission_capability(c,reason);};
    check(category()==SrwVisualAdmission::lease,"fully supported capability has no guessed input cause");
#define CHECK_REASON(setup, undo, label) do { setup; check(category()==SrwVisualAdmission::label,#label); undo; } while(0)
    CHECK_REASON(fake_backend=1,fake_backend=0,renderer);
    CHECK_REASON(g_video_aspect_num=16,g_video_aspect_num=4,aspect);
    CHECK_REASON(s_sw_hold_valid=0,s_sw_hold_valid=1,surface);
    CHECK_REASON(s_force_present_after_load=true,s_force_present_after_load=false,resume_present);
    CHECK_REASON(g_psx_render_pass_active=1,g_psx_render_pass_active=0,render_pass);
    CHECK_REASON(savestate_menu_open=1,savestate_menu_open=0,menu);
    CHECK_REASON(fake_rewind=1,fake_rewind=0,rewind);
    CHECK_REASON(fake_pause=1,fake_pause=0,pause);
    CHECK_REASON(fake_ui=1,fake_ui=0,ui_capture);
    CHECK_REASON(g_savestate_input_guard_max_until=1,g_savestate_input_guard_max_until=0,restore_guard);
    CHECK_REASON(g_video_dynres=1,g_video_dynres=0,dynres);
    CHECK_REASON(g_smooth_60fps=1,g_smooth_60fps=0,smooth);
    CHECK_REASON(g_frame_interpolation=1,g_frame_interpolation=0,interpolation);
    CHECK_REASON(sdl_audio_device=0,sdl_audio_device=1,audio_device);
    CHECK_REASON(s_drc_ready=false,s_drc_ready=true,audio_bridge);
    CHECK_REASON(g_render_thread=1,g_render_thread=0,render_thread);
    CHECK_REASON(g_present_thread=1,g_present_thread=0,present_thread);
    CHECK_REASON(g_frame_generation=1,g_frame_generation=0,frame_generation);
    CHECK_REASON(fake_xr=1,fake_xr=0,xr);
    CHECK_REASON(fake_netplay=1,fake_netplay=0,netplay);
    CHECK_REASON(fake_resim=1,fake_resim=0,replay);
    CHECK_REASON(g_headless=1,g_headless=0,headless);
    CHECK_REASON(g_turbo_loads_enabled=1,g_turbo_loads_enabled=0,other_fast_forward);
    CHECK_REASON(s_audio_gate=1,s_audio_gate=0,hard_mute);
    CHECK_REASON(fake_override=0x7fff,fake_override=-1,debug_override);
#undef CHECK_REASON
    check(events.size()==quiet_events&&canonical_samples==samples,"classification has no output or guest time effects");
    check(s_srw_visual_admission_counters.attempts==0,"capability polling creates no admission attempts");
    check(std::strcmp(srw_visual_admission_label(static_cast<SrwVisualAdmission>(999)),"unsupported_build")==0,"invalid enum stays bounded");
}
static void admission_final_test() {
    check(s_srw_visual_admission_counters.attempts==s_srw_visual_admission_counters.accepted+s_srw_visual_admission_counters.refused,"every begin attempt has one outcome");
    check(s_srw_visual_admission_counters.accepted==s_srw_visual_counters.begin,"accepted attempts exactly match actual begin");
    const auto before=s_srw_visual_admission_counters;
    ready(); fake_override=0x7fff;
    check(!srw_visual_skip_host_begin(srw_visual_skip_host_timeline_serial(),99,99,99),"debug input admission still refused");
    check(s_srw_visual_last_admission==SrwVisualAdmission::debug_override,"begin reports exact debug category");
    check(fake_override==0x7fff&&consuming_getter_calls==0,"diagnostic refusal leaves frame override unchanged");
    fake_override=-1;g_savestate_input_guard_min_until=90;g_savestate_input_guard_max_until=700;
    check(!srw_visual_skip_host_begin(srw_visual_skip_host_timeline_serial(),99,99,99),"restore guard still refused");
    check(s_srw_visual_last_admission==SrwVisualAdmission::restore_guard,"begin reports restore category");
    check(g_savestate_input_guard_min_until==90&&g_savestate_input_guard_max_until==700,"diagnostic keeps guard deadlines");
    g_savestate_input_guard_min_until=g_savestate_input_guard_max_until=0;
    check(s_srw_visual_admission_counters.refused==before.refused+2&&s_srw_visual_admission_counters.accepted==before.accepted,"refused attempts never counted as scopes");
}

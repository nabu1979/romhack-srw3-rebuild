bool usable(CPUState* cpu,int safe) noexcept {
#define SRW_WAIT_REQUIRE(condition,label) if(!(condition)){record(WaitDecision::label);return false;}
    // Secondary classification of a host-only safety conjunct; no guest read.
    if(!safe&&g_dirty_interp_active)record(WaitDecision::unsafe_dirty_interp);
    SRW_WAIT_REQUIRE(safe, unsafe_boundary)
    SRW_WAIT_REQUIRE(cpu&&g_srw_visual_wait_active&&generation&&srw_visual_skip_host_active(), lease)
    SRW_WAIT_REQUIRE(!g_psx_call_bail, call_bail)
    SRW_WAIT_REQUIRE(!g_psx_precise_slice&&!g_precise_mode, precise)
    SRW_WAIT_REQUIRE(!g_dirty_interp_active, dirty_interp)
    SRW_WAIT_REQUIRE(!g_ls_mode&&!g_ls_replay_active&&!g_ds_recording, replay)
    SRW_WAIT_REQUIRE(!g_psx_guest_time_frozen&&!g_psx_render_pass_active, frozen)
    SRW_WAIT_REQUIRE(!g_event_step_conservative, conservative)
    SRW_WAIT_REQUIRE(g_idle_skip_enabled==0, global_idle)
    SRW_WAIT_REQUIRE(!psx_netplay_active(), netplay)
    SRW_WAIT_REQUIRE(!psx_selfcheck_enabled(), selfcheck)
    SRW_WAIT_REQUIRE(g_psx_gcs_recip_q16==65536u, cycle_scale)
    SRW_WAIT_REQUIRE(!g_psx_cyc_batch&&!g_psx_cyc_local_acc, unpublished)
    SRW_WAIT_REQUIRE(!psx_in_device_service, device_service)
    SRW_WAIT_REQUIRE(!g_overlay_flush_pending_cycles, overlay_callback)
    SRW_WAIT_REQUIRE(g_psx_ram_size==0x200000u&&g_psx_ram_mask==0x1fffffu, ram)
    SRW_WAIT_REQUIRE(!(cpu->cop0[12]&(1u<<16)), isolated_cache)
    SRW_WAIT_REQUIRE(cpu->read_word==psx_read_word&&cpu->write_word==psx_write_word, accessors)
#undef SRW_WAIT_REQUIRE
    return true;
}

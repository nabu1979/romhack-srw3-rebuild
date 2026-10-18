/* Read the already-published mask-blind service deadline. Re-querying device
 * horizons here would execute SPU telemetry/lazy configuration, so do not. */
int srw_cd_wait_clock_snapshot(SrwCdClock *out) {
    SrwCdClock v;
    uint64_t distance, lag, d;
    uint32_t cd_distance;
    if (!out || s_in_device_service || g_psx_cyc_batch || g_psx_cyc_local_acc ||
        g_psx_guest_time_frozen || g_psx_render_pass_active ||
        g_event_step_conservative || s_cycle_replay_active || g_ls_replay_active ||
        g_psx_gcs_recip_q16 != 65536u || g_psx_gcs_frac ||
        psx_cycle_count < s_devices_synced_cycle ||
        psx_next_service_cycle <= psx_cycle_count ||
        s_next_watchdog <= psx_cycle_count || s_next_pc_sample <= psx_cycle_count)
        return 0;
    lag = psx_cycle_count - s_devices_synced_cycle;
    v.timer_tick = srw_cd_wait_timer1_next_tick();
    if (!v.timer_tick || lag >= v.timer_tick || lag > UINT32_MAX) return 0;
    distance = (uint64_t)v.timer_tick - lag;
    /* The ordinary runtime installs its existing cycle sampler by default.
     * Do not invoke, disable or skip it. An initialized future sample is an
     * exclusive bound, including the helper's target+period overflow limit.
     * Due/uninitialized/rewound schedules return to the original service. */
    if (psx_cycle_sample_period && psx_cycle_sample_hook) {
        const uint32_t period = psx_cycle_sample_period;
        if (s_next_cycle_sample <= psx_cycle_count ||
            s_next_cycle_sample - psx_cycle_count > period ||
            UINT64_MAX - psx_cycle_count <= period) return 0;
        d = s_next_cycle_sample - psx_cycle_count;
        if (d < distance) distance = d;
        d = UINT64_MAX - psx_cycle_count - period;
        if (d < distance) distance = d;
    }
    cd_distance = srw_cd_wait_cd_distance(s_devices_synced_cycle);
    if (!cd_distance || !srw_cd_wait_sio_quiet()) return 0;
    if (cd_distance < distance) distance = cd_distance;
    d = psx_next_service_cycle - psx_cycle_count; if (d < distance) distance = d;
    d = s_next_watchdog - psx_cycle_count; if (d < distance) distance = d;
    d = s_next_pc_sample - psx_cycle_count; if (d < distance) distance = d;
    v.cycle = psx_cycle_count; v.synced = s_devices_synced_cycle;
    v.service = psx_next_service_cycle; v.watchdog = s_next_watchdog;
    v.pc_sample = s_next_pc_sample; v.lag = (uint32_t)lag;
    v.distance = distance > UINT32_MAX ? UINT32_MAX : (uint32_t)distance;
    *out = v;
    return 1;
}
int srw_cd_wait_clock_matches(const SrwCdClock *t) {
    SrwCdClock v;
    return t && srw_cd_wait_clock_snapshot(&v) &&
        v.cycle == t->cycle && v.synced == t->synced &&
        v.service == t->service && v.watchdog == t->watchdog &&
        v.pc_sample == t->pc_sample && v.timer_tick == t->timer_tick &&
        v.distance == t->distance && v.lag == t->lag;
}
int srw_cd_wait_clock_apply(const SrwCdClock *t, uint32_t cycles) {
    if (!srw_cd_wait_clock_matches(t) || !cycles || cycles <= t->lag ||
        cycles >= t->distance || UINT64_MAX - t->cycle < cycles) return 0;
    srw_cd_wait_clock_commit_validated(t, cycles);
    return 1;
}
void srw_cd_wait_clock_commit_validated(const SrwCdClock *t, uint32_t cycles) {
    /* Same final MMIO-sync phase as n original complete loops. The original
     * service function retains SIO, CD, DMA, timers, IRQ and SPU order. No
     * event, Timer1 count tick or host maintenance boundary is crossed. */
    psx_advance_cycles(cycles - t->lag);
    psx_devices_mmio_sync();
    if (t->lag) psx_advance_cycles(t->lag);
}


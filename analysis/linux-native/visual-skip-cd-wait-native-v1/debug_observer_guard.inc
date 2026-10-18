/* Source-scoped, read-only guard for explicitly armed debug observers.
 * Insert after debug_server_trace_mmio_read, where all inspected state is in
 * scope. Always-on fingerprints/catch-all rings are intentionally outside the
 * equivalence contract; no histories are synthesized or observer state changed.
 * The coordinator separately rejects an armed parity trace. */
#ifndef PSX_NO_DEBUG_TOOLS
static int srw_cd_wait_debug_overlap4(uint32_t phys, uint32_t lo, uint32_t hi) {
    return lo < hi && (uint64_t)phys < (uint64_t)hi &&
        (uint64_t)lo < (uint64_t)phys + 4u;
}
#endif

int srw_cd_wait_debug_observers_quiet(const uint32_t *stores, uint32_t count) {
    if (!stores || count != 5u) return 0;
#ifdef PSX_NO_DEBUG_TOOLS
    return 1; /* These debug callbacks are compiled out in the release path. */
#else
    static const uint32_t mmio_reads[2] = {0x1f801814u, 0x1f801110u};
    uint32_t j;
    int i;
    if ((s_rec_frame >= 0 && (uint64_t)s_rec_frame == s_frame_count) ||
        g_ram_read_watch_active || s_cyc_watch_armed || s_pc_probe_armed ||
        s_fn_trace_active || s_synth_recurse_armed)
        return 0;
    /* Fail closed on malformed host-side ranges rather than indexing them. */
    if (s_wtrace_range_count < 0 || s_wtrace_range_count > WTRACE_MAX_RANGES ||
        s_wtrace_boot_range_count < 0 ||
        s_wtrace_boot_range_count > WTRACE_BOOT_MAX_RANGES ||
        s_wtrace_trans_range_count < 0 ||
        s_wtrace_trans_range_count > WTRACE_TRANS_MAX_RANGES ||
        s_mmio_rtrace_range_count < 0 ||
        s_mmio_rtrace_range_count > MMIO_RTRACE_MAX_RANGES)
        return 0;
    for (j = 0; j < count; ++j) {
        const uint32_t phys = stores[j] & 0x1fffffffu;
        if (s_wtrace)
            for (i = 0; i < s_wtrace_range_count; ++i)
                if (srw_cd_wait_debug_overlap4(phys, s_wtrace_ranges[i].lo,
                                               s_wtrace_ranges[i].hi)) return 0;
        if (s_wtrace_boot)
            for (i = 0; i < s_wtrace_boot_range_count; ++i)
                if (srw_cd_wait_debug_overlap4(phys, s_wtrace_boot_ranges[i].lo,
                                               s_wtrace_boot_ranges[i].hi)) return 0;
        if (s_wtrace_trans)
            for (i = 0; i < s_wtrace_trans_range_count; ++i)
                if (srw_cd_wait_debug_overlap4(phys, s_wtrace_trans_ranges[i].lo,
                                               s_wtrace_trans_ranges[i].hi)) return 0;
    }
    if (s_mmio_rtrace)
        for (i = 0; i < s_mmio_rtrace_range_count; ++i)
            for (j = 0; j < 2u; ++j)
                if (srw_cd_wait_debug_overlap4(mmio_reads[j],
                        s_mmio_rtrace_ranges[i].lo,
                        s_mmio_rtrace_ranges[i].hi)) return 0;
    return 1;
#endif
}

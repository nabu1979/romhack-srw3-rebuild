/* A complete quiet-prefix guard for the admitted CD mode, not an IRQ-only
 * forecast. Active audio, lid, deferred data and host-accelerated hold modes
 * are deliberately left to the original, uncompressed advance calls. */
uint32_t srw_cd_wait_cd_distance(uint64_t synced) {
    uint64_t distance = UINT32_MAX, d, lag;
    if (synced > psx_cycle_count || cdda_playing || cdda_data_end_pending ||
        xa_data_end_pending || s_lid_irq_pending || s_lid.physical_open ||
        s_lid.close_due || s_lid.shell_open_latched || queued_cmd.pending ||
        pending_dataready || pending_present_due || s_warm_route_active)
        return 0;
    lag = psx_cycle_count - synced;
    if (pending.pending) {
        if (pending.due_cyc <= psx_cycle_count) return 0;
        d = pending.due_cyc - psx_cycle_count;
        if (d < distance) distance = d;
    }
    if (cdrom_irq_mask_matches_reason(irq_enable, irq_flag) &&
        !cdrom_intc_request_latched) {
        if (cdrom_irq_present_due <= psx_cycle_count) return 0;
        d = cdrom_irq_present_due - psx_cycle_count;
        if (d < distance) distance = d;
    }
    if (reading) {
        /* The hold accumulator is call-segmentation-sensitive. Even if it
         * currently exceeded its budget, do not admit this blocked mode. */
        if (accelerated_consumer_blocked() || read_delay <= 0 ||
            lag >= (uint32_t)read_delay) return 0;
        d = (uint32_t)read_delay - lag;
        if (d < distance) distance = d;
    }
    return (uint32_t)distance;
}


/* Exact logical fast-none accounting, never a cached IRQ verdict. A caller
 * must separately prove that its entire interval precedes every device event
 * and has no guest COP0/INTC stores. All skipped dispatcher checks occur at
 * future cycles, beyond the unchanged last-check latch. */
int srw_cd_wait_irq_snapshot(const CPUState *cpu, SrwCdIrq *out) {
    extern int g_ls_suppress_record;
    extern int psx_netplay_active(void);
    SrwCdIrq v;
    if (!cpu || !out || g_psx_guest_time_frozen || g_psx_cyc_batch ||
        g_psx_cyc_local_acc || in_exception || s_defer_switch_pending ||
        g_dirty_safe_resume_pc || g_idle_skip_enabled != 0 ||
        g_ls_suppress_record || psx_netplay_active() ||
        (i_stat & i_mask) || (cpu->cop0[COP0_CAUSE] & cpu->cop0[COP0_SR] & 0x0300u) ||
        s_last_interrupt_check_cycle >= psx_cycle_count)
        return 0;
    v.cycle = psx_cycle_count; v.last_cycle = s_last_interrupt_check_cycle;
    v.last_pc = s_last_interrupt_check_pc; v.entry = s_irq_path_entry;
    v.fast_none = s_irq_path_fast_none; v.maintenance = s_fast_maintenance;
    /* Strictly BEFORE the next periodic poll: that original check must run. */
    v.room = 0x3fffu - (s_fast_maintenance & 0x3fffu);
    *out = v;
    return 1;
}
int srw_cd_wait_irq_matches(const CPUState *cpu, const SrwCdIrq *t) {
    SrwCdIrq v;
    return t && srw_cd_wait_irq_snapshot(cpu, &v) && v.cycle == t->cycle &&
        v.last_cycle == t->last_cycle && v.last_pc == t->last_pc &&
        v.entry == t->entry && v.fast_none == t->fast_none &&
        v.maintenance == t->maintenance && v.room == t->room;
}
int srw_cd_wait_irq_apply(const CPUState *cpu, const SrwCdIrq *t, uint32_t n) {
    if (!n || !srw_cd_wait_irq_matches(cpu, t) || n > t->room ||
        UINT64_MAX - t->entry < n || UINT64_MAX - t->fast_none < n) return 0;
    srw_cd_wait_irq_commit_validated(n);
    /* Do not touch last PC/cycle, total_checks, suppression or polling. */
    return 1;
}

void srw_cd_wait_irq_commit_validated(uint32_t n) {
    s_irq_path_entry += n; s_irq_path_fast_none += n; s_fast_maintenance += n;
}


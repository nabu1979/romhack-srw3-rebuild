    if (g_srw_visual_wait_active) {
        const int safe = !in_exception && !s_defer_switch_pending && !np_active &&
            !g_dirty_interp_active && !g_dirty_safe_resume_pc &&
            !(i_stat & i_mask) &&
            !(cpu->cop0[COP0_CAUSE] & cpu->cop0[COP0_SR] & 0x0300u);
        srw_visual_wait_note(cpu, s_compiled_interrupt_resume_pc, safe);
    }

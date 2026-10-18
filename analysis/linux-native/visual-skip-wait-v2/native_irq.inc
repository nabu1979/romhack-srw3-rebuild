/* Ordinary callers never inherit native wait authority from their caller. */
void psx_check_interrupts(CPUState* cpu) {
    srw_check_interrupts_impl(cpu, 0);
}

/* Only the two pinned native PsyQ edges call this entry. It preserves the
 * original at-wrapper's resume-PC and IRQ body. The permit is a stack argument,
 * never an ambient/global flag, so a nested call or longjmp cannot inherit it.
 * Refuse an unpublished-charge entry before the core's existing flush. */
void srw_visual_wait_check_native(CPUState* cpu, uint32_t resume_pc) {
    const int origin = (resume_pc == 0x800FD010u || resume_pc == 0x800FD058u) &&
        !g_psx_cyc_batch && !g_psx_cyc_local_acc;
    uint32_t prev = s_compiled_interrupt_resume_pc;
    s_compiled_interrupt_resume_pc = resume_pc;
    srw_check_interrupts_impl(cpu, origin);
    s_compiled_interrupt_resume_pc = prev;
}


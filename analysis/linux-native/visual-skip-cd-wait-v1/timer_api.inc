/* Source-scoped CD wait: no counter read side effect and no IRQ-only ceiling. */
uint32_t srw_cd_wait_timer1_next_tick(void) {
#ifndef PSX_ENABLE_BLOCK_CYCLES
    return 0; /* legacy timers_read itself increments its counter */
#else
    const uint32_t divisor = timer_divisor(1);
    if (!divisor || timer_frac[1] >= divisor) return 0;
    return divisor - timer_frac[1];
#endif
}


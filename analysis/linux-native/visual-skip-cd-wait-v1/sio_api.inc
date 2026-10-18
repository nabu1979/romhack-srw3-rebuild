/* Existing deadline queries only publish positive countdowns. An already-due
 * active shifter/ACK must be serviced by the next original sync, not batched. */
int srw_cd_wait_sio_quiet(void) {
    if (sio_irq_pending && sio_irq_countdown <= 0) return 0;
#if SIO_MODEL_CYCLE_PACED
    if (g_sio_timing_active &&
        ((sio_shift_active && sio_shift_remaining <= 0) ||
         (sio_pending_ack && sio_ack_remaining <= 0))) return 0;
#endif
    return 1;
}


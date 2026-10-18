/* Never consume the threshold read here. The original function owns its lazy
 * poll-hack configuration, counter reset, LCF change and IRQ/event-ring work. */
int srw_cd_wait_gpu_snapshot(uint32_t *polls, uint32_t *room) {
    if (!polls || !room || gpustat_poll_count >= GPUSTAT_POLL_VBLANK_THRESHOLD)
        return 0;
    *polls = gpustat_poll_count;
    *room = GPUSTAT_POLL_VBLANK_THRESHOLD - 1u - gpustat_poll_count;
    return 1;
}
int srw_cd_wait_gpu_apply(uint32_t expected, uint32_t reads) {
    uint32_t polls, room;
    if (!reads || !srw_cd_wait_gpu_snapshot(&polls, &room) ||
        polls != expected || reads > room) return 0;
    srw_cd_wait_gpu_commit_validated(reads);
    return 1;
}

void srw_cd_wait_gpu_commit_validated(uint32_t reads) { gpustat_poll_count += reads; }


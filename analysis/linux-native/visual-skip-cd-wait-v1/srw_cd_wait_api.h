#ifndef SRW_CD_WAIT_API_H
#define SRW_CD_WAIT_API_H
#include <stdint.h>
struct CPUState;
#ifdef __cplusplus
extern "C" {
#endif
/* Internal emulation-thread APIs. No logger, query command or stable mod ABI.
 * Consumers must own the current visual lease and authenticate the source loop.
 * All *_snapshot / *_matches functions are nonmutating; a rejected apply has
 * no effect. Accepted applies require all other tickets to have been checked
 * synchronously first, with no callbacks, guest execution or thread switch. */
typedef struct SrwCdClock {
    uint64_t cycle, synced, service, watchdog, pc_sample;
    uint32_t timer_tick, distance, lag;
} SrwCdClock;
typedef struct SrwCdIrq {
    uint64_t cycle, last_cycle, entry, fast_none;
    uint32_t last_pc, maintenance, room;
} SrwCdIrq;
uint32_t srw_cd_wait_timer1_next_tick(void);
uint32_t srw_cd_wait_cd_distance(uint64_t devices_synced_cycle);
int srw_cd_wait_sio_quiet(void);
int srw_cd_wait_gpu_snapshot(uint32_t *polls, uint32_t *room);
int srw_cd_wait_gpu_apply(uint32_t expected_polls, uint32_t additional_reads);
int srw_cd_wait_clock_snapshot(SrwCdClock *out);
int srw_cd_wait_clock_matches(const SrwCdClock *ticket);
int srw_cd_wait_clock_apply(const SrwCdClock *ticket, uint32_t cycles);
int srw_cd_wait_irq_snapshot(const struct CPUState *cpu, SrwCdIrq *out);
int srw_cd_wait_irq_matches(const struct CPUState *cpu, const SrwCdIrq *ticket);
int srw_cd_wait_irq_apply(const struct CPUState *cpu, const SrwCdIrq *ticket,
                          uint32_t additional_fast_checks);
/* Infallible commit half of the internal transaction. These functions are
 * only for the source-authenticated coordinator after synchronous validation
 * of every ticket/count. They perform no admission query or external call
 * except the original bounded clock/device sync. */
void srw_cd_wait_gpu_commit_validated(uint32_t reads);
void srw_cd_wait_irq_commit_validated(uint32_t checks);
void srw_cd_wait_clock_commit_validated(const SrwCdClock*,uint32_t cycles);
#ifdef __cplusplus
}
#endif
#endif

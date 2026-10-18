#ifndef SRW_VISUAL_SKIP_HOST_H
#define SRW_VISUAL_SKIP_HOST_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Trusted title, serialized emulation thread only. Nonzero means accepted.
 * begin only follows Coordinator::can_begin and actual 70/05 admission.
 * end only follows the same original 89/05 normal tail; cancel is separate.
 * No function changes guest PC/registers, guest cycles or save/rewind policy. */
int srw_visual_skip_host_begin(uint64_t epoch, uint64_t battle,
                               uint64_t prompt, uint64_t serial);
int srw_visual_skip_host_end(uint64_t epoch, uint64_t battle,
                             uint64_t prompt, uint64_t serial);
/* Exact-token same-timeline cancellation. Used for title invalidation/rollback
 * of the host handshake, never counted as original normal-tail completion. */
int srw_visual_skip_host_cancel(uint64_t epoch, uint64_t battle,
                                uint64_t prompt, uint64_t serial);
int srw_visual_skip_host_active(void);
/* Static title code, process lifetime, emulation-thread only. First nonnull
 * registration is accepted while inactive; same pointer is idempotent.
 * Replacement/unregister is refused. Reset/restore retain the static pointer.
 * Callback returns exactly 1 while required native code is registered/matching.
 * No guest calls/writes/logging, host-scope mutation, throw or re-entry allowed.
 * Required at begin; checked again at active midframe/VBlank host boundaries. */
typedef int (*srw_visual_title_health_fn)(void);
int srw_visual_skip_host_register_title_health(srw_visual_title_health_fn);
/* Read-only, emulation-thread only. Starts nonzero; increments on every
 * reset/restore/session invalidation even while no scope is active. Begin
 * requires epoch == this value. Zero means exhausted, permanently fail-closed. */
uint64_t srw_visual_skip_host_timeline_serial(void);
#ifdef __cplusplus
}
#endif
#endif

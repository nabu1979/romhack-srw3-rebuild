#ifndef SRW_SEMANTIC_RUNTIME_H
#define SRW_SEMANTIC_RUNTIME_H
#include <stdint.h>
struct CPUState;
#ifdef __cplusplus
extern "C" {
#endif
/* Serialized feature integration, not a logger or guest call API.
 * status describes the already-evaluated original visual coordinator. */
void srw_semantic_note(const struct CPUState*, uint32_t event,
                      uint64_t epoch, uint64_t battle,
                      int output_active, int normal_terminal);
int srw_semantic_health(void);
void srw_semantic_reentered(void);
/* Invoked before same-timeline release, after authenticated new-timeline
 * invalidation, and before a valid normal-end release, respectively. */
void srw_semantic_host_cancel(int new_timeline);
void srw_semantic_host_end(void);
#ifdef __cplusplus
}
#endif
#endif

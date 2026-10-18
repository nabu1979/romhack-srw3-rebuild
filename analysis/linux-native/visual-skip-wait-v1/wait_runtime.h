#ifndef SRW_VISUAL_WAIT_RUNTIME_H
#define SRW_VISUAL_WAIT_RUNTIME_H
#include <stdint.h>
struct CPUState;
#ifdef __cplusplus
extern "C" {
#endif
// Emulation-thread only. No audio/present worker accesses these fields.
extern int g_srw_visual_wait_active;
void srw_visual_wait_boundary(int active);
void srw_visual_wait_reset(void);
void srw_visual_wait_note(struct CPUState*, uint32_t resume_pc, int safe_boundary);
uint32_t srw_visual_wait_internal_distance(void);
#ifdef __cplusplus
}
#endif
#endif

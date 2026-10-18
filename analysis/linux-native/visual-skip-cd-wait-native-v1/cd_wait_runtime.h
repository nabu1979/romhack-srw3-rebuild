#ifndef SRW_CD_WAIT_RUNTIME_H
#define SRW_CD_WAIT_RUNTIME_H
#include <stdint.h>
struct CPUState;
#ifdef __cplusplus
extern "C" {
#endif
void srw_cd_wait_boundary(int active);
void srw_cd_wait_reset(void);
void srw_cd_wait_irq_note(struct CPUState*,uint32_t resume_pc,int safe);
void srw_cd_wait_native_backedge(struct CPUState*);
int srw_cd_wait_vsync_hle_configured(void);
#ifdef __cplusplus
}
#endif
#endif

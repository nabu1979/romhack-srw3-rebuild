#ifndef SRW_VISUAL_CPU_PROFILE_H
#define SRW_VISUAL_CPU_PROFILE_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#define SRW_PROFILE_TLS thread_local
#else
#define SRW_PROFILE_TLS _Thread_local
#endif
enum SrwVisualProfileCategory { SRW_PROFILE_GPU, SRW_PROFILE_SPU, SRW_PROFILE_CD, SRW_PROFILE_AUDIO };
enum SrwVisualProfileCounter { SRW_PROFILE_GPUSTAT_READ, SRW_PROFILE_TIMER_READ };
extern SRW_PROFILE_TLS int srw_visual_profile_active;
void srw_visual_profile_boundary(int active);
uint64_t srw_visual_profile_enter(unsigned category);
void srw_visual_profile_leave(uint64_t ticket);
void srw_visual_profile_count(unsigned counter);
#ifdef __cplusplus
}
#endif
#undef SRW_PROFILE_TLS
#endif

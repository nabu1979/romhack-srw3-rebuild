#ifndef SRW_COMPONENT_SAMPLING_H
#define SRW_COMPONENT_SAMPLING_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
extern thread_local int srw_component_sampling_active;
#else
extern _Thread_local int srw_component_sampling_active;
#endif
enum SrwComponentCategory {
    SRW_COMPONENT_SW_DRAW = 0,
    SRW_COMPONENT_FALLBACK_ROUTE = 1,
    SRW_COMPONENT_MMIO_SYNC = 2,
    SRW_COMPONENT_STATIC_VALIDATION = 3
};
/* No guest state, arguments, addresses, PCs or scope lease enter this ABI. */
uint64_t srw_component_sample_enter_active(enum SrwComponentCategory category);
void srw_component_sample_leave(uint64_t ticket);
void srw_component_sample_begin(void);
void srw_component_sample_finish(int normal_end);
static inline uint64_t srw_component_sample_enter(enum SrwComponentCategory category) {
    return srw_component_sampling_active ? srw_component_sample_enter_active(category) : 0;
}
#ifdef __cplusplus
}
#endif
#endif

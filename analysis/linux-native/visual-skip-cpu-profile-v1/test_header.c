#include "visual_cpu_profile.h"
void srw_profile_c_header_test(void) {
    if (srw_visual_profile_active) srw_visual_profile_count(SRW_PROFILE_TIMER_READ);
}

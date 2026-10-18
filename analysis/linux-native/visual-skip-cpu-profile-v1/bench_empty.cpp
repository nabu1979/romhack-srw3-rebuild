#include "visual_cpu_profile.h"
#include <cstdio>
int main(){
    srw_visual_profile_boundary(1);
    for(unsigned i=0;i<200000;i++){
        const auto ticket=srw_visual_profile_enter(SRW_PROFILE_CD);
        srw_visual_profile_leave(ticket);
    }
    srw_visual_profile_boundary(0);
    std::puts("Host-only empty-wrapper calibration: 200000 visits, no guest/runtime execution.");
}

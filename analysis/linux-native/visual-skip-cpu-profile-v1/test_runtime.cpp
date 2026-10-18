#include "visual_cpu_profile.h"
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <thread>
#include <cstring>
#include <csetjmp>
static unsigned checks=0,clock_calls=0;
static bool fail_clock=false;
#define CHECK(x) do { ++checks; if(!(x))std::abort(); } while(0)
extern "C" int __wrap_clock_gettime(clockid_t which, timespec* ts) noexcept {
    CHECK(which==CLOCK_THREAD_CPUTIME_ID);++clock_calls;errno=ERANGE;
    if(fail_clock)return -1;
    ts->tv_sec=clock_calls;ts->tv_nsec=0;return 0;
}
static bool exact(const char* n){const char* v=std::getenv(n);return v&&std::strcmp(v,"1")==0;}
int main(){
    const bool on=exact("PSX_SRW_VISUAL_SCOPE_AUDIT")&&exact("PSX_SRW_VISUAL_CPU_PROFILE");
    CHECK(!srw_visual_profile_active);srw_visual_profile_boundary(0);
    CHECK(srw_visual_profile_enter(SRW_PROFILE_GPU)==0&&clock_calls==0);
    errno=E2BIG;srw_visual_profile_boundary(1);CHECK(errno==E2BIG);
    CHECK(bool(srw_visual_profile_active)==on);
    auto outer=srw_visual_profile_enter(SRW_PROFILE_AUDIO);
    auto inner=srw_visual_profile_enter(SRW_PROFILE_SPU);
    srw_visual_profile_count(SRW_PROFILE_GPUSTAT_READ);srw_visual_profile_count(SRW_PROFILE_TIMER_READ);
    std::thread worker([]{CHECK(!srw_visual_profile_active);CHECK(srw_visual_profile_enter(SRW_PROFILE_CD)==0);});worker.join();
    srw_visual_profile_leave(inner);srw_visual_profile_leave(outer);
    srw_visual_profile_boundary(0);CHECK(!srw_visual_profile_active&&errno==E2BIG);
    const auto calls_before=clock_calls;srw_visual_profile_leave(inner);srw_visual_profile_boundary(0);CHECK(clock_calls==calls_before);
    // Initial clock failure invalidates the whole interval instead of lying.
    fail_clock=true;srw_visual_profile_boundary(1);fail_clock=false;srw_visual_profile_boundary(0);
    // Model a host unwind that abandons the normal leave: closing must invalidate.
    std::jmp_buf escape;
    static uint64_t abandoned=0;
    srw_visual_profile_boundary(1);
    if(setjmp(escape)==0){
        abandoned=srw_visual_profile_enter(SRW_PROFILE_GPU);
        std::longjmp(escape,1);
    }
    srw_visual_profile_boundary(0);CHECK(!srw_visual_profile_active);
    srw_visual_profile_boundary(1);
    const auto fresh=srw_visual_profile_enter(SRW_PROFILE_CD);
    if(on)CHECK(fresh!=abandoned);
    srw_visual_profile_leave(abandoned); // old interval must never close fresh span
    srw_visual_profile_leave(fresh);srw_visual_profile_boundary(0);
    CHECK(!srw_visual_profile_active);
    CHECK(on?clock_calls>0:clock_calls==0);
    std::printf("PASS profile adapter %u checks\n",checks);
}

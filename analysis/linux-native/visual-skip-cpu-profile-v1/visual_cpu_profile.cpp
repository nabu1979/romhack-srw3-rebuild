#include "visual_cpu_profile.h"
#include "profile_core.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <cerrno>
extern "C" { thread_local int srw_visual_profile_active=0; }
namespace {
thread_local srw3::visual_profile::Core profile;
thread_local uint64_t last_clock=0;
thread_local bool last_clock_failed=false;
bool enabled() noexcept {
    const char* audit=std::getenv("PSX_SRW_VISUAL_SCOPE_AUDIT");
    const char* value=std::getenv("PSX_SRW_VISUAL_CPU_PROFILE");
    return audit&&std::strcmp(audit,"1")==0&&value&&std::strcmp(value,"1")==0;
}
uint64_t now() noexcept {
    const int saved_errno=errno;
    last_clock_failed=false;
    timespec ts{};
    const bool ok=clock_gettime(CLOCK_THREAD_CPUTIME_ID,&ts)==0;
    errno=saved_errno;
    profile.clock_call();
    if(!ok||ts.tv_sec<0||ts.tv_nsec<0||ts.tv_nsec>=1000000000L){last_clock_failed=true;profile.clock_error();return last_clock;}
    const uint64_t seconds=static_cast<uint64_t>(ts.tv_sec);
    if(seconds>(UINT64_MAX-static_cast<uint64_t>(ts.tv_nsec))/1000000000ull){last_clock_failed=true;profile.clock_error();return last_clock;}
    last_clock=seconds*1000000000ull+static_cast<uint64_t>(ts.tv_nsec);return last_clock;
}
}
extern "C" void srw_visual_profile_boundary(int active) {
    if(active){
        if(srw_visual_profile_active||!enabled())return;
        const auto start=now();const bool failed=last_clock_failed;
        profile.begin(start);profile.clock_call();if(failed)profile.clock_error();
        srw_visual_profile_active=1;return;
    }
    if(!srw_visual_profile_active)return;
    const auto result=profile.end(now());srw_visual_profile_active=0;
    const int saved_errno=errno;
    std::fprintf(stderr,"[srw-visual-cpu] valid=%u total_ns=%llu unclassified_ns=%llu"
        " gpu_ns=%llu gpu_calls=%llu spu_ns=%llu spu_calls=%llu cd_ns=%llu cd_calls=%llu"
        " audio_ns=%llu audio_calls=%llu gpustat_reads=%llu timer_reads=%llu clocks=%llu incomplete=%llu errors=%llu\n",
        result.valid?1u:0u,(unsigned long long)result.total,(unsigned long long)result.unclassified,
        (unsigned long long)result.ns[0],(unsigned long long)result.calls[0],
        (unsigned long long)result.ns[1],(unsigned long long)result.calls[1],
        (unsigned long long)result.ns[2],(unsigned long long)result.calls[2],
        (unsigned long long)result.ns[3],(unsigned long long)result.calls[3],
        (unsigned long long)result.counts[0],(unsigned long long)result.counts[1],
        (unsigned long long)result.clock_calls,(unsigned long long)result.incomplete,(unsigned long long)result.errors);
    std::fflush(stderr);errno=saved_errno;
}
extern "C" uint64_t srw_visual_profile_enter(unsigned category) {
    if(!srw_visual_profile_active)return 0;
    return profile.enter(category,now());
}
extern "C" void srw_visual_profile_leave(uint64_t ticket) {
    if(srw_visual_profile_active&&ticket)profile.leave(ticket,now());
}
extern "C" void srw_visual_profile_count(unsigned counter) {
    if(srw_visual_profile_active)profile.count(counter);
}

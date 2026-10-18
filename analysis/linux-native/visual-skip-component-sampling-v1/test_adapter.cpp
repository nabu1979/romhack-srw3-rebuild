#include "srw_component_sampling.h"
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <thread>
#include <time.h>
static unsigned clocks;
extern "C" int __wrap_clock_gettime(clockid_t id, timespec* out) {
    if (id != CLOCK_THREAD_CPUTIME_ID) std::abort();
    ++clocks;out->tv_sec=0;out->tv_nsec=clocks*10;
    errno=EOVERFLOW;return 0;
}
static void check(bool ok) { if (!ok) std::abort(); }
int main(int argc,char**argv) {
    check(argc==2);const bool enabled=std::strcmp(argv[1],"on")==0;
    errno=ERANGE;check(srw_component_sample_enter(SRW_COMPONENT_SW_DRAW)==0);
    srw_component_sample_begin();check(errno==ERANGE);check((srw_component_sampling_active!=0)==enabled);
    std::thread other([]{check(!srw_component_sampling_active);check(!srw_component_sample_enter(SRW_COMPONENT_SW_DRAW));});other.join();
    for (int n=0;n<10000;++n) {
        errno=ERANGE;const auto t=srw_component_sample_enter(SRW_COMPONENT_SW_DRAW);
        check(errno==ERANGE);if(t)srw_component_sample_leave(t);check(errno==ERANGE);
    }
    errno=ERANGE;srw_component_sample_finish(1);check(errno==ERANGE);check(!srw_component_sampling_active);
    unsigned ended=clocks;srw_component_sample_finish(1);check(clocks==ended);
    check(enabled?(clocks>2&&clocks<=32770):clocks==0);
    std::printf("adapter %s clocks=%u errno_preserved=1 other_thread_inactive=1\n",argv[1],clocks);
}

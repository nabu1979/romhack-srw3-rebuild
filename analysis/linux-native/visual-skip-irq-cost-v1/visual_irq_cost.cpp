#include "visual_irq_cost.h"
#include "irq_cost_core.h"
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
extern "C" void psx_interrupt_check_path_diag(uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*);
namespace {
thread_local srw3::irq_cost::Core core;
bool enabled() noexcept {
    const char* a=std::getenv("PSX_SRW_VISUAL_SCOPE_AUDIT");
    const char* b=std::getenv("PSX_SRW_VISUAL_IRQ_COST");
    return a&&b&&std::strcmp(a,"1")==0&&std::strcmp(b,"1")==0;
}
srw3::irq_cost::Counters counters() noexcept {
    srw3::irq_cost::Counters c;
    psx_interrupt_check_path_diag(&c.value[0],&c.value[1],&c.value[2],&c.value[3],&c.value[4],&c.value[5]);
    return c;
}
uint64_t now(bool& ok) noexcept {
    timespec ts{};ok=clock_gettime(CLOCK_THREAD_CPUTIME_ID,&ts)==0;
    if(!ok||ts.tv_sec<0||ts.tv_nsec<0||ts.tv_nsec>=1000000000L){ok=false;return 0;}
    const auto s=static_cast<uint64_t>(ts.tv_sec),n=static_cast<uint64_t>(ts.tv_nsec);
    if(s>(UINT64_MAX-n)/1000000000ull){ok=false;return 0;}
    return s*1000000000ull+n;
}
}
extern "C" void srw_visual_irq_cost_boundary(int active) {
    const int saved=errno;
    if(active){
        if(core.active()||core.pending())core.begin(0,false,{});
        else if(enabled()){
            bool ok=false;const auto start=now(ok);const auto c=counters();core.begin(start,ok,c);
        }
    }else if(core.active()){
        const auto c=counters();bool ok=false;const auto end=now(ok);core.close(end,ok,c);
    }
    errno=saved;
}
extern "C" void srw_visual_irq_cost_finish(int normal_end) {
    const int saved=errno;srw3::irq_cost::Result r;
    if(core.finish(normal_end==1,r)){
        std::fprintf(stderr,"[srw-visual-irq-cost] valid=%u normal_end=%u cpu_ns=%llu"
            " entry=%llu fast_sr=%llu fast_none=%llu bookkeeping=%llu eval=%llu delivered=%llu"
            " clocks=%llu errors=%llu\n",r.valid?1u:0u,r.normal?1u:0u,
            (unsigned long long)r.cpu_ns,(unsigned long long)r.delta[0],(unsigned long long)r.delta[1],
            (unsigned long long)r.delta[2],(unsigned long long)r.delta[3],(unsigned long long)r.delta[4],
            (unsigned long long)r.delta[5],(unsigned long long)r.clocks,(unsigned long long)r.errors);
        std::fflush(stderr);
    }
    errno=saved;
}

#include "visual_wait_survey.h"
#include "survey_core.h"
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
namespace {
thread_local srw3::wait_survey::Core<> core;
bool enabled() noexcept {
    const char* a=std::getenv("PSX_SRW_VISUAL_SCOPE_AUDIT");
    const char* b=std::getenv("PSX_SRW_VISUAL_WAIT_SURVEY");
    return a&&b&&std::strcmp(a,"1")==0&&std::strcmp(b,"1")==0;
}
}
extern "C" void srw_visual_wait_survey_count(unsigned category) {
    core.count(category);
}
extern "C" void srw_visual_wait_survey_boundary(int active) {
    const int saved=errno;
    if(active){if(core.busy()||enabled())core.begin();}
    else core.close();
    errno=saved;
}
extern "C" void srw_visual_wait_survey_finish(int normal_end) {
    const int saved=errno;srw3::wait_survey::Result r;
    if(core.finish(normal_end==1,r)){
        std::fprintf(stderr,"[srw-visual-wait-survey2] valid=%u normal_end=%u"
            " cd_retry_a=%llu cd_retry_b=%llu cd_retry_c=%llu dma_retry=%llu gpu_timeout=%llu\n",
            r.valid?1u:0u,r.normal?1u:0u,
            (unsigned long long)r.counts[0],(unsigned long long)r.counts[1],
            (unsigned long long)r.counts[2],(unsigned long long)r.counts[3],
            (unsigned long long)r.counts[4]);
        std::fflush(stderr);
    }
    errno=saved;
}

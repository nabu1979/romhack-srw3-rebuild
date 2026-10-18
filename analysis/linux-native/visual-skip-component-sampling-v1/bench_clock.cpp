#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <time.h>
int main() {
    constexpr unsigned count=4096; uint64_t total=0,hi=0;unsigned failures=0;
    for(unsigned i=0;i<count;++i) {
        timespec a{},b{};const int saved=errno;
        const int x=clock_gettime(CLOCK_THREAD_CPUTIME_ID,&a);
        const int y=clock_gettime(CLOCK_THREAD_CPUTIME_ID,&b);errno=saved;
        if(x||y||b.tv_sec<a.tv_sec||(b.tv_sec==a.tv_sec&&b.tv_nsec<a.tv_nsec)){++failures;continue;}
        uint64_t t=uint64_t(b.tv_sec-a.tv_sec)*1000000000u+b.tv_nsec-a.tv_nsec;
        total+=t;if(t>hi)hi=t;
    }
    std::printf("empty_bracket count=%u sum_ns=%llu max_ns=%llu failures=%u\n",count,(unsigned long long)total,(unsigned long long)hi,failures);
    return failures?1:0;
}

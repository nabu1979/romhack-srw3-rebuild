#include "visual_irq_cost.h"
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <cstdint>
#include <thread>
static unsigned checks,clocks,reads;
static uint64_t values[6]={10,20,30,40,50,60};
static bool clock_fail;
static long seconds=1;
#define CHECK(x) do{++checks;if(!(x))std::abort();}while(0)
extern "C" int __wrap_clock_gettime(clockid_t id,timespec* t) noexcept {
 CHECK(id==CLOCK_THREAD_CPUTIME_ID);++clocks;errno=ERANGE;t->tv_sec=seconds++;t->tv_nsec=0;return clock_fail?-1:0;
}
extern "C" void psx_interrupt_check_path_diag(uint64_t*a,uint64_t*b,uint64_t*c,uint64_t*d,uint64_t*e,uint64_t*f){
 ++reads;uint64_t* p[]={a,b,c,d,e,f};for(unsigned i=0;i<6;++i)*p[i]=values[i];
}
static bool exact(const char*n){auto v=std::getenv(n);return v&&std::strcmp(v,"1")==0;}
static void close(int normal){srw_visual_irq_cost_boundary(0);srw_visual_irq_cost_finish(normal);}
int main(){
 const bool on=exact("PSX_SRW_VISUAL_SCOPE_AUDIT")&&exact("PSX_SRW_VISUAL_IRQ_COST");
 errno=E2BIG;close(1);CHECK(clocks==0&&reads==0&&errno==E2BIG);
 srw_visual_irq_cost_boundary(1);CHECK(clocks==(on?1u:0u)&&reads==(on?1u:0u));
 std::thread t([]{close(1);});t.join();CHECK(clocks==(on?1u:0u));
 for(unsigned i=0;i<6;++i)values[i]+=i+1;
 close(1);CHECK(clocks==(on?2u:0u)&&reads==(on?2u:0u)&&errno==E2BIG);
 close(1);CHECK(clocks==(on?2u:0u));
 srw_visual_irq_cost_boundary(1);close(0); // cancellation invalidates
 srw_visual_irq_cost_boundary(1);--values[3];close(1); // reset/rewind invalidates
 clock_fail=true;srw_visual_irq_cost_boundary(1);clock_fail=false;close(1);
 srw_visual_irq_cost_boundary(1);srw_visual_irq_cost_boundary(1);close(1); // re-entry: no extra clock
 srw_visual_irq_cost_boundary(1);close(1); // recovery is independent
 CHECK(clocks==(on?12u:0u)&&reads==clocks&&errno==E2BIG);
 std::printf("PASS adapter %u checks\n",checks);
}

#include <cerrno>
#include <ctime>
#include <thread>
extern "C" void srw_semantic_note(const CPUState*,uint32_t,uint64_t,uint64_t,int,int){}
extern "C" int srw_semantic_health(void){return 1;}
extern "C" void srw_semantic_reentered(void){}
static unsigned host_clock_calls=0;
static int phase_test_clock(clockid_t id,timespec* t){check(id==CLOCK_THREAD_CPUTIME_ID,"owner-thread CPU clock");t->tv_sec=0;t->tv_nsec=1000*++host_clock_calls;errno=EINTR;return 0;}
#define clock_gettime phase_test_clock
#include "srw_visual_runtime_bridge.cpp"
#undef clock_gettime
static void setup(Fixture& f){f.dispatch(0x80011e62,5,0xfc,0x80069de0,6);f.ret(0xf000);}
static void inner(Fixture& f,unsigned result=0xf000){f.put(0x80150d20,0x80011e64);f.dispatch(0x8001385f,5,0x12,0x80069de0,7);f.ret(result);}
static void layout(Fixture& f){f.put(0x80150d20,0x80011e64);f.dispatch(0x80013878,0x80,1,0x8008550c,8);f.ret(0x6001);}
static void resources(Fixture& f){f.put(0x80150d20,0x80011e64);f.dispatch(0x80013899,0x81,0x0d,0x800a44a4,8);f.ret(0x6003);}
static void finalmap(Fixture& f){f.put(0x80150d20,0x80011e64);f.dispatch(0x800138bd,0x81,0x1d,0x800a44a4,8);f.ret(0xd002);}
static void publish(Fixture& f){f.put(0x80150d20,0x80011e64);f.dispatch(0x80013862,0x80,0x0c,0x8008550c,7);f.ret(0xd002);}
static void close(Fixture& f){f.dispatch(0x801606ad,0x30,0,0x80061234,8);f.commit_enter();errno=EDOM;f.tail();check(errno==EDOM,"report preserves errno");}
int main(){
 RuntimeHost probe;errno=ERANGE;const bool enabled=probe.map_phase_enabled();check(errno==ERANGE,"environment preserves errno");
 if(enabled){std::uint64_t out=99;bool accepted=true;std::thread other([&](){accepted=probe.map_phase_clock(out);});other.join();check(!accepted&&out==99&&!host_clock_calls,"other thread no clock or output mutation");}
 Fixture f;f.request();f.reach_animation();f.ret(0xf000);setup(f);inner(f);layout(f);resources(f);finalmap(f);publish(f);close(f);
 check(host_clock_calls==(enabled?5u:0u),"whole normal diagnostic at most five clocks");
 f.h.restore();f.request();f.reach_animation();f.ret(0xf000);setup(f);errno=ERANGE;f.note(999);check(errno==ERANGE,"cancel report preserves errno");
 check(f.h.ends==1&&f.h.cancels==1,"actual bridge lifecycle preserved");check(host_clock_calls==(enabled?6u:0u),"cancel no finish clock");
 std::printf("PASS %u bridge checks\n",checks);
}

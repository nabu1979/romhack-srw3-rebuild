#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <csetjmp>
#include <sys/wait.h>
#include <unistd.h>
#include "drain_core.hpp"
struct CPUState {std::array<uint32_t,32>gpr{};uint32_t pc{},hi{},lo{};void(*write_half)(unsigned,unsigned short){};};
static unsigned checks=0,cases=0;
#define CHECK(x) do{++checks;if(!(x)){std::fprintf(stderr,"FAIL line %d\n",__LINE__);std::_Exit(99);}}while(false)
namespace {
enum class State {empty,installed,completed};
struct Owner{State current=State::installed;std::uint64_t e=1;State state()const{return current;}std::uint64_t timeline()const{return e;}}owner;
struct Context{unsigned char*ram{};const CPUState*cpu{};}context;
unsigned char ram[0x200000]{},backup[0x200000]{};
CPUState cpu;
bool feature=true,busy=false,host_active=true,healthy=true,plain_ok=true,frame_hooks=false;
unsigned health_calls=0,sync_calls=0;std::uint64_t epoch=1,battle=7;
bool enabled(){return feature;}
void drain_reset()noexcept;
void synchronize(std::uint64_t e){++sync_calls;if(e!=owner.e){owner.e=e;owner.current=State::empty;drain_reset();}}
void event(const char*)noexcept{}
[[noreturn]]void stop()noexcept{std::_Exit(78);}
uint32_t u(uint32_t a,unsigned n=4)noexcept{CHECK(a>=0x80000000u&&a+n<=0x80200000u);uint32_t v=0;for(unsigned i=0;i<n;++i)v|=uint32_t(ram[a-0x80000000u+i])<<(i*8);return v;}
void put(uint32_t a,uint32_t v,unsigned n=4){for(unsigned i=0;i<n;++i)ram[a-0x80000000u+i]=v>>(8*i);}
}
int g_dma_exec_depth,g_psx_render_pass_active,g_ls_mode,g_ls_replay_active,g_ds_recording,g_psx_precise_slice,exception;
void(*g_overlay_flush_pending_cycles)();
extern "C" void psx_write_half(unsigned,unsigned short){std::_Exit(91);}
extern "C" uint64_t srw_visual_skip_host_timeline_serial(){errno=ERANGE;return epoch;}
extern "C" int srw_visual_skip_host_active(){return host_active;}
extern "C" unsigned char*memory_get_ram_ptr(){return ram;}
extern "C" unsigned memory_get_ram_bytes(){return sizeof(ram);}
extern "C" int psx_get_in_exception(){return exception;}
extern "C" int srw_semantic_no_frame_hooks(){return !frame_hooks;}
extern "C" int srw_semantic_health(){++health_calls;errno=EIO;return healthy;}
extern "C" int srw_visual_wait_plain_word(const CPUState*,unsigned){return plain_ok;}
#include "drain_runtime.inc"
static uint32_t seen_target;static bool escape,change_health,slice;
static std::jmp_buf jump;
static unsigned jal_charge,jr_charge,other_charge,flushes,fetches;
static void psx_check_interrupts_at(CPUState*,uint32_t target){seen_target=target;if(change_health)healthy=false;if(escape)std::longjmp(jump,1);}
static void psx_cyc_step(CPUState*,unsigned f){if(f==0x80000000u)++jal_charge;else if(f==0x80000001u)++jr_charge;else ++other_charge;}
static void psx_cyc_bb_defer_flush(){++flushes;}
static void psx_icache_fetch(CPUState*,unsigned){++fetches;}
static int psx_slice_block(CPUState*,unsigned,unsigned,int){return slice;}
#define PSX_NO_DEBUG_TOOLS 1
#define PSX_ENABLE_BLOCK_CYCLES 1
static void original_jal(CPUState*cpu){
#include "caller_under_test.inc"
}
static void selected_return(CPUState*cpu){
#include "return_under_test.inc"
}
static void fixture(unsigned side=0){
 constexpr uint32_t S=0x80156cb8,T=0x80153350,A=0x8018201c;
 put(0x80151450,side?6:4);put(S,0x400);put(S+1904,side?268:244,2);put(S+1906,0,2);put(S+1908,0,2);
 for(unsigned i=0;i<3;++i)put(S+1910+i,255,1);put(S+1913,1,1);put(S+1914,1,1);
 put(0x8013c110,3,2);put(0x8013c112,325,2);put(0x8013c114,0,2);put(0x8013c108,2,2);put(0x8013c10a,357,2);put(0x8013c10c,side?0:357,2);
 put(0x8015a428+14,side?711:800,2);put(0x8015d948+14,side?575:819,2);
 put(0x8015a428+16,800,2);put(0x8015d948+16,900,2);put(0x8015a428+18,91,2);put(0x8015d948+18,80,2);
 put(T+2,64,2);put(T+16,A);for(unsigned i=0;i<32;++i)put(T+520+16*i+1,255,1);
 put(0x8015bd3c,0x8005be78);put(0x8015bd44,0x800cc748);
 cpu.gpr[0]=0;cpu.gpr[16]=0x80150000;cpu.gpr[17]=5;cpu.gpr[28]=0x8013bcf0;cpu.gpr[29]=0x801ff000;cpu.gpr[31]=0x800cc7cc;
 put(cpu.gpr[29]+16,0x8015bd44);put(cpu.gpr[29]+20,0x80068b14);
}
static void init(){context={ram,&cpu};cpu.write_half=psx_write_half;cpu.pc=0x12345678;cpu.hi=1;cpu.lo=2;fixture();errno=EDOM;}
static void consume(){const auto q=u(0x80156cb8+1904,2);CHECK(q);const auto d=q>>2?q>>2:1;put(0x80156cb8+1904,q-d,2);const auto desc=u(0x80151450)&2?0x8015a428u:0x8015d948u;put(desc+14,u(desc+14,2)-d,2);}
static void run_side(){unsigned n=0;for(;;){const auto before=cpu;std::memcpy(backup,ram,sizeof ram);const auto target=srw_semantic_drain_return(&cpu,0x800cc7cc);CHECK(cpu.gpr==before.gpr&&cpu.pc==before.pc&&cpu.hi==before.hi&&cpu.lo==before.lo);CHECK(!std::memcmp(backup,ram,sizeof ram));CHECK(errno==EDOM);if(target==0x800cc7cc)break;CHECK(target==0x800cc7c4&&n<20);++n;consume();}CHECK(n==20&&!drain_core.armed());}
static void one(const char*label,void(*fn)(),int expected=0,const char*setting="fixture-v1"){
 ++cases;auto pid=fork();CHECK(pid>=0);if(!pid){CHECK(setenv("PSX_SRW_SEMANTIC_HP_DRAIN",setting,1)==0);init();fn();std::_Exit(0);}int status;CHECK(waitpid(pid,&status,0)==pid);if(!WIFEXITED(status)||WEXITSTATUS(status)!=expected){std::fprintf(stderr,"FAIL %s %d\n",label,status);std::exit(1);}
}
static uint32_t mutation;
static void mutate(){if(mutation==0x80151450)put(mutation,u(mutation)^8);else if(mutation==0x80156cb8)put(mutation,u(mutation)^0x400);else if(mutation==0x80153559)put(mutation,8,1);else put(mutation,u(mutation,1)^1,1);}
int main(){
 one("full two sides",[](){run_side();fixture(1);run_side();CHECK(drain_core.added()==40&&drain_core.completed_sides()==2);drain_report();CHECK(errno==EDOM);});
 for(auto s:{"","0","1","fixture-v10"})one("disabled unchanged",[](){auto c=cpu;std::memcpy(backup,ram,sizeof ram);CHECK(srw_semantic_drain_return(&cpu,0x800cc7cc)==0x800cc7cc&&!sync_calls&&!health_calls);CHECK(!std::memcmp(backup,ram,sizeof ram)&&cpu.gpr==c.gpr&&errno==EDOM);},0,s);
 one("not installed",[](){owner.current=State::empty;CHECK(srw_semantic_drain_return(&cpu,0x800cc7cc)==0x800cc7cc&&!health_calls);});
 one("wrong caller",[](){cpu.gpr[31]^=4;CHECK(srw_semantic_drain_return(&cpu,0x800cc7cc)==0x800cc7cc&&!health_calls);});
 const uint32_t fields[]={0x80151450,0x80156cb8,0x80157428,0x8015742a,0x8015742c,0x8015742e,0x8015742f,0x80157430,0x80157431,0x80157432,0x8013c110,0x8013c112,0x8013c114,0x8013c108,0x8013c10a,0x8013c10c,0x8015a436,0x8015a438,0x8015a43a,0x8015a440,0x8015a443,0x8015d956,0x8015d958,0x8015d95a,0x8015d960,0x8015d963,0x8018215c,0x8018216c,0x80182170,0x80153559,0x8015bd3c,0x8015bd44,0x801ff010,0x801ff014};
 for(auto a:fields){mutation=a;one("before replay refuses unchanged",[](){mutate();std::memcpy(backup,ram,sizeof ram);CHECK(srw_semantic_drain_return(&cpu,0x800cc7cc)==0x800cc7cc);CHECK(!drain_core.armed()&&!std::memcmp(backup,ram,sizeof ram));});
  one("after replay failstop",[](){CHECK(srw_semantic_drain_return(&cpu,0x800cc7cc)==0x800cc7c4);consume();mutate();(void)srw_semantic_drain_return(&cpu,0x800cc7cc);},78);}
 one("installed health lost before replay",[](){healthy=false;(void)srw_semantic_drain_return(&cpu,0x800cc7cc);},78);
 one("installed inactive before replay",[](){host_active=false;(void)srw_semantic_drain_return(&cpu,0x800cc7cc);},78);
 one("installed health lost after complete",[](){run_side();healthy=false;(void)srw_semantic_drain_return(&cpu,0x800cc7cc);},78);
 one("active host lost",[](){CHECK(srw_semantic_drain_return(&cpu,0x800cc7cc)==0x800cc7c4);host_active=false;(void)srw_semantic_drain_return(&cpu,0x800cc7cc);},78);
 one("restore discards old replay",[](){CHECK(srw_semantic_drain_return(&cpu,0x800cc7cc)==0x800cc7c4);++epoch;CHECK(srw_semantic_drain_return(&cpu,0x800cc7cc)==0x800cc7cc&&!drain_core.armed()&&drain_core.added()==0);});
 one("terminal unfinished fails",[](){CHECK(srw_semantic_drain_return(&cpu,0x800cc7cc)==0x800cc7c4);drain_report();},78);
 one("refill completed side fails",[](){run_side();put(0x80157428,1,2);(void)srw_semantic_drain_return(&cpu,0x800cc7cc);},78);
 one("actual JR + original JAL",[](){auto before=cpu;selected_return(&cpu);CHECK(cpu.pc==0x800cc7c4&&seen_target==cpu.pc&&cpu.gpr==before.gpr&&jr_charge==1);original_jal(&cpu);CHECK(cpu.pc==0x800d0b98&&cpu.gpr[31]==0x800cc7cc&&jal_charge==1&&cpu.gpr[29]==before.gpr[29]&&flushes==2);});
 one("IRQ escape selected target",[](){escape=true;auto before=cpu;if(setjmp(jump)==0){selected_return(&cpu);CHECK(false);}CHECK(seen_target==0x800cc7c4&&cpu.pc==before.pc&&cpu.gpr==before.gpr&&jr_charge==1);});
 one("IRQ changed condition cannot retarget",[](){change_health=true;selected_return(&cpu);CHECK(cpu.pc==0x800cc7c4&&seen_target==cpu.pc&&!healthy&&health_calls==1);});
 one("sliced return does not admit",[](){slice=true;auto before=cpu;selected_return(&cpu);CHECK(cpu.pc==before.pc&&!drain_core.added()&&!health_calls&&!jr_charge);});
 std::printf("PASS %u isolated adapter/core/CPS cases, %u parent checks\n",cases,checks);
}

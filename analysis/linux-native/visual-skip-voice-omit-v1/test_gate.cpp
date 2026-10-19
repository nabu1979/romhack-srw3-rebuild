#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <sys/wait.h>
#include <unistd.h>
#include <csetjmp>
struct CPUState {std::array<uint32_t,32> gpr{};uint32_t pc{},hi{},lo{};};
namespace {
enum class State {empty,installed,completed};
struct Owner {State current=State::empty;State state()const{return current;}}owner;
struct Context {unsigned char* ram{};const CPUState* cpu{};}context;
unsigned char ram[4]{};
bool feature=true,busy=false,host_active=true,healthy=true,ram_present=true;
unsigned ram_bytes=0x200000,health_calls=0,sync_calls=0;
std::uint64_t epoch=1,owner_epoch=1;
bool enabled(){return feature;}
void voice_omit_reset()noexcept;
void synchronize(std::uint64_t e){++sync_calls;if(e!=owner_epoch){owner_epoch=e;owner.current=State::empty;voice_omit_reset();}}
void event(const char*)noexcept{}
[[noreturn]]void stop()noexcept{std::_Exit(78);}
}
extern "C" uint64_t srw_visual_skip_host_timeline_serial(){errno=ERANGE;return epoch;}
extern "C" int srw_visual_skip_host_active(){return host_active;}
extern "C" unsigned char* memory_get_ram_ptr(){return ram_present?ram:nullptr;}
extern "C" unsigned memory_get_ram_bytes(){return ram_bytes;}
extern "C" int srw_semantic_health(){++health_calls;errno=EIO;return healthy;}
#include "voice_omit.inc"
static unsigned checks=0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"FAIL line %d\n",__LINE__);std::_Exit(99);}}while(false)
static CPUState cpu;
static uint32_t seen_target=0;static bool escape=false,change_gate=false;
static std::jmp_buf escape_point;
static void psx_check_interrupts_at(CPUState*,uint32_t target){seen_target=target;if(change_gate)healthy=false;if(escape)std::longjmp(escape_point,1);}
static void seam(CPUState* cpu){
#include "seam_under_test.inc"
}
static void init(){owner.current=State::installed;context={ram,&cpu};cpu={};for(unsigned i=0;i<32;++i)cpu.gpr[i]=0x12340000+i;cpu.gpr[31]=0x800d40a8;cpu.gpr[4]=0x0d000107;cpu.pc=0x12345678;cpu.hi=1;cpu.lo=2;errno=EDOM;}
static void one(const char* name,void(*fn)(),int expected=0,const char* setting="fixture-v1"){
 const auto pid=fork();CHECK(pid>=0);
 if(!pid){CHECK(setenv("PSX_SRW_SEMANTIC_VOICE_OMIT",setting,1)==0);init();fn();std::_Exit(0);}
 int status=0;CHECK(waitpid(pid,&status,0)==pid);if(!WIFEXITED(status)||WEXITSTATUS(status)!=expected){std::fprintf(stderr,"FAIL %s status=%d expected=%d\n",name,status,expected);std::exit(1);}
}
int main(){
 one("accepted",[](){const auto before=cpu;CHECK(srw_semantic_omit_voice_enqueue(&cpu)==1);CHECK(!std::memcmp(&cpu,&before,sizeof cpu));CHECK(errno==EDOM&&voice_omitted_requests==1&&health_calls==1);});
 for(const auto* setting:{"0","1","fixture-v10",""})one("disabled",[](){const auto before=cpu;CHECK(srw_semantic_omit_voice_enqueue(&cpu)==0&&voice_omitted_requests==0&&sync_calls==0&&health_calls==0);CHECK(!std::memcmp(&cpu,&before,sizeof cpu)&&errno==EDOM);},0,setting);
 one("semantic off",[](){feature=false;CHECK(!srw_semantic_omit_voice_enqueue(&cpu)&&!sync_calls);});
 one("uninstalled",[](){owner.current=State::empty;CHECK(!srw_semantic_omit_voice_enqueue(&cpu)&&!health_calls&&!voice_omitted_requests);});
 one("completed",[](){owner.current=State::completed;CHECK(!srw_semantic_omit_voice_enqueue(&cpu)&&!health_calls);});
 one("wrong RA",[](){cpu.gpr[31]^=4;CHECK(!srw_semantic_omit_voice_enqueue(&cpu)&&!sync_calls);});
 one("wrong command",[](){cpu.gpr[4]=0x0a000000;CHECK(!srw_semantic_omit_voice_enqueue(&cpu)&&!sync_calls);});
 one("unknown command bit",[](){cpu.gpr[4]|=0x80;CHECK(!srw_semantic_omit_voice_enqueue(&cpu)&&!sync_calls);});
 one("null CPU",[](){CHECK(!srw_semantic_omit_voice_enqueue(nullptr)&&!sync_calls);});
 one("new timeline",[](){voice_omitted_requests=4;++epoch;CHECK(!srw_semantic_omit_voice_enqueue(&cpu)&&!voice_omitted_requests&&owner.state()==State::empty&&errno==EDOM);});
 one("busy",[](){busy=true;(void)srw_semantic_omit_voice_enqueue(&cpu);},78);
 one("inactive",[](){host_active=false;(void)srw_semantic_omit_voice_enqueue(&cpu);},78);
 one("RAM missing",[](){ram_present=false;(void)srw_semantic_omit_voice_enqueue(&cpu);},78);
 one("RAM size",[](){ram_bytes=1;(void)srw_semantic_omit_voice_enqueue(&cpu);},78);
 one("health fail",[](){healthy=false;(void)srw_semantic_omit_voice_enqueue(&cpu);},78);
 one("cap",[](){for(unsigned i=0;i<60;++i)CHECK(srw_semantic_omit_voice_enqueue(&cpu)==1);CHECK(voice_omitted_requests==60);(void)srw_semantic_omit_voice_enqueue(&cpu);},78);
 one("selected CPS",[](){const auto before=cpu;seam(&cpu);CHECK(cpu.pc==0x800d40a8&&seen_target==cpu.pc&&cpu.gpr==before.gpr&&cpu.hi==before.hi&&cpu.lo==before.lo);});
 one("original CPS",[](){owner.current=State::empty;const auto before=cpu;seam(&cpu);CHECK(cpu.pc==0x80055410&&seen_target==cpu.pc&&cpu.gpr==before.gpr);});
 one("IRQ escape",[](){escape=true;const auto before=cpu;if(setjmp(escape_point)==0){seam(&cpu);CHECK(false);}CHECK(seen_target==0x800d40a8&&cpu.pc==before.pc&&cpu.gpr==before.gpr);});
 one("selected target stable",[](){change_gate=true;seam(&cpu);CHECK(cpu.pc==0x800d40a8&&seen_target==cpu.pc&&!healthy&&health_calls==1);});
 one("reset counter",[](){CHECK(srw_semantic_omit_voice_enqueue(&cpu));voice_omit_reset();CHECK(!voice_omitted_requests);});
 one("terminal fixed report",[](){CHECK(srw_semantic_omit_voice_enqueue(&cpu));errno=EDOM;voice_omit_report();CHECK(errno==EDOM);});
 std::printf("PASS 25 isolated gate/CPS cases, %u parent checks; synthetic host only\n",checks);
}

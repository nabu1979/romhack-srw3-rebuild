#include "native_binding.h"
#include "native_source.h"
#include "native_notifications.h"
#include "cpu_state.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#if defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Native branch binding requires static native without COSIM/PGXP
#endif
extern "C" {
 unsigned char* memory_get_ram_ptr(void);
 unsigned memory_get_ram_bytes(void);
 std::uint64_t srw_visual_skip_host_timeline_serial(void);
}
namespace {
using namespace srw3::native_binding;
Binding binding;Sources sources;
bool busy=false,reentered=false;
constexpr const char* labels[]={"note","packet_valid","packet_invalid","source_reject","sequence_reject",
 "input_accept","confirmed","calculation","branch_accept","commit_complete","completed","cancelled","timeline_change"};
static_assert(sizeof(labels)/sizeof(*labels)==counter_count);
void audit() noexcept {
 static const bool enabled=[](){const auto* p=std::getenv("PSX_SRW_NATIVE_SKIP_AUDIT");return p&&std::strcmp(p,"1")==0;}();
 if(!enabled)return;
 std::fprintf(stderr,"[srw-native-skip]");const auto& c=binding.counters();
 for(unsigned i=0;i<counter_count;++i)std::fprintf(stderr," %s=%llu",labels[i],static_cast<unsigned long long>(c[i]));
 std::fprintf(stderr," token_failure=%s",failure_name(binding.token_failure()));
 std::fputc('\n',stderr);std::fflush(stderr);
}
Frame frame(const CPUState* cpu,std::uint32_t site,bool strong) noexcept {
 Memory m{memory_get_ram_ptr(),memory_get_ram_bytes()};const auto epoch=srw_visual_skip_host_timeline_serial();
 return {cpu?cpu->gpr:nullptr,m,epoch,sources.check(m,epoch,site,strong)};
}
bool square_candidate() noexcept {
 if(!binding.input_status().armed)return false;
 const auto* p=memory_get_ram_ptr();if(!p||memory_get_ram_bytes()!=0x200000u)return false;
 return p[0x1557e4]==0x80&&p[0x1557e5]==0&&p[0x1557f4]==0x80&&p[0x1557f5]==0;
}
bool leave(bool result,const Counters& before) noexcept {
 busy=false;
 if(reentered){reentered=false;sources.invalidate();binding.cancel(Failure::reentrant);result=false;}
 const auto& now=binding.counters();
 static Failure reported_token_failure=Failure::none;
 const bool new_failure=binding.token_failure()!=Failure::none&&binding.token_failure()!=reported_token_failure;
 reported_token_failure=binding.token_failure();
 if(now[input_accept]!=before[input_accept]||now[branch_accept]!=before[branch_accept]||
    now[commit_complete]!=before[commit_complete]||
    new_failure||
    (before[sequence_reject]==0&&now[sequence_reject]!=0))audit();
 return result;
}
std::uint32_t site(std::uint32_t event) noexcept {
 switch(event){
 case SRW_VISUAL_INPUT_BEGIN:return 0x8005499cu;
 case SRW_VISUAL_INPUT_PORT_BEGIN:return 0x800549e0u;
 case SRW_VISUAL_INPUT_HEADER:return 0x800549fcu;
 case SRW_VISUAL_INPUT_VALID_BRANCH:return 0x80054a14u;
 case SRW_VISUAL_INPUT_WORD:return 0x80054a38u;
 case SRW_VISUAL_INPUT_PUBLISH:return 0x80054bb4u;
 case SRW_VISUAL_VM_ROOT_RESET:return 0x80069850u;
 case SRW_VISUAL_VM_DISPATCH:return 0x80069aecu;
 case SRW_VISUAL_VM_RETURN:return 0x80069af4u;
 case SRW_VISUAL_CONFIRM_ENTER:return 0x8006a72cu;
 case SRW_VISUAL_COMMIT_ENTER:return 0x800957a8u;
 case SRW_VISUAL_COMMIT_TAIL:return 0x80095da4u;
 default:return 0;
 }
}
}
extern "C" void srw_native_skip_note(const CPUState* cpu,std::uint32_t event,std::uint32_t a,std::uint32_t b){
 if(busy){reentered=true;return;}busy=true;const auto before=binding.counters();
 binding.note(frame(cpu,site(event),false),event,a,b);(void)leave(false,before);
}
extern "C" int srw_native_skip_confirm(const CPUState* cpu,std::uint32_t synthetic){
 if(busy){reentered=true;return 0;}busy=true;const auto before=binding.counters();
 const auto f=frame(cpu,0x8006a7a8u,square_candidate());
 return leave(binding.confirm(f,synthetic,false),before)?1:0;
}
extern "C" int srw_native_skip_player_confirm(const CPUState* cpu){
 if(busy){reentered=true;return 0;}busy=true;const auto before=binding.counters();
 const auto f=frame(cpu,0x8006b6b4u,square_candidate());
 return leave(binding.confirm(f,0,true),before)?1:0;
}
extern "C" int srw_native_skip_branch(const CPUState* cpu){
 if(busy){reentered=true;return 0;}busy=true;const auto before=binding.counters();
 return leave(binding.branch(frame(cpu,0x800b9efcu,binding.branch_status().phase==srw3::native_no_animation::Phase::testing)),before)?1:0;
}

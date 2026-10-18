#define main pure_bridge_suite_main
#include "test_card_bridge.cpp"
#undef main
#include "card_native_bridge.cpp"
#include <sys/wait.h>
#include <unistd.h>
namespace {
l::Lifetime shared;
Fixture* current=nullptr;
unsigned backend_calls=0,invalidations=0;
bool valid_backend=true,valid_ranges=true;
CPUState cpu{};
void bind(){CHECK(current);std::copy(current->g.begin(),current->g.end(),cpu.gpr);}
void native_step(std::uint32_t script,std::uint32_t result=0x6001){
 current->prepare(script);bind();CHECK(srw_sfc_card_before(&cpu)==0);
 current->model_return(script,result);bind();CHECK(srw_sfc_card_after(&cpu)==0);
}
template<class F>void fatal(F fn){
 const auto child=fork();CHECK(child>=0);if(child==0){fn();::_Exit(99);}int status=0;CHECK(waitpid(child,&status,0)==child);CHECK(WIFEXITED(status)&&WEXITSTATUS(status)==86);
}
}
extern "C" srw3::profile_session::Lifetime* srw_sfc_profile_lifetime(void)noexcept{return shared.started()?&shared:nullptr;}
extern "C" int srw_sfc_profile_validate_backend(CPUState*)noexcept{++backend_calls;return valid_backend?1:0;}
extern "C" int srw_sfc_profile_invalidate_progress(void)noexcept{++invalidations;return shared.phase()==l::Phase::card?1:0;}
extern "C" unsigned char* memory_get_ram_ptr(void){return current?current->ram.data():nullptr;}
extern "C" unsigned memory_get_ram_bytes(void){return current?static_cast<unsigned>(current->ram.size()):0;}
extern "C" int dirty_ram_text_image_registered(void){return 1;}
extern "C" int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned){return valid_ranges?1:0;}
extern "C" void dirty_ram_span_get(unsigned*lo,unsigned*hi){*lo=0;*hi=0;}
int main(int argc,char**argv){try{
 CHECK(argc==2);const auto boot=read(argv[1]);Fixture fixture(boot,2);current=&fixture;
 CHECK(::setenv("SRW_SFC_PROFILE_OUTCOME_AUDIT","1",1)==0);
 CHECK(::setenv("SRW_SFC_CARD_BRIDGE","ordinary_sys_v1",1)==0);CHECK(::setenv("SRW_SFC_OWNED_BOOT",argv[1],1)==0);
 fatal([]{srw_sfc_card_before(&cpu);});initialize(shared,11);battle(shared);const auto ring_before=shared.rng();
 fixture.prepare(0x80010ff1);bind();fatal([]{valid_backend=false;srw_sfc_card_before(&cpu);});fatal([]{valid_ranges=false;srw_sfc_card_before(&cpu);});
 native_step(0x80010ff1);native_step(0x80016ece,0x6006);native_step(0x80016ed5,0x5001);native_step(0x80016edb,0x6003);native_step(0x80016ee0,0x6002);native_step(0x80016eea,0x6006);CHECK(invalidations==1);
 native_step(0x80016ef1);native_step(0x80016ef3);native_step(0x80010ff6);CHECK(save_completions==1&&shared.progress_generation()==1);
 native_step(0x8001100b);native_step(0x8001062c);CHECK(l::same_rng(shared.rng(),ring_before));
 native_step(0x80016db0);native_step(0x80016a0f,0x6006);native_step(0x80016a16,0x6004);CHECK(invalidations==2);
 native_step(0x80016a1b);native_step(0x80016a1d);native_step(0x80016db3,0x5002);native_step(0x80016dbd);native_step(0x80016e09);native_step(0x80016dc2);native_step(0x80016dc5);native_step(0x80016e09);native_step(0x80016dc8);native_step(0x80010b8d);native_step(0x80010bb9,0x5002);native_step(0x80010cf9);native_step(0x80016e09);native_step(0x80010cfc);native_step(0x80010d04,0x5003);
 CHECK(load_completions==1&&load_cancels==0&&shared.progress_generation()==2&&shared.publications()==1&&shared.boot_generation()==1&&l::same_rng(shared.rng(),ring_before));CHECK(shared.phase()==l::Phase::idle&&backend_calls>0);
 fixture.prepare(0x80016ed5);bind();fatal([]{srw_sfc_card_before(&cpu);});
 CHECK(invalidations==2);std::cout<<"PASS "<<checks<<" native-glue stub checks; no guest execution or card I/O\n";return 0;
}catch(const std::exception&e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}

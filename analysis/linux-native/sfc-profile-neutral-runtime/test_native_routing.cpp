// Separate link-stub executable for the actual neutral native wrapper.
// Endpoint semantic bodies are replaced ONLY in this test target. This proves
// dispatch/exclusion/fail-stop plumbing, not source or guest battle eligibility.
#include "runtime_bridge.cpp"
#include <algorithm>
#include <iostream>
#include <sys/wait.h>
#include <unistd.h>
static unsigned char* host_bytes=nullptr;static unsigned host_size=0;
static int mock_loader=0,mock_registered=0,mock_depth=0,mock_capture=0,mock_compiler=0,mock_busy=0;
static unsigned mock_progress=0,mock_lo=0,mock_hi=0,writes=0,range_calls=0;
static int mock_native=1,mock_registered_text=1,mock_exception=0,mock_rewind=0,mock_saves=0,mock_rewinds=0;
extern "C" {
std::uint64_t psx_cycle_count=1;
int g_psx_precise_slice=0,g_ls_mode=0,g_ls_replay_active=0;
volatile int g_ds_recording=0;
int g_dma_exec_depth=0,g_psx_render_pass_active=0;
void (*g_overlay_flush_pending_cycles)(void)=nullptr;
unsigned char* memory_get_ram_ptr(void){return host_bytes;}
unsigned memory_get_ram_bytes(void){return host_size;}
int dirty_ram_text_image_registered(void){return mock_registered_text;}
int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned){++range_calls;return mock_native;}
void dirty_ram_span_get(unsigned* lo,unsigned* hi){*lo=mock_lo;*hi=mock_hi;}
void psx_write_half(unsigned a,unsigned short v){++writes;if(a<0x80000000u||a-0x80000000u+2>host_size)throw std::runtime_error("store bounds");host_bytes[a-0x80000000u]=static_cast<unsigned char>(v);host_bytes[a-0x80000000u+1]=static_cast<unsigned char>(v>>8);}
int psx_get_in_exception(void){return mock_exception;}
void psx_mod_set_savestate_blocked(int x){mock_saves=x;}
void psx_mod_set_rewind_blocked(int x){mock_rewinds=x;}
int savestate_title_blocked(void){return mock_saves;}
int psx_rewind_title_blocked(void){return mock_rewinds;}
int psx_rewind_is_open(void){return mock_rewind;}
void overlay_loader_get_status(int* active,int* registered,int*,char*,int,char*,int,uint32_t*,int,int*,uint32_t*,int*){*active=mock_loader;*registered=mock_registered;}
void overlay_loader_native_nesting(int* depth,uint32_t* progress){*depth=mock_depth;*progress=mock_progress;}
void overlay_autocapture_get_status(int* e,uint32_t*,uint64_t*){*e=mock_capture;}
int autocompile_configured(void){return mock_compiler;}
int autocompile_busy(void){return mock_busy;}
}


namespace {unsigned rifle_calls=0,saber_calls=0;bool reject_endpoint=false;unsigned checks=0;
void verify(bool ok){if(!ok)throw std::runtime_error("native routing check");++checks;}
void routed(bool rifle_mode){if(rifle_mode)++rifle_calls;else ++saber_calls;if(reject_endpoint)throw std::runtime_error("synthetic endpoint guard");}
template<class F>void fatal(F fn){auto p=fork();verify(p>=0);if(!p){fn();::_Exit(99);}int s=0;verify(waitpid(p,&s,0)==p);verify(WIFEXITED(s)&&WEXITSTATUS(s)==86);}
}
namespace srw3::profile_rifle_neutral {
void Endpoint::prepare_source(const std::vector<std::uint8_t>&,const std::vector<std::uint8_t>&){routed(true);}
void Endpoint::verify_static(Memory mem)const{if(!mem.bytes||mem.size!=0x200000)throw std::runtime_error("stub RAM geometry");}
bool Endpoint::waiting()const noexcept{return true;}
void Endpoint::buffer_applied(const unsigned char*,std::size_t){}
void Endpoint::restore_commit(Memory){}
void Endpoint::original_decision(Memory,const unsigned*,unsigned){routed(true);}
void Endpoint::admit(Memory,const unsigned*,std::uint64_t){routed(true);lifetime::BattleTicket t;if(lifetime_.begin_battle(lifetime::Profile::rifle_fixture_v3,lifetime_.rng(),t)!=lifetime::Error::none)throw std::runtime_error("stub phase");}
void Endpoint::invalidate_progress(){routed(true);}
void Endpoint::prepare_publication(Memory,const unsigned*,std::uint64_t,PendingPublication&)const{routed(true);throw std::runtime_error("stub publication guard");}
void Endpoint::check_pending(const PendingPublication&)const{routed(true);}
void Endpoint::accept_publication(const PendingPublication&){routed(true);}
#define STEP(x) void Endpoint::x(Memory,const unsigned*,std::uint64_t){routed(true);}
STEP(evasion) STEP(barrier) STEP(commit_enter) STEP(scan_enter) STEP(pop_enter) STEP(vm_decoded)
#undef STEP
#define STEP(x) void Endpoint::x(Memory,const unsigned*,unsigned,std::uint64_t){routed(true);}
STEP(producer_finish) STEP(commit_finish) STEP(scan_finish) STEP(pop_finish)
#undef STEP
const unsigned extra_native_ranges[]={0x957a8,0x9f8};const unsigned extra_native_range_count=1;
}
namespace srw3::profile_saber_neutral {
Status Endpoint::prepare_source(const std::vector<std::uint8_t>&,const std::vector<std::uint8_t>&)noexcept{return {};}
Status Endpoint::arm_initial_epoch(InitialEpochCapability&)noexcept{return {};}
Status Endpoint::verify_static(Memory mem)const noexcept{return mem.bytes&&mem.size==0x200000?Status{}:Status{Error::memory};}
Status stub(){++saber_calls;return reject_endpoint?Status{Error::state}:Status{};}
Status Endpoint::admit(Memory,const unsigned*,const InitialEpochCapability&)noexcept{auto s=stub();if(!s)return s;lifetime::BattleTicket t;return lifetime_.begin_battle(lifetime::Profile::gm_saber_initial_nonlethal_v1,lifetime_.rng(),t)==lifetime::Error::none?Status{}:Status{Error::state};}
Status Endpoint::invalidate_progress()noexcept{return stub();}
Status Endpoint::prepare_publication(Memory,const unsigned*,PendingPublication&)const noexcept{++saber_calls;return {Error::state};}
Status Endpoint::check_pending(const PendingPublication&)const noexcept{return {};}
Status Endpoint::accept_publication(const PendingPublication&)noexcept{return stub();}
#define STEP(x) Status Endpoint::x(Memory,const unsigned*)noexcept{return stub();}
STEP(evasion) STEP(barrier) STEP(commit_enter) STEP(scan_enter) STEP(pop_enter) STEP(vm_decoded)
#undef STEP
#define STEP(x) Status Endpoint::x(Memory,const unsigned*,unsigned)noexcept{return stub();}
STEP(commit_finish) STEP(scan_finish) STEP(pop_finish)
#undef STEP
const char* error_name(Error)noexcept{return "stub-guard";}
}
int run(bool rifle_mode){
 for(const char* key:{"SRW_SFC_GUNDAM_RIFLE_TRIAL","SRW_SFC_OWNED_TRIAL","SRW_SFC_OWNED_LETHAL_TRIAL","SRW_SFC_GM_SABER_TRIAL"})unsetenv(key);
 setenv("SRW_SFC_PROFILE",rifle_mode?"rifle_fixture_v3":"gm_saber_initial_nonlethal_v1",1);
 l::RngState rng{};verify(host.initialize_test_once(rifle_mode?n::Selection::rifle_fixture_v3:n::Selection::gm_saber_initial_nonlethal_v1,rng));ready=true;
 std::vector<unsigned char> ram(0x200000);host_bytes=ram.data();host_size=static_cast<unsigned>(ram.size());CPUState cpu{};cpu.write_half=psx_write_half;
 backend(&cpu);verify(srw_sfc_profile_lifetime()==&host.lifetime());
 for(int* flag:{&mock_loader,&mock_registered,&mock_depth,&mock_capture,&mock_compiler,&mock_busy,&g_psx_precise_slice,&g_ls_mode,&g_ls_replay_active,&g_dma_exec_depth,&g_psx_render_pass_active,&mock_exception,&mock_rewind}){
  fatal([&]{*flag=1;srw_sfc_profile_validate_backend(&cpu);});
 }
 fatal([&]{n::CallbackScope scope;srw_sfc_rifle_evasion(&cpu);});
 {n::CallbackScope scope;verify(srw_sfc_profile_validate_backend(&cpu)==1);}
 fatal([&]{setenv("SRW_SFC_PROFILE",rifle_mode?"gm_saber_initial_nonlethal_v1":"rifle_fixture_v3",1);srw_sfc_rifle_admit(&cpu);});
 fatal([&]{reject_endpoint=true;srw_sfc_rifle_evasion(&cpu);});
 fatal([&]{reject_endpoint=true;srw_sfc_rifle_barrier(&cpu);});
 fatal([&]{srw_sfc_rifle_publish(&cpu);});verify(writes==0);
 if(!rifle_mode){fatal([&]{srw_sfc_rifle_admit(&cpu);});verify(host.saber_request()&&host.saber_begin()&&host.saber_applied(n::digest_from_hex("e72ae7e3ab9b0c746ff791d1a32dc4546488262620af38ee3fd4c1a6fb632421"))&&host.saber_commit());}
 fatal([&]{reject_endpoint=true;srw_sfc_rifle_admit(&cpu);});
 verify(srw_sfc_rifle_admit(&cpu)==1&&host.admitted()&&mock_saves&&mock_rewinds);
 verify(srw_sfc_rifle_evasion(&cpu)==1&&srw_sfc_rifle_barrier(&cpu)==1);
 verify(srw_sfc_rifle_commit_enter(&cpu)==0&&srw_sfc_rifle_commit_finish(&cpu,0)==0);
 const auto before=rifle_calls+saber_calls;verify(srw_sfc_rifle_producer_finish(&cpu,0)==0);verify(rifle_calls+saber_calls==before+(rifle_mode?1u:0u));
 verify(srw_sfc_rifle_original_decision(&cpu,0)==0);
 verify(rifle_mode?(rifle_calls>0&&saber_calls==0):(saber_calls>0&&rifle_calls==0));
 fatal([&]{srw_sfc_rifle_restore_request();});fatal([&]{srw_sfc_rifle_reset();});fatal([&]{srw_sfc_profile_test_bootstrap();});fatal([&]{srw_sfc_rifle_admit(&cpu);});
 verify(host.lifetime().boot_generation()==1&&l::same_rng(rng,host.lifetime().rng())&&writes==0);
 std::cout<<"PASS "<<checks<<" "<<(rifle_mode?"rifle":"saber")<<" actual native wrapper/link-stub routing and fail-stop checks\n";return 0;
}
int main(int argc,char**argv){try{if(argc!=2)return 2;return run(std::strcmp(argv[1],"rifle")==0);}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}

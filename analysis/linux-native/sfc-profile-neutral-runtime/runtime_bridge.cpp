// Sole neutral v2 Lifetime; fixed test profile chosen once at true boot.
// No new license grant. Original game HP/ammo/EN/morale/cleanup writers remain.
#include "runtime_bridge.hpp"
#include "../sfc-profile-rifle-neutral/rifle_endpoint.hpp"
#include "../sfc-profile-saber-neutral/saber_endpoint.hpp"
#include "../sfc-owned-trial/backend_ranges.hpp"
#include "../sfc-rng-wire/sfc_rng_wire.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include "cpu_state.h"
#include "psx_cycles.h"
#include "overlay_loader.h"
#include "overlay_capture.h"
#include "autocompile.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <stdexcept>
#include <type_traits>
#if defined(PSX_HAS_OVERLAY_DISPATCH) || defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Neutral test profiles require static native dispatch without overlays/COSIM/PGXP
#endif
extern "C" {
extern int g_psx_precise_slice,g_ls_mode,g_ls_replay_active;
extern volatile int g_ds_recording;
extern int g_dma_exec_depth,g_psx_render_pass_active;
extern void (*g_overlay_flush_pending_cycles)(void);
unsigned char* memory_get_ram_ptr(void);
unsigned memory_get_ram_bytes(void);
int dirty_ram_text_image_registered(void);
int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned);
void dirty_ram_span_get(unsigned*,unsigned*);
void psx_write_half(unsigned,unsigned short);
int psx_get_in_exception(void);
void psx_mod_set_savestate_blocked(int);
void psx_mod_set_rewind_blocked(int);
int savestate_title_blocked(void);
int psx_rewind_title_blocked(void);
int psx_rewind_is_open(void);
}
namespace {
namespace n=srw3::profile_neutral;namespace l=srw3::profile_session;
namespace rn=srw3::profile_rifle_neutral;namespace sn=srw3::profile_saber_neutral;
n::Host host{};
rn::Endpoint rifle{host.lifetime()};sn::Endpoint saber{host.lifetime()};
sn::InitialEpochCapability saber_capability{};
bool ready=false,outcome_audit=false;
void require(bool v,const char* why){if(!v)throw std::runtime_error(why);}
void check(sn::Status s,const char* why){
 if(s)return;
 // Fixed failure classifications only, no guest/PC/RNG values.
 throw std::runtime_error(std::string(why)+"/"+sn::error_name(s.error));
}
[[noreturn]] void stop(const char* site,const char* why)noexcept{
 std::fprintf(stderr,"SRW_SFC_PROFILE rejected site=%s reason=%s; no fallback\n",site,why);std::fflush(stderr);std::_Exit(86);
}
bool is_rifle(){return host.selected()==n::Selection::rifle_fixture_v3;}
n::Selection configured(){
 const char* v=std::getenv("SRW_SFC_PROFILE");
 if(!v||!*v)return n::Selection::none;
 if(std::strcmp(v,"rifle_fixture_v3")==0)return n::Selection::rifle_fixture_v3;
 if(std::strcmp(v,"gm_saber_initial_nonlethal_v1")==0)return n::Selection::gm_saber_initial_nonlethal_v1;
 throw std::runtime_error("unknown fixed profile");
}
bool enabled(){
 for(const char* name:{"SRW_SFC_GUNDAM_RIFLE_TRIAL","SRW_SFC_OWNED_TRIAL","SRW_SFC_OWNED_LETHAL_TRIAL","SRW_SFC_GM_SABER_TRIAL"}){
  const char* value=std::getenv(name);require(!value||!*value,"old profile owner enabled");}
 const auto value=configured();if(!ready&&value==n::Selection::none)return false;
 require(value!=n::Selection::none&&(!ready||value==host.selected()),"fixed profile changed after boot");return true;
}
std::vector<unsigned char> read_file(const char* var,std::size_t exact){
 const char* path=std::getenv(var);require(path&&*path,"explicit source/fixture path");
 std::ifstream f(path,std::ios::binary|std::ios::ate);require(bool(f),"input open");require(f.tellg()==static_cast<std::streamoff>(exact),"input size");f.seekg(0);
 std::vector<unsigned char> b(exact);require(bool(f.read(reinterpret_cast<char*>(b.data()),static_cast<std::streamsize>(exact))),"input read");return b;
}
void session_outcome(const char* event){if(outcome_audit){const auto& session=host.lifetime();std::fprintf(stderr,"SRW_SFC_SESSION outcome=%s boot=%u publication=%llu completed=%llu\n",event,session.started()?1u:0u,static_cast<unsigned long long>(session.publications()),static_cast<unsigned long long>(session.completed_battles()));std::fflush(stderr);}}
void outcome(const char* event){if(outcome_audit){const auto& session=host.lifetime();std::fprintf(stderr,"SRW_SFC_PROFILE outcome=%s admitted=%llu cleanup_completed=%llu\n",event,static_cast<unsigned long long>(session.encounter_epoch()),static_cast<unsigned long long>(session.completed_battles()));std::fflush(stderr);}}
void load(){
 require(!ready&&!host.lifetime().started(),"test bootstrap already started");
 const char* option=std::getenv("SRW_SFC_PROFILE_TEST_BOOTSTRAP");require(option&&std::strcmp(option,"explicit_ring_once_v1")==0,"explicit test-only bootstrap option");
 const char* audit=std::getenv("SRW_SFC_PROFILE_OUTCOME_AUDIT");require(!audit||!*audit||std::strcmp(audit,"1")==0,"outcome option");
 const auto selected=configured();require(selected!=n::Selection::none,"fixed profile required");
 const auto rom=read_file("SRW_SFC_OWNED_ROM",1572864),boot=read_file("SRW_SFC_OWNED_BOOT",1232896);
 const auto wire=read_file("SRW_SFC_OWNED_RNG_FIXTURE",srw3::sfc_rng_wire::wire_size);l::RngState rng{};
 const char* identity=selected==n::Selection::rifle_fixture_v3?"79d2adc7a24d7d900a9062836bc03919103641075c2c17cf217ddbb9ad3553e7":"6a086f38afeedf2bf78067114eb3f8081400042e05c88b0e74aef2954a5d5266";
 require(fixed_exchange::sha256(wire)==identity,"fixed test ring identity");
 require(srw3::sfc_rng_wire::decode(wire.data(),wire.size(),rng)==srw3::sfc_rng_wire::Error::none,"explicit RNG wire");
 if(selected==n::Selection::rifle_fixture_v3)rifle.prepare_source(rom,boot);else check(saber.prepare_source(rom,boot),"authenticated saber source");
 require(host.initialize_test_once(selected,rng),"sole Session test bootstrap");
 if(selected==n::Selection::gm_saber_initial_nonlethal_v1)check(saber.arm_initial_epoch(saber_capability),"initial saber capability");
 outcome_audit=audit&&*audit;ready=true;session_outcome("boot");
}
rn::Memory memory(){return {memory_get_ram_ptr(),memory_get_ram_bytes()};}
sn::Memory saber_memory(){const auto m=memory();require(m.size<=0xffffffffu,"RAM size representation");return {m.bytes,static_cast<unsigned>(m.size)};}
bool active(){return is_rifle()?rifle.active():saber.active();}
bool waiting(){return is_rifle()?rifle.waiting():saber.waiting();}
bool overlap(unsigned lo,unsigned hi,const unsigned* spans,unsigned count){for(unsigned i=0;i<count;++i)if(lo<spans[2*i]+spans[2*i+1]&&hi>spans[2*i])return true;return false;}
void backend(const CPUState* cpu){
 require(cpu&&cpu->gpr[0]==0&&cpu->write_half==psx_write_half,"CPU/store callback");
 require(!g_psx_precise_slice&&!g_ls_mode&&!g_ls_replay_active&&!g_ds_recording&&!g_dma_exec_depth&&!g_psx_render_pass_active&&!g_overlay_flush_pending_cycles&&!psx_get_in_exception()&&!(cpu->cop0[12]&0x10000u)&&!psx_rewind_is_open(),"backend mode");
 if(host.admitted())require(savestate_title_blocked()&&psx_rewind_title_blocked(),"owner lifetime");
 int on=1,registered=1,depth=1,capture=1;std::uint32_t progress=1;
 overlay_loader_get_status(&on,&registered,nullptr,nullptr,0,nullptr,0,nullptr,0,nullptr,nullptr,nullptr);
 overlay_loader_native_nesting(&depth,&progress);overlay_autocapture_get_status(&capture,nullptr,nullptr);
 require(!on&&!registered&&!depth&&!progress&&!capture&&!autocompile_configured()&&!autocompile_busy(),"overlay/capture/compiler");
 unsigned lo=0,hi=0;dirty_ram_span_get(&lo,&hi);const unsigned* extra_native_ranges=is_rifle()?rn::extra_native_ranges:sn::extra_native_ranges;const unsigned count=is_rifle()?rn::extra_native_range_count:sn::extra_native_range_count;
 require(!srw_owned_trial::forced_native_overlap(lo,hi)&&!overlap(lo,hi,extra_native_ranges,count),"forced interpreter");
 require(dirty_ram_text_image_registered()&&dirty_ram_text_native_ok_ranges(srw_owned_trial::native_ranges,srw_owned_trial::native_range_count)&&dirty_ram_text_native_ok_ranges(extra_native_ranges,count),"native semantic ranges");
 const auto mem=memory();require(mem.bytes&&mem.size==0x200000u,"RAM geometry");
 if(is_rifle())rifle.verify_static(mem);else check(saber.verify_static(saber_memory()),"saber static source");
}
template<class F>int call(CPUState*cpu,const char*site,F fn,bool admission=false)noexcept{
 try{n::CallbackScope scope;if(!enabled())return 0;if(!ready&&!admission)return 0;require(ready&&host.lifetime().started(),"boot Session required");backend(cpu);return fn();}
 catch(const std::exception&e){stop(site,e.what());}catch(...){stop(site,"unknown bridge failure");}
}
template<class F>int cleanup_call(CPUState*cpu,const char*site,F fn)noexcept{
 try{n::CallbackScope scope;if(!enabled()||!ready||!waiting())return 0;backend(cpu);fn();return 0;}
 catch(const std::exception&e){stop(site,e.what());}catch(...){stop(site,"unknown cleanup failure");}
}
template<class F>void restore_call(const char*site,F fn)noexcept{
 try{n::CallbackScope scope;if(!enabled())return;require(ready&&host.restore_allowed()&&!active(),"restore/reset outside pristine pre-admission boot");fn();}
 catch(const std::exception&e){stop(site,e.what());}catch(...){stop(site,"unknown restore failure");}
}
int invalidate_progress(){
 require(ready&&host.lifetime().phase()==l::Phase::card&&!rifle.active()&&!saber.active(),"card cache invalidation phase");
 if(host.invalidation_already_acknowledged())return 1;
 if(is_rifle())rifle.invalidate_progress();else check(saber.invalidate_progress(),"saber cache invalidation");
 require(host.mark_invalidated(),"card operation identity");return 1;
}
template<class Pending,class Prepare,class Check,class Accept>void publish(CPUState*cpu,Prepare prepare,Check check_pending,Accept accept){
 Pending first;prepare(first);psx_store_cycle_barrier();backend(cpu);
 Pending current;prepare(current);check_pending(current);
 const auto pub=current.publication();
 const auto mem=memory();require(pub.result_address>=0x80000000u,"publication address");const unsigned p=pub.result_address-0x80000000u;
 require(p<mem.size&&mem.size-p>=2&&pub.flags<=0xffffu,"publication store geometry");
 cpu->write_half(pub.result_address,static_cast<unsigned short>(pub.flags));
 require((unsigned(mem.bytes[p])|(unsigned(mem.bytes[p+1])<<8))==pub.flags,"publication store");
 if constexpr(std::is_same<Pending,rn::PendingPublication>::value)cpu->gpr[18]=pub.s2_damage;else cpu->gpr[18]=pub.damage;
 const auto before=host.lifetime().publications();accept(current);if(host.lifetime().publications()!=before)session_outcome("publication");
}
}
extern "C" void srw_sfc_profile_test_bootstrap(void)noexcept{try{n::CallbackScope scope;if(!enabled())return;load();}catch(const std::exception&e){stop("test-bootstrap",e.what());}catch(...){stop("test-bootstrap","unknown bootstrap failure");}}
extern "C" l::Lifetime* srw_sfc_profile_lifetime(void)noexcept{return ready?&host.lifetime():nullptr;}
extern "C" int srw_sfc_profile_validate_backend(CPUState*cpu)noexcept{try{n::InternalScope scope;require(ready&&enabled(),"boot Session required");backend(cpu);return 1;}catch(const std::exception&e){stop("shared-backend",e.what());}catch(...){stop("shared-backend","unknown backend failure");}}
extern "C" int srw_sfc_profile_invalidate_progress(void)noexcept{try{n::InternalScope scope;return invalidate_progress();}catch(const std::exception&e){stop("progress-invalidation",e.what());}catch(...){stop("progress-invalidation","unknown cache failure");}}
// Historical ABI names identify verified source locations, not owner selection.
extern "C" void srw_sfc_rifle_restore_request(void)noexcept{restore_call("restore-request",[]{if(is_rifle())rifle.restore_request();else require(host.saber_request(),"saber restore request");});}
extern "C" void srw_sfc_rifle_restore_buffer_begin(void)noexcept{restore_call("restore-buffer",[]{if(is_rifle())rifle.buffer_begin();else require(host.saber_begin(),"saber restore begin");});}
extern "C" void srw_sfc_rifle_restore_buffer_applied(const unsigned char*b,std::size_t size,CPUState*)noexcept{
 restore_call("restore-applied",[&]{if(is_rifle())rifle.buffer_applied(b,size);else{
  n::Digest digest{};if(b&&size&&size<=32u*1024u*1024u)digest=n::digest_from_hex(fixed_exchange::sha256(std::vector<unsigned char>(b,b+size)).c_str());
  require(host.saber_applied(digest),"saber accepted blob identity");}});
}
extern "C" void srw_sfc_rifle_restore_commit(CPUState*cpu)noexcept{restore_call("restore-commit",[&]{backend(cpu);if(is_rifle())rifle.restore_commit(memory());else require(host.saber_commit(),"saber restore final commit");});}
extern "C" void srw_sfc_rifle_restore_abort(void)noexcept{restore_call("restore-abort",[]{if(is_rifle())rifle.restore_abort();else host.saber_abort();});}
extern "C" void srw_sfc_rifle_reset(void)noexcept{if(!ready)return;restore_call("reset",[]{if(is_rifle())rifle.reset();else host.saber_abort();});}
extern "C" int srw_sfc_rifle_original_decision(CPUState*cpu,unsigned ret)noexcept{
 // This extra 52-decision notification is not a saber-owned battle hook.
 try{n::CallbackScope scope;if(!enabled()||!ready||!is_rifle()||!rifle.decision_pending())return 0;
  backend(cpu);rifle.original_decision(memory(),cpu->gpr,ret);return 0;
 }catch(const std::exception&e){stop("original-decision",e.what());}catch(...){stop("original-decision","unknown decision failure");}
}
extern "C" int srw_sfc_rifle_admit(CPUState*cpu)noexcept{return call(cpu,"admit",[&]{
 require(!host.admitted(),"selected fixed profile already consumed");
 if(is_rifle())rifle.admit(memory(),cpu->gpr,psx_cycle_count);else{require(host.saber_admission_ready(),"exact successful saber initial restore required");check(saber.admit(saber_memory(),cpu->gpr,saber_capability),"saber admission");}
 require(host.mark_admitted(),"selected owner admission receipt");psx_mod_set_savestate_blocked(1);psx_mod_set_rewind_blocked(1);outcome("admitted");return 1;},true);}
extern "C" int srw_sfc_rifle_evasion(CPUState*cpu)noexcept{return call(cpu,"evasion",[&]{if(is_rifle())rifle.evasion(memory(),cpu->gpr,psx_cycle_count);else check(saber.evasion(saber_memory(),cpu->gpr),"saber evasion");cpu->gpr[2]=0;return 1;});}
extern "C" int srw_sfc_rifle_barrier(CPUState*cpu)noexcept{return call(cpu,"barrier",[&]{if(is_rifle())rifle.barrier(memory(),cpu->gpr,psx_cycle_count);else check(saber.barrier(saber_memory(),cpu->gpr),"saber barrier");cpu->gpr[2]=0;return 1;});}
extern "C" int srw_sfc_rifle_publish(CPUState*cpu)noexcept{return call(cpu,"publish",[&]{
 if(is_rifle())publish<rn::PendingPublication>(cpu,[&](auto&p){rifle.prepare_publication(memory(),cpu->gpr,psx_cycle_count,p);},[&](auto&p){rifle.check_pending(p);},[&](auto&p){rifle.accept_publication(p);});
 else publish<sn::PendingPublication>(cpu,[&](auto&p){check(saber.prepare_publication(saber_memory(),cpu->gpr,p),"saber publication");},[&](auto&p){check(saber.check_pending(p),"saber pending");},[&](auto&p){check(saber.accept_publication(p),"saber acceptance");});
 return 1;});}
extern "C" int srw_sfc_rifle_producer_finish(CPUState*cpu,unsigned ret)noexcept{return call(cpu,"producer-finish",[&]{if(is_rifle())rifle.producer_finish(memory(),cpu->gpr,ret,psx_cycle_count);return 0;});}
extern "C" int srw_sfc_rifle_commit_enter(CPUState*cpu)noexcept{return call(cpu,"commit_enter",[&]{if(is_rifle())rifle.commit_enter(memory(),cpu->gpr,psx_cycle_count);else check(saber.commit_enter(saber_memory(),cpu->gpr),"saber commit_enter");return 0;});}
extern "C" int srw_sfc_rifle_commit_finish(CPUState*cpu,unsigned ret)noexcept{return call(cpu,"commit_finish",[&]{if(is_rifle())rifle.commit_finish(memory(),cpu->gpr,ret,psx_cycle_count);else check(saber.commit_finish(saber_memory(),cpu->gpr,ret),"saber commit_finish");return 0;});}
extern "C" int srw_sfc_rifle_cleanup_scan_enter(CPUState*cpu)noexcept{return cleanup_call(cpu,"scan_enter",[&]{if(is_rifle())rifle.scan_enter(memory(),cpu->gpr,psx_cycle_count);else check(saber.scan_enter(saber_memory(),cpu->gpr),"saber scan_enter");});}
extern "C" int srw_sfc_rifle_cleanup_scan_finish(CPUState*cpu,unsigned ret)noexcept{return cleanup_call(cpu,"scan_finish",[&]{if(is_rifle())rifle.scan_finish(memory(),cpu->gpr,ret,psx_cycle_count);else check(saber.scan_finish(saber_memory(),cpu->gpr,ret),"saber scan_finish");});}
extern "C" int srw_sfc_rifle_cleanup_pop_enter(CPUState*cpu)noexcept{return cleanup_call(cpu,"pop_enter",[&]{if(is_rifle())rifle.pop_enter(memory(),cpu->gpr,psx_cycle_count);else check(saber.pop_enter(saber_memory(),cpu->gpr),"saber pop_enter");});}
extern "C" int srw_sfc_rifle_cleanup_pop_finish(CPUState*cpu,unsigned ret)noexcept{return cleanup_call(cpu,"pop_finish",[&]{if(is_rifle())rifle.pop_finish(memory(),cpu->gpr,ret,psx_cycle_count);else check(saber.pop_finish(saber_memory(),cpu->gpr,ret),"saber pop_finish");});}
extern "C" int srw_sfc_rifle_vm_decode_finish(CPUState*cpu)noexcept{return cleanup_call(cpu,"vm-decode",[&]{
 if(is_rifle())rifle.vm_decoded(memory(),cpu->gpr,psx_cycle_count);else check(saber.vm_decoded(saber_memory(),cpu->gpr),"saber cleanup VM");
 if(!active()){outcome("cleanup-completed");session_outcome("completed");}});}

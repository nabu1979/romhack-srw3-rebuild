// Shared boot Session with a transient frozen, fixture-qualified rifle adapter.
// Original result HP/ammo/EN/morale/action and cleanup writers remain original.
#include "runtime_bridge.hpp"
#include "rifle_session_adapter.hpp"
#include "../sfc-gundam-rifle-runtime/runtime_reader.hpp"
#include "../sfc-gundam-rifle-runtime/fixture_gate.hpp"
#include "contract_pins.hpp"
#include "../sfc-owned-trial/backend_ranges.hpp"
#include "../sfc-rng-wire/sfc_rng_wire.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include "cpu_state.h"
#include "psx_cycles.h"
#include "overlay_loader.h"
#include "overlay_capture.h"
#include "autocompile.h"
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <stdexcept>
#if defined(PSX_HAS_OVERLAY_DISPATCH) || defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Rifle trial requires static generated dispatch without overlays/COSIM/PGXP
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
namespace r=srw3::rifle_runtime;
namespace m=r::model;
namespace l=srw3::profile_session;
namespace a=srw3::profile_rifle;
std::atomic_flag busy=ATOMIC_FLAG_INIT;
bool ready=false,outcome_audit=false;
l::Lifetime session{};a::Adapter state{session};
m::Binding binding{};r::SourceProof proof{};r::FixtureGate fixture{};
bool ever_admitted=false;
std::uint64_t invalidated_operation=0;
std::vector<unsigned char> rom,boot;
constexpr const char* profile="player_first_rifle_nonlethal_fixture_v1";
constexpr const char* fixture_sha="21dd4ed2717dbd5fd57b753d870f24a49be46cbcb71a82df229d2bcde0d69fe7";
constexpr std::size_t fixture_size=1440063;
constexpr unsigned extra_native_ranges[]={
 0x957a8,0x9f8,0x69aac,0x2b4,0x69de0,0x60,0x69f18,0x38,
 0x8b718,0x44,0x8c2d8,0xf8,0x6b608,0x1d0,
 // Original selected-actor/action cleanup helpers bracketed by VM receipts.
 0x88168,0x44,0x88524,0x260,0x8ff00,0x44,
 0x93444,0xa8,0x7bed8,0xf8,0x7c064,0x9c,
 // Original post-scan path preserves the selected pair's action headers.
 0x883f8,0x90,0x6a5cc,0x44,0x6a610,0x11c,0x89098,0x44,
 0x97a74,8,0x97b5c,8,0x8a308,8,0x8a3d8,8,0x6a21c,0x20,
};
constexpr unsigned static_spans[]={
 0x10000,0x10000, // complete original fixed script area, including wait/start
 0x21458,0x664,0x27e6c,0x644,0x2bd58,0x14d0, // relative table roots/entries
 // Selected unit/pilot records through the next distinct record, and all
 // mounted weapon records used by the original preparation of this pair.
 0x21af2,0x46,0x253dc,0x3a,0x2a1b8,0x3d,0x2b3b9,0x1f,
 0x2d228,0x55,0x308e0,0x22,
 0x52818,16,0x11de2c,4,0x122770,12,0x11e000,0x2000,
 0x11de10,4,0x11de28,4,0x1225a0,4,0x12273c,8,0x525fc,4,
 0x11de1c,4,0x11dd4c,4,0x11dc4c,4,0x122598,4,
 0x12278c,4,0x122794,4,0x122640,4,0x12264c,4,
};
[[noreturn]] void stop(const char* site,const char* why) noexcept {
 std::fprintf(stderr,"SRW_SFC_RIFLE rejected site=%s reason=%s; no fallback\n",site,why);
 std::fflush(stderr);std::_Exit(86);
}
void require(bool v,const char* why){if(!v)throw std::runtime_error(why);}
const char* error_name(r::Error e)noexcept{
 switch(e){
 case r::Error::none:return "none";case r::Error::memory:return "memory";
 case r::Error::source:return "source";case r::Error::fixture:return "fixture";
 case r::Error::frame:return "frame";case r::Error::script:return "script";
 case r::Error::identity:return "identity";case r::Error::neutral:return "neutral";
 case r::Error::graph:return "graph";case r::Error::alias:return "alias";
 case r::Error::sequence:return "sequence";case r::Error::prepared:return "prepared";
 case r::Error::model:return "model";case r::Error::cleanup:return "cleanup";
 }return "unknown";
}
void check(r::Error e,const char* why){
 if(e!=r::Error::none)throw std::runtime_error(std::string(why)+"/"+error_name(e));
}
const char* lifetime_error_name(l::Error e)noexcept{
 switch(e){case l::Error::none:return "none";case l::Error::bootstrap:return "bootstrap";
 case l::Error::rng:return "rng";case l::Error::phase:return "phase";case l::Error::profile:return "profile";
 case l::Error::token:return "token";case l::Error::exhausted:return "exhausted";
 case l::Error::publication:return "publication";case l::Error::operation:return "operation";}return "unknown";
}
void check(a::Status s,const char* why){
 if(s)return;
 if(s.error==a::Error::reader){check(s.reader_error,why);return;}
 if(s.error==a::Error::lifecycle)throw std::runtime_error(std::string(why)+"/lifetime-"+lifetime_error_name(s.lifetime_error));
 throw std::runtime_error(std::string(why)+(s.error==a::Error::pending?"/pending":"/adapter-state"));
}
struct Scope {Scope(){if(busy.test_and_set())stop("reentry","concurrent/nested bridge");}~Scope(){busy.clear();}};
r::Memory memory(){return {memory_get_ram_ptr(),memory_get_ram_bytes()};}
r::Digest from_hex(const char* hex){
 require(hex&&std::strlen(hex)==64,"digest encoding");r::Digest d{};
 auto nib=[](char c)->unsigned{if(c>='0'&&c<='9')return unsigned(c-'0');if(c>='a'&&c<='f')return unsigned(c-'a'+10);throw std::runtime_error("digest encoding");};
 for(unsigned i=0;i<32;++i)d[i]=static_cast<unsigned char>((nib(hex[2*i])<<4)|nib(hex[2*i+1]));
 return d;
}
std::vector<unsigned char> read_file(const char* var,std::size_t exact){
 const char* path=std::getenv(var);require(path&&*path,"explicit source/fixture path");
 std::ifstream f(path,std::ios::binary|std::ios::ate);require(bool(f),"input open");
 require(f.tellg()==static_cast<std::streamoff>(exact),"input size");f.seekg(0);
 std::vector<unsigned char> b(exact);require(bool(f.read(reinterpret_cast<char*>(b.data()),static_cast<std::streamsize>(exact))),"input read");return b;
}
bool enabled(){
 const char* value=std::getenv("SRW_SFC_GUNDAM_RIFLE_TRIAL");
 if(!ready&&(!value||!*value))return false;
 require(value&&std::strcmp(value,profile)==0,"explicit rifle profile");
 for(const char* name:{"SRW_SFC_OWNED_TRIAL","SRW_SFC_OWNED_LETHAL_TRIAL","SRW_SFC_GM_SABER_TRIAL"}){const char* old=std::getenv(name);require(!old||!*old,"other owner enabled");}
 return true;
}
void session_outcome(const char* event){if(outcome_audit){std::fprintf(stderr,"SRW_SFC_SESSION outcome=%s boot=%u publication=%llu completed=%llu\n",event,session.started()?1u:0u,static_cast<unsigned long long>(session.publications()),static_cast<unsigned long long>(session.completed_battles()));std::fflush(stderr);}}
void load(){
 require(!ready&&!session.started(),"test bootstrap already started");
 const char* option=std::getenv("SRW_SFC_PROFILE_TEST_BOOTSTRAP");
 require(option&&std::strcmp(option,"explicit_ring_once_v1")==0,"explicit test-only bootstrap option");
 const char* audit=std::getenv("SRW_SFC_RIFLE_OUTCOME_AUDIT");require(!audit||!*audit||std::strcmp(audit,"1")==0,"outcome option");outcome_audit=audit&&*audit;
 rom=read_file("SRW_SFC_OWNED_ROM",1572864);boot=read_file("SRW_SFC_OWNED_BOOT",1232896);
 require(r::verify_source_proof(rom,boot,r::request(),proof),"authenticated source proof");
 const auto wire=read_file("SRW_SFC_OWNED_RNG_FIXTURE",srw3::sfc_rng_wire::wire_size);m::resolution::RngState rng{};
 require(fixed_exchange::sha256(wire)=="79d2adc7a24d7d900a9062836bc03919103641075c2c17cf217ddbb9ad3553e7","fixed test ring identity");
 require(srw3::sfc_rng_wire::decode(wire.data(),wire.size(),rng)==srw3::sfc_rng_wire::Error::none,"explicit RNG wire");
 // These digests bind verified complete source inputs and pinned authored/source
 // recipe dependencies. verify_components.py authenticates them before build.
 binding=m::Binding{from_hex(r::pins::rules),from_hex(r::pins::native),from_hex(r::pins::cleanup)};
 r::FixtureGate next_fixture;require(next_fixture.configure(from_hex(fixture_sha)),"fixture initialize");
 require(session.initialize_test_once(l::TestBootstrap::explicit_ring_once_v1,rng)==l::Error::none,"shared Session test bootstrap");
 fixture=next_fixture;ready=true;session_outcome("boot");
}
bool active(){return ready&&state.active();}
bool cleanup_active(){const auto p=state.phase();return p==m::Phase::committed||p==m::Phase::removal_returned||p==m::Phase::inner_returned;}
bool overlap(unsigned lo,unsigned hi,const unsigned* spans,unsigned count){for(unsigned i=0;i<count;++i)if(lo<spans[2*i]+spans[2*i+1]&&hi>spans[2*i])return true;return false;}
void backend(const CPUState* cpu){
 require(cpu&&cpu->gpr[0]==0&&cpu->write_half==psx_write_half,"CPU/store callback");
 require(!g_psx_precise_slice&&!g_ls_mode&&!g_ls_replay_active&&!g_ds_recording&&!g_dma_exec_depth&&!g_psx_render_pass_active&&!g_overlay_flush_pending_cycles&&!psx_get_in_exception()&&!(cpu->cop0[12]&0x10000u)&&!psx_rewind_is_open(),"backend mode");
 if(ever_admitted)require(savestate_title_blocked()&&psx_rewind_title_blocked(),"owner lifetime");
 int on=1,registered=1,depth=1,capture=1;std::uint32_t progress=1;
 overlay_loader_get_status(&on,&registered,nullptr,nullptr,0,nullptr,0,nullptr,0,nullptr,nullptr,nullptr);
 overlay_loader_native_nesting(&depth,&progress);overlay_autocapture_get_status(&capture,nullptr,nullptr);
 require(!on&&!registered&&!depth&&!progress&&!capture&&!autocompile_configured()&&!autocompile_busy(),"overlay/capture/compiler");
 unsigned lo=0,hi=0;dirty_ram_span_get(&lo,&hi);constexpr unsigned count=sizeof(extra_native_ranges)/sizeof(extra_native_ranges[0])/2;
 require(!srw_owned_trial::forced_native_overlap(lo,hi)&&!overlap(lo,hi,extra_native_ranges,count),"forced interpreter");
 require(dirty_ram_text_image_registered()&&dirty_ram_text_native_ok_ranges(srw_owned_trial::native_ranges,srw_owned_trial::native_range_count)&&dirty_ram_text_native_ok_ranges(extra_native_ranges,count),"native semantic ranges");
 const auto mem=memory();require(mem.bytes&&mem.size==0x200000u,"RAM geometry");
 for(unsigned i=0;i<sizeof(static_spans)/sizeof(static_spans[0]);i+=2){const unsigned p=static_spans[i],n=static_spans[i+1];const std::size_t f=p-0x10000u+0x800u;require(p<=mem.size&&n<=mem.size-p&&f<=boot.size()&&n<=boot.size()-f,"static bounds");require(std::memcmp(mem.bytes+p,boot.data()+f,n)==0,"static source binding");}
 require(std::memcmp(mem.bytes+0x15dd00,boot.data()+0x12cbcc,0xf4)==0,"copied scope code");
}
r::Authority authority(){return {fixture.generation(),psx_cycle_count,fixture.starting(),true};}
void outcome(const char* event){if(outcome_audit){std::fprintf(stderr,"SRW_SFC_RIFLE outcome=%s admitted=%llu cleanup_completed=%llu\n",event,static_cast<unsigned long long>(session.encounter_epoch()),static_cast<unsigned long long>(session.completed_battles()));std::fflush(stderr);}}
template<class F>int call(CPUState* cpu,const char* site,F f,bool admission=false)noexcept{
 try{Scope scope;if(!enabled())return 0;if(!ready&&!admission)return 0;require(ready&&session.started(),"boot Session required");backend(cpu);return f();}catch(const std::exception&e){stop(site,e.what());}catch(...){stop(site,"unknown bridge failure");}
}
template<class F>void restore_call(const char* site,F f)noexcept{
 try{Scope scope;if(!enabled())return;require(ready&&session.started(),"boot Session required");require(!ever_admitted&&!active()&&session.phase()==l::Phase::idle,"restore/reset after owner admission");f();}catch(const std::exception&e){stop(site,e.what());}catch(...){stop(site,"unknown restore failure");}
}
int invalidate_progress(){
 require(ready&&session.started()&&session.phase()==l::Phase::card&&!state.active(),"card cache invalidation phase");
 const auto serial=session.operation_serial();require(serial!=0,"card operation identity");
 if(serial==invalidated_operation)return 1;
 check(state.invalidate_progress(),"rifle cache invalidation");
 fixture.reset();invalidated_operation=serial;return 1;
}
template<class F>int cleanup_call(CPUState* cpu,const char* site,F f)noexcept{if(!ready||!cleanup_active())return 0;return call(cpu,site,[&]{check(f(),"causal cleanup boundary");return 0;});}
}
extern "C" void srw_sfc_profile_test_bootstrap(void)noexcept{
 try{Scope scope;if(!enabled())return;load();}catch(const std::exception& e){stop("test-bootstrap",e.what());}catch(...){stop("test-bootstrap","unknown bootstrap failure");}
}
// Card bridge borrows this sole lifetime. It must never construct another one
// or invoke bootstrap. Native callback composition remains a separate recipe.
extern "C" l::Lifetime* srw_sfc_profile_lifetime(void)noexcept{return ready?&session:nullptr;}
extern "C" int srw_sfc_profile_validate_backend(CPUState* cpu)noexcept{
 try{Scope scope;require(ready&&session.started()&&enabled(),"boot Session required");backend(cpu);return 1;}
 catch(const std::exception& e){stop("shared-backend",e.what());}catch(...){stop("shared-backend","unknown backend failure");}
}
extern "C" int srw_sfc_profile_invalidate_progress(void)noexcept{
 try{Scope scope;return invalidate_progress();}catch(const std::exception& e){stop("progress-invalidation",e.what());}catch(...){stop("progress-invalidation","unknown cache failure");}
}
extern "C" void srw_sfc_rifle_restore_request(void)noexcept{restore_call("restore-request",[]{fixture.restore_request();});}
extern "C" void srw_sfc_rifle_restore_buffer_begin(void)noexcept{restore_call("restore-buffer",[]{fixture.buffer_begin();});}
extern "C" void srw_sfc_rifle_restore_buffer_applied(const unsigned char* b,std::size_t n,CPUState*)noexcept{
 restore_call("restore-applied",[&]{r::Digest d{};if(b&&n==fixture_size)d=from_hex(fixed_exchange::sha256(std::vector<unsigned char>(b,b+n)).c_str());fixture.buffer_applied(d);});
}
extern "C" void srw_sfc_rifle_restore_commit(CPUState* cpu)noexcept{
 restore_call("restore-commit",[&]{if(fixture.phase()!=r::FixturePhase::applied){fixture.restore_abort();return;}backend(cpu);fixture.restore_commit(r::confirmation_checkpoint(memory()));});
}
extern "C" void srw_sfc_rifle_restore_abort(void)noexcept{restore_call("restore-abort",[]{fixture.restore_abort();});}
extern "C" void srw_sfc_rifle_reset(void)noexcept{if(!ready)return;restore_call("reset",[]{fixture.reset();});}
extern "C" int srw_sfc_rifle_original_decision(CPUState* cpu,unsigned ret)noexcept{
 if(!ready||(fixture.phase()!=r::FixturePhase::waiting&&fixture.phase()!=r::FixturePhase::starting))return 0;
 return call(cpu,"original-decision",[&]{const bool owner=ret==0x8006b63cu&&cpu->gpr[31]==ret&&r::confirmation_checkpoint(memory());fixture.original_decision(owner,cpu->gpr[2]);return 0;});
}
extern "C" int srw_sfc_rifle_admit(CPUState* cpu)noexcept{
 return call(cpu,"admit",[&]{require(fixture.starting(),"exact successful restore and one Circle required");check(state.admit(memory(),cpu->gpr,authority(),proof,rom,boot,binding),"current source-qualified admission");require(fixture.consume(state.inspection().generation),"fixture generation consume");ever_admitted=true;psx_mod_set_savestate_blocked(1);psx_mod_set_rewind_blocked(1);outcome("admitted");return 1;},true);
}
extern "C" int srw_sfc_rifle_evasion(CPUState* cpu)noexcept{return call(cpu,"evasion",[&]{check(state.evasion(memory(),cpu->gpr,authority()),"evasion boundary");cpu->gpr[2]=0;return 1;});}
extern "C" int srw_sfc_rifle_barrier(CPUState* cpu)noexcept{return call(cpu,"barrier",[&]{check(state.barrier(memory(),cpu->gpr,authority()),"barrier boundary");cpu->gpr[2]=0;return 1;});}
extern "C" int srw_sfc_rifle_publish(CPUState* cpu)noexcept{
 return call(cpu,"publish",[&]{a::PendingPublication pending;check(state.prepare_publication(memory(),cpu->gpr,authority(),pending),"P0 publication boundary");
  psx_store_cycle_barrier();backend(cpu);
  // Barrier/device work precedes a second current guard; neither preparation
  // mutates Session or transaction. Never accept the pre-barrier proposal.
  a::PendingPublication current;check(state.prepare_publication(memory(),cpu->gpr,authority(),current),"P0 current publication boundary");
  check(state.check_pending(current),"P0 Session preflight");const auto pub=current.publication();
  cpu->write_half(pub.result_address,static_cast<unsigned short>(pub.flags));const auto mem=memory();const unsigned p=pub.result_address-0x80000000u;
  require((unsigned(mem.bytes[p])|(unsigned(mem.bytes[p+1])<<8))==pub.flags,"publication store");cpu->gpr[18]=pub.s2_damage;
  check(state.accept_publication(current),"P0 Session acceptance");session_outcome("publication");return 1;});
}
extern "C" int srw_sfc_rifle_producer_finish(CPUState* cpu,unsigned ret)noexcept{return call(cpu,"producer-finish",[&]{check(state.producer_finish(memory(),cpu->gpr,ret,authority()),"original producer endpoint");return 0;});}
extern "C" int srw_sfc_rifle_commit_enter(CPUState* cpu)noexcept{return call(cpu,"commit-enter",[&]{check(state.commit_enter(memory(),cpu->gpr,authority()),"original commit admission");return 0;});}
extern "C" int srw_sfc_rifle_commit_finish(CPUState* cpu,unsigned ret)noexcept{return call(cpu,"commit-finish",[&]{check(state.commit_finish(memory(),cpu->gpr,ret,authority()),"original commit endpoint");return 0;});}
extern "C" int srw_sfc_rifle_cleanup_scan_enter(CPUState* cpu)noexcept{return cleanup_call(cpu,"scan-enter",[&]{return state.scan_enter(memory(),cpu->gpr,authority());});}
extern "C" int srw_sfc_rifle_cleanup_scan_finish(CPUState* cpu,unsigned ret)noexcept{return cleanup_call(cpu,"scan-finish",[&]{return state.scan_finish(memory(),cpu->gpr,ret,authority());});}
extern "C" int srw_sfc_rifle_cleanup_pop_enter(CPUState* cpu)noexcept{return cleanup_call(cpu,"pop-enter",[&]{return state.pop_enter(memory(),cpu->gpr,authority());});}
extern "C" int srw_sfc_rifle_cleanup_pop_finish(CPUState* cpu,unsigned ret)noexcept{return cleanup_call(cpu,"pop-finish",[&]{return state.pop_finish(memory(),cpu->gpr,ret,authority());});}
extern "C" int srw_sfc_rifle_vm_decode_finish(CPUState* cpu)noexcept{
 if(!ready||!cleanup_active())return 0;
 return call(cpu,"vm-decode",[&]{check(state.vm_decoded(memory(),cpu->gpr,authority()),"original cleanup VM transition");if(state.phase()==m::Phase::terminal){outcome("cleanup-completed");session_outcome("completed");}return 0;});
}

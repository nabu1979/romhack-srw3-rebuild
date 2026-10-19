// Private prototype additions; no new license grant.
// Bounded actual manual-counter saber plus ordinary SYS-card integration.
#include "runtime_bridge.hpp"
#include "card_backend.hpp"
#include "cpu_state.h"
#include "production_host.hpp"
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#if defined(PSX_HAS_OVERLAY_DISPATCH) || defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Card runtime requires the pinned static native target
#endif
extern char** environ;
extern "C" {
void psx_mod_set_savestate_blocked(int);
void psx_mod_set_rewind_blocked(int);
int savestate_title_blocked(void);
int psx_rewind_title_blocked(void);
}
namespace {
namespace h=srw3::ordinary_saber_host_v3;
namespace e=srw3::ordinary_saber_endpoint_v3;
namespace p=srw3::ordinary_saber_producer_v3;
namespace b=srw3::profile_boot_posix;
namespace l=srw3::profile_session_production;
namespace c=srw3::production_card_bridge;
namespace cb=srw3::production_card_native;
h::Host host;
l::RngState expected_ring{};
bool selection_active=false;
std::uint64_t selected=0,started=0,producer_ready=0,discarded=0;
std::atomic_flag busy=ATOMIC_FLAG_INIT;
unsigned entropy_requests=0,guest_entries=0;
std::uint64_t saves=0,loads=0,cancels=0;
#ifdef SRW_SFC_CARD_RUNTIME_TEST
int injected_failure=-1;
#endif
[[noreturn]] void stop(const char* site,const char* reason) noexcept {
 std::fprintf(stderr,"SRW_SFC_CARD_RUNTIME rejected site=%s reason=%s; no fallback\n",site,reason);
 std::fflush(stderr);std::_Exit(86);
}
struct Scope {
 Scope() noexcept {if(busy.test_and_set(std::memory_order_acquire))stop("callback","concurrent-or-recursive");}
 ~Scope(){busy.clear(std::memory_order_release);}
};
const char* error_name(h::Error e) noexcept {
 switch(e){case h::Error::none:return "none";case h::Error::config:return "config";case h::Error::source:return "source";case h::Error::root:return "root";case h::Error::allocation:return "allocation";case h::Error::phase:return "phase";case h::Error::storage:return "storage";case h::Error::cache:return "cache";}return "unknown";
}
const char* storage_name(b::Error e) noexcept {
 switch(e){
 case b::Error::none:return "none";case b::Error::already_started:return "already-started";case b::Error::restart_required:return "restart-required";
 case b::Error::source:return "source";case b::Error::policy:return "policy";case b::Error::directory:return "directory";case b::Error::root_access:return "root-access";case b::Error::lock:return "root-lock";
 case b::Error::stale_pending:return "stale-pending";case b::Error::record_io:return "record-io";case b::Error::record_invalid:return "record-invalid";case b::Error::entropy:return "entropy";case b::Error::prepare:return "prepare";
 case b::Error::temporary:return "temporary";case b::Error::write:return "write";case b::Error::file_sync:return "file-sync";case b::Error::replace:return "replace";case b::Error::durability_uncertain:return "durability-uncertain";
 }return "unknown-storage";
}
void check(h::Status status,const char* site) noexcept {if(!status)stop(site,status.error==h::Error::storage?storage_name(status.storage.error):error_name(status.error));}
bool phase_notice(void*,b::Step step) noexcept {
 if(step==b::Step::entropy)++entropy_requests;
#ifdef SRW_SFC_CARD_RUNTIME_TEST
 if(static_cast<int>(step)==injected_failure)return false;
#endif
 return true;
}
#ifdef SRW_SFC_CARD_RUNTIME_TEST
bool synthetic_entropy(void*,std::uint16_t& seed) noexcept {seed=0x1234;return true;}
#endif
void audit(const char* event) noexcept {
 const auto& life=host.lifetime();
 std::fprintf(stderr,"SRW_SFC_CARD_RUNTIME outcome=%s boot=%u generation=%llu entropy_requests=%u guest_entries=%u publication=%llu completed=%llu\n",event,life.started()?1u:0u,static_cast<unsigned long long>(life.boot_generation()),entropy_requests,guest_entries,static_cast<unsigned long long>(life.publications()),static_cast<unsigned long long>(life.completed_battles()));
 std::fflush(stderr);
}
void unchanged() noexcept {
 if(!savestate_title_blocked()||!psx_rewind_title_blocked())stop("lifecycle","snapshot-blocks-lost");
 const auto& life=host.lifetime();auto* ep=host.endpoint();
 if(host.stage()!=h::Stage::ready||guest_entries!=1||!ep||life.progress_generation()!=1+loads||life.encounter_epoch()>1||life.publications()>life.encounter_epoch()||life.completed_battles()>life.publications()||!l::same_rng(expected_ring,life.rng()))stop("lifecycle","unexpected-state");
 if(life.phase()==l::Phase::battle){if(!ep->active()||life.encounter_epoch()!=1||life.completed_battles()!=0)stop("lifecycle","battle-lease");}
 else if((life.phase()!=l::Phase::idle&&life.phase()!=l::Phase::card)||ep->active()||life.completed_battles()!=life.encounter_epoch())stop("lifecycle","idle-lease");
}
void normal_exit() noexcept {Scope guard;unchanged();if(host.lifetime().phase()!=l::Phase::idle||host.cards()->active())stop("process-exit","operation-incomplete");audit("process-exit");}
void endpoint_check(e::Status s,const char* site)noexcept{
 if(s)return;
 if(s.error==e::Error::adapter&&s.adapter_status.error==e::adapter::Error::reader)stop(site,e::reader::error_name(s.adapter_status.reader_error));
 stop(site,e::error_name(s.error));
}
e::Memory memory()noexcept{return {cb::memory_bytes(),cb::memory_size()};}
void battle_backend(CPUState* cpu,const char* site)noexcept{
 const auto error=cb::validate_battle_backend(cpu);if(error!=cb::BackendError::none)stop(site,cb::error_name(error));
 endpoint_check(host.endpoint()->verify_static(memory()),site);
}
const char* receipt_error(p::Error error)noexcept{
 switch(error){case p::Error::none:return "none";case p::Error::source:return "source";case p::Error::memory:return "memory";case p::Error::frame:return "frame";case p::Error::sequence:return "sequence";case p::Error::lineage:return "lineage";case p::Error::result:return "result";case p::Error::exhausted:return "exhausted";case p::Error::receipt:return "receipt";}return "unknown-selection";
}
const char* discard_reason(p::DiscardReason reason)noexcept{
 switch(reason){
 case p::DiscardReason::none:return "unclassified";
 case p::DiscardReason::lifecycle_snapshot:return "lifecycle-snapshot";
 case p::DiscardReason::weapon_selection:return "weapon-selection";
 case p::DiscardReason::response_changed:return "response-changed";
 case p::DiscardReason::unexpected_path:return "unexpected-path";
 case p::DiscardReason::start_choice:return "start-choice";
 case p::DiscardReason::action_kind:return "action-kind";
 case p::DiscardReason::event_condition:return "event-condition";
 case p::DiscardReason::menu_cancel:return "menu-cancel";
 }return "unclassified";
}
void count_selection(const p::Notice& notice)noexcept{
 const char* event=nullptr;
 if(notice.event==p::Event::selected){++selected;event="selected";}
 if(notice.event==p::Event::start_pending){++started;event="start_pending";}
 if(notice.event==p::Event::producer_pending){++producer_ready;event="producer_pending";}
 if(notice.event==p::Event::discarded){selection_active=false;++discarded;event="discarded";}
 if(notice.event==p::Event::discarded&&discarded==1){std::fprintf(stderr,"SRW_SFC_SABER_SELECTION first_discard_reason=%s\n",discard_reason(notice.reason));std::fflush(stderr);}
 if(event){std::fprintf(stderr,"SRW_SFC_SABER_SELECTION outcome=%s selected=%llu start_pending=%llu producer_pending=%llu discarded=%llu\n",event,static_cast<unsigned long long>(selected),static_cast<unsigned long long>(started),static_cast<unsigned long long>(producer_ready),static_cast<unsigned long long>(discarded));std::fflush(stderr);}
}
bool selection_candidate(c::Memory m)noexcept{
 if(!m.bytes||m.size!=0x200000u)return true;
 const auto*q=m.bytes+0x13bf78;const auto operand=unsigned(q[0])|(unsigned(q[1])<<8)|(unsigned(q[2])<<16)|(unsigned(q[3])<<24);
 return operand==0x80011d8au;
}
void selection_dispatch(CPUState* cpu,bool pre,c::Memory m)noexcept{
 if(host.endpoint()->active()||host.cards()->active())return;
 if(!selection_active&&(!pre||!selection_candidate(m)))return;
 const auto backend=cb::validate_selection_backend(cpu);if(backend!=cb::BackendError::none)stop("selection-backend",cb::error_name(backend));
 p::Notice notice;const auto err=pre?host.endpoint()->before(memory(),cpu->gpr,p::before_pc,notice):host.endpoint()->after(memory(),cpu->gpr,p::after_pc,notice);
 if(err!=p::Error::none)stop("selection",receipt_error(err));
 if(pre&&selection_candidate(m))selection_active=true;
 count_selection(notice);
}
template<class F>int battle_call(CPUState* cpu,const char* site,F fn,int result=1)noexcept{
 Scope guard;unchanged();if(!host.cards()||host.cards()->active())stop(site,"card-lease");
 battle_backend(cpu,site);fn();unchanged();return result;
}
template<class F>int cleanup_call(CPUState* cpu,const char* site,F fn)noexcept{
 Scope guard;unchanged();if(!host.endpoint()->waiting())return 0;
 battle_backend(cpu,site);fn();unchanged();return 0;
}
bool card_candidate(c::Memory memory) noexcept {
 if(!memory.bytes||memory.size!=0x200000u)return true;
 const auto*p=memory.bytes+0x13bf78;const auto operand=std::uint32_t(p[0])|(std::uint32_t(p[1])<<8)|(std::uint32_t(p[2])<<16)|(std::uint32_t(p[3])<<24);
 return operand==0x80016db1u||operand==0x80010ff2u;
}
const char* card_error(c::Error error) noexcept {
 switch(error){case c::Error::none:return "none";case c::Error::source:return "source";case c::Error::memory:return "memory";case c::Error::frame:return "frame";case c::Error::sequence:return "sequence";case c::Error::lineage:return "lineage";case c::Error::lifetime:return "lifetime";case c::Error::unsupported:return "unsupported";case c::Error::cache:return "cache";case c::Error::exhausted:return "exhausted";}return "unknown-card";
}
void card_outcome(const char* event) noexcept {
 const auto& life=host.lifetime();
 std::fprintf(stderr,"SRW_SFC_CARD outcome=%s boot=%u publication=%llu completed=%llu save=%llu load=%llu cancel=%llu ring_unchanged=1\n",event,life.started()?1u:0u,static_cast<unsigned long long>(life.publications()),static_cast<unsigned long long>(life.completed_battles()),static_cast<unsigned long long>(saves),static_cast<unsigned long long>(loads),static_cast<unsigned long long>(cancels));std::fflush(stderr);
}
int card_dispatch(CPUState* cpu,bool pre) noexcept {
 Scope guard;unchanged();auto* bridge=host.cards();
 if(!bridge||!cpu)stop("card-dispatch","host-or-cpu");
 const c::Memory mem{cb::memory_bytes(),cb::memory_size()};
 if(bridge->active()||(pre&&card_candidate(mem))){const auto error=cb::validate_backend(cpu);if(error!=cb::BackendError::none)stop("card-backend",cb::error_name(error));}
 // Actual receipt only. Idle blank map cells and ordinary Wait/turn commands
 // are not a player-action capability and are not passed to the old v7 gate.
 if(!(pre&&card_candidate(mem)))selection_dispatch(cpu,pre,mem);
 const auto before=host.lifetime().rng();const auto boot=host.lifetime().boot_generation();const auto publications=host.lifetime().publications();
 c::Receipt receipt;const auto error=pre?bridge->before(mem,cpu->gpr,c::before_pc,receipt):bridge->after(mem,cpu->gpr,c::after_pc,receipt);
 if(error!=c::Error::none)stop("card-dispatch",card_error(error));
 if(receipt.event==c::Event::save_started||receipt.event==c::Event::load_started){check(host.invalidate_progress_caches(),"card-cache-begin");selection_active=false;}
 const auto& state=bridge->view();
 if(!pre&&!state.pending.active&&!state.cache_invalidated&&(receipt.event==c::Event::progress_replaced||state.save==c::Save::written))check(host.acknowledge_progress_caches(state.operation),"card-cache-ack");
 if(!l::same_rng(before,host.lifetime().rng())||boot!=host.lifetime().boot_generation()||publications!=host.lifetime().publications())stop("card-dispatch","ring-or-boot-changed");
 const char* event=nullptr;
 if(receipt.event==c::Event::save_completed){++saves;event="save_completed";}
 if(receipt.event==c::Event::load_completed){++loads;event="load_completed";}
 if(receipt.event==c::Event::load_cancelled){++cancels;event="load_cancelled";}
 unchanged();if(event)card_outcome(event);return 0;
}
}
extern "C" void srw_sfc_production_prepare_and_start(void) noexcept {
 Scope guard;
 if(host.stage()!=h::Stage::empty)stop("prepare","already-entered");
 try {
  h::Options options;unsigned mode_option=0,audit_option=0;
  for(char** entry=environ;entry&&*entry;++entry){
   const std::string text(*entry);const auto split=text.find('=');if(split==std::string::npos)stop("config","malformed-environment");
   auto key=text.substr(0,split),value=text.substr(split+1);
   if(key=="SRW_SFC_CARD_RUNTIME"){if(++mode_option!=1||value!="ordinary_sys_only_v1")stop("config","explicit-card-only-mode");continue;}
   if(key=="SRW_SFC_PROFILE_OUTCOME_AUDIT"){if(++audit_option!=1||value!="1")stop("config","outcome-option");}
   options.emplace_back(std::move(key),std::move(value));
  }
  if(mode_option!=1||audit_option!=1)stop("config","explicit-card-and-audit-required");
  h::Config config;if(h::parse_config(options,config)!=h::Error::none)stop("config","strict-config");
  check(host.prepare(config),"prepare");
  // All fallible setup, including normal-exit registration, precedes reserve.
  if(std::atexit(normal_exit)!=0)stop("prepare","exit-registration");
  psx_mod_set_savestate_blocked(1);psx_mod_set_rewind_blocked(1);
  if(!savestate_title_blocked()||!psx_rewind_title_blocked())stop("prepare","snapshot-blocks");
  b::Hooks hooks{nullptr,phase_notice,nullptr};
#ifdef SRW_SFC_CARD_RUNTIME_TEST
  hooks.entropy_word=synthetic_entropy;
#endif
  check(host.start(hooks),"start");
  expected_ring=host.lifetime().rng(); // fixed-size, no throw or allocation
  audit("boot");
 }catch(...){stop("prepare","allocation-or-unexpected-exception");}
}
extern "C" void srw_sfc_production_before_guest_reset(void) noexcept {
 Scope guard;check(host.enter_guest_boot(),"guest-entry");++guest_entries;unchanged();audit("guest-entry");
}
extern "C" void srw_sfc_profile_test_bootstrap(void) noexcept {stop("test-bootstrap","prototype-disabled");}
extern "C" void srw_sfc_rifle_restore_request(void) noexcept {stop("restore-request","snapshot-disabled");}
extern "C" void srw_sfc_rifle_restore_buffer_begin(void) noexcept {stop("restore-begin","snapshot-disabled");}
extern "C" void srw_sfc_rifle_restore_buffer_applied(const unsigned char*,std::size_t,CPUState*) noexcept {stop("restore-applied","snapshot-disabled");}
extern "C" void srw_sfc_rifle_restore_commit(CPUState*) noexcept {stop("restore-commit","snapshot-disabled");}
extern "C" void srw_sfc_rifle_restore_abort(void) noexcept {stop("restore-abort","snapshot-disabled");}
extern "C" void srw_sfc_rifle_reset(void) noexcept {stop("host-reset","snapshot-or-reboot-disabled");}
extern "C" int srw_sfc_rifle_admit(CPUState*cpu)noexcept{return battle_call(cpu,"admit",[&]{if(host.cards()->guard_battle_entry()!=c::Error::none)stop("admit","card-or-battle-lease");endpoint_check(host.endpoint()->admit(memory(),cpu->gpr),"admit");selection_active=false;audit("admitted");});}
extern "C" int srw_sfc_rifle_evasion(CPUState*cpu)noexcept{return battle_call(cpu,"evasion",[&]{endpoint_check(host.endpoint()->evasion(memory(),cpu->gpr),"evasion");cpu->gpr[2]=0;});}
extern "C" int srw_sfc_rifle_barrier(CPUState*cpu)noexcept{return battle_call(cpu,"barrier",[&]{endpoint_check(host.endpoint()->barrier(memory(),cpu->gpr),"barrier");cpu->gpr[2]=0;});}
extern "C" int srw_sfc_rifle_publish(CPUState*cpu)noexcept{return battle_call(cpu,"publish",[&]{
 auto* ep=host.endpoint();e::PendingPublication first;endpoint_check(ep->prepare_publication(memory(),cpu->gpr,first),"publication-prepare");
 psx_store_cycle_barrier();battle_backend(cpu,"publication-barrier");
 e::PendingPublication current;endpoint_check(ep->prepare_publication(memory(),cpu->gpr,current),"publication-reprepare");endpoint_check(ep->check_pending(current),"publication-current");
 const auto pub=current.publication();const auto mem=memory();
 if(pub.result_address<0x80000000u)stop("publication","address");
 const unsigned at=pub.result_address-0x80000000u;
 if(at>=mem.size||mem.size-at<2||pub.flags>0xffffu)stop("publication","geometry");
 cpu->write_half(pub.result_address,static_cast<unsigned short>(pub.flags));
 if((unsigned(mem.bytes[at])|(unsigned(mem.bytes[at+1])<<8))!=pub.flags)stop("publication","store-readback");
 cpu->gpr[18]=pub.damage;const auto before=host.lifetime().publications();endpoint_check(ep->accept_publication(current),"publication-accept");
 // Sole allowed host-ring transition. All other callbacks compare this value.
 if(host.lifetime().publications()!=before){if(before!=0||host.lifetime().publications()!=1)stop("publication","count");expected_ring=host.lifetime().rng();audit("publication");}
 });}
extern "C" int srw_sfc_rifle_producer_finish(CPUState*cpu,unsigned)noexcept{return battle_call(cpu,"producer-finish",[&]{if(!host.endpoint()->active()||host.lifetime().publications()!=1)stop("producer-finish","phase");},0);}
extern "C" int srw_sfc_rifle_commit_enter(CPUState*cpu)noexcept{return battle_call(cpu,"commit-enter",[&]{endpoint_check(host.endpoint()->commit_enter(memory(),cpu->gpr),"commit-enter");},0);}
extern "C" int srw_sfc_rifle_commit_finish(CPUState*cpu,unsigned ret)noexcept{return battle_call(cpu,"commit-finish",[&]{endpoint_check(host.endpoint()->commit_finish(memory(),cpu->gpr,ret),"commit-finish");},0);}
extern "C" int srw_sfc_rifle_original_decision(CPUState*,unsigned)noexcept{Scope guard;unchanged();return 0;}
extern "C" int srw_sfc_rifle_cleanup_scan_enter(CPUState*cpu)noexcept{return cleanup_call(cpu,"scan-enter",[&]{endpoint_check(host.endpoint()->scan_enter(memory(),cpu->gpr),"scan-enter");});}
extern "C" int srw_sfc_rifle_cleanup_scan_finish(CPUState*cpu,unsigned ret)noexcept{return cleanup_call(cpu,"scan-finish",[&]{endpoint_check(host.endpoint()->scan_finish(memory(),cpu->gpr,ret),"scan-finish");});}
extern "C" int srw_sfc_rifle_cleanup_pop_enter(CPUState*cpu)noexcept{return cleanup_call(cpu,"pop-enter",[&]{endpoint_check(host.endpoint()->pop_enter(memory(),cpu->gpr),"pop-enter");});}
extern "C" int srw_sfc_rifle_cleanup_pop_finish(CPUState*cpu,unsigned ret)noexcept{return cleanup_call(cpu,"pop-finish",[&]{endpoint_check(host.endpoint()->pop_finish(memory(),cpu->gpr,ret),"pop-finish");});}
extern "C" int srw_sfc_rifle_vm_decode_finish(CPUState*cpu)noexcept{return cleanup_call(cpu,"vm-decode",[&]{endpoint_check(host.endpoint()->vm_decoded(memory(),cpu->gpr),"vm-decode");if(!host.endpoint()->active())audit("completed");});}
#ifdef SRW_SFC_CARD_RUNTIME_TEST
extern "C" const e::Endpoint* srw_sfc_saber_test_endpoint()noexcept{return host.endpoint();}
extern "C" const l::Lifetime* srw_sfc_saber_test_lifetime()noexcept{return &host.lifetime();}
extern "C" void srw_sfc_card_test_failure(int step) noexcept {if(host.stage()!=h::Stage::empty)stop("test","late-injection");injected_failure=step;}
#endif

extern "C" int srw_sfc_card_before(CPUState* cpu) noexcept {return card_dispatch(cpu,true);}
extern "C" int srw_sfc_card_after(CPUState* cpu) noexcept {return card_dispatch(cpu,false);}

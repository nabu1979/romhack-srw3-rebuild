// Private prototype additions; no new license grant.
// Bounded ordinary-menu pending candidate plus SYS-card integration; no battle admission.
#include "runtime_bridge.hpp"
#include "card_backend.hpp"
#include "cpu_state.h"
#include "../sfc-production-host/production_host.hpp"
#include "../sfc-normal-attack-token-v7/action_token.hpp"
#include <fstream>
#include <memory>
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
namespace h=srw3::production_host;
namespace b=srw3::profile_boot_posix;
namespace l=srw3::profile_session_production;
namespace c=srw3::production_card_bridge;
namespace cb=srw3::production_card_native;
namespace a=srw3::normal_attack_token_v7;
h::Host host;
std::unique_ptr<a::Recognizer> action;
std::uint64_t action_created=0,action_weapon=0,action_confirm=0,action_discarded=0;
l::RngState initial_ring{};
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
 const auto& life=host.lifetime();
 if(host.stage()!=h::Stage::ready||guest_entries!=1||(life.phase()!=l::Phase::idle&&life.phase()!=l::Phase::card)||life.progress_generation()!=1+loads||life.encounter_epoch()!=0||life.publications()!=0||life.completed_battles()!=0||!l::same_rng(initial_ring,life.rng()))stop("lifecycle","unexpected-state");
}
void action_outcome(const char* event) noexcept {
 std::fprintf(stderr,"SRW_SFC_ACTION outcome=%s created=%llu weapon_pending=%llu confirm_pending=%llu discarded=%llu ring_unchanged=1 battle_capability=0\n",event,static_cast<unsigned long long>(action_created),static_cast<unsigned long long>(action_weapon),static_cast<unsigned long long>(action_confirm),static_cast<unsigned long long>(action_discarded));std::fflush(stderr);
}
void normal_exit() noexcept {Scope guard;unchanged();if(host.lifetime().phase()!=l::Phase::idle||host.cards()->active())stop("process-exit","card-operation-incomplete");action_outcome("process-exit");audit("process-exit");}
int notice(h::Hook hook) noexcept {
 Scope guard;
 if(host.route(hook)!=h::Route::nonowning_notification)stop("notification","not-ready");
 unchanged();return 0;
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
const char* action_error(a::Error error) noexcept {
 switch(error){case a::Error::none:return "none";case a::Error::source:return "source";case a::Error::memory:return "memory";case a::Error::frame:return "frame";case a::Error::sequence:return "sequence";case a::Error::lineage:return "lineage";case a::Error::result:return "result";case a::Error::exhausted:return "exhausted";case a::Error::move_record_origin:return "move-record-origin";case a::Error::move_record_destination:return "move-record-destination";case a::Error::move_record_eligibility:return "move-record-eligibility";case a::Error::move_record_planned:return "move-record-planned";case a::Error::move_record_next:return "move-record-next";case a::Error::move_record_tick:return "move-record-tick";case a::Error::move_record_cancel:return "move-record-cancel";case a::Error::move_record_cursor_refresh:return "move-record-cursor-refresh";case a::Error::move_record_viewport:return "move-record-viewport";case a::Error::move_record_control:return "move-record-control";case a::Error::move_record_post_mark:return "move-record-post-mark";case a::Error::move_mark_context:return "move-mark-context";case a::Error::move_begin:return "move-begin";case a::Error::move_return:return "move-return";case a::Error::move_destination:return "move-destination";case a::Error::move_sequence:return "move-sequence";case a::Error::move_identity:return "move-identity";case a::Error::move_geometry:return "move-geometry";case a::Error::move_record:return "move-record";case a::Error::move_occupancy:return "move-occupancy";case a::Error::move_path:return "move-path";case a::Error::move_result:return "move-result";case a::Error::move_energy:return "move-energy";case a::Error::move_logical:return "move-logical";case a::Error::move_kind:return "move-kind";case a::Error::move_completion:return "move-completion";}return "unknown-action";
}
bool action_candidate(c::Memory memory) noexcept {
 if(!memory.bytes||memory.size!=0x200000u)return true;
 const auto*p=memory.bytes+0x13bf78;const auto operand=std::uint32_t(p[0])|(std::uint32_t(p[1])<<8)|(std::uint32_t(p[2])<<16)|(std::uint32_t(p[3])<<24);
 return operand==0x80010d9fu;
}
void count_action(const a::Receipt& receipt,a::Stage old) noexcept {
 const char* event=nullptr;
 if(receipt.event==a::Event::created){++action_created;event="created";}
 if(action->view().stage==a::Stage::attack_selection_pending&&old==a::Stage::selecting){++action_weapon;event="weapon_pending";}
 if(receipt.event==a::Event::battle_confirmation_pending){++action_confirm;event="confirm_pending";}
 if(receipt.event==a::Event::discarded){++action_discarded;event="discarded";}
 unchanged();if(event)action_outcome(event);
}
void action_dispatch(CPUState* cpu,bool pre,c::Memory memory,bool card_active) noexcept {
 if(!action)stop("action-dispatch","not-prepared");
 const auto old=action->view().stage;
 if(card_active||(pre&&card_candidate(memory))){
  a::Receipt out;action->invalidate(a::Reason::card_operation,out);count_action(out,old);return;
 }
 if((pre&&(old!=a::Stage::idle||action_candidate(memory)))||(!pre&&action->view().pending.active)){
  const auto backend=cb::validate_action_backend(cpu);if(backend!=cb::BackendError::none)stop("action-backend",cb::error_name(backend));
  a::Receipt out;const a::Memory mem{memory.bytes,memory.size};
  const auto err=pre?action->before(mem,cpu->gpr,a::before_pc,out):action->after(mem,cpu->gpr,a::after_pc,out);
  if(err!=a::Error::none)stop("action-dispatch",action_error(err));
  count_action(out,old);
 }
}
int card_dispatch(CPUState* cpu,bool pre) noexcept {
 Scope guard;unchanged();auto* bridge=host.cards();
 if(!bridge||!cpu)stop("card-dispatch","host-or-cpu");
 const c::Memory memory{cb::memory_bytes(),cb::memory_size()};
 if(bridge->active()||(pre&&card_candidate(memory))){const auto error=cb::validate_backend(cpu);if(error!=cb::BackendError::none)stop("card-backend",cb::error_name(error));}
 action_dispatch(cpu,pre,memory,bridge->active());
 const auto before=host.lifetime().rng();const auto boot=host.lifetime().boot_generation();const auto publications=host.lifetime().publications();
 c::Receipt receipt;const auto error=pre?bridge->before(memory,cpu->gpr,c::before_pc,receipt):bridge->after(memory,cpu->gpr,c::after_pc,receipt);
 if(error!=c::Error::none)stop("card-dispatch",card_error(error));
 const auto& state=bridge->view();
 if(!pre&&!state.pending.active&&!state.cache_invalidated&&(receipt.event==c::Event::progress_replaced||state.save==c::Save::written))check(host.acknowledge_empty_caches(state.operation),"card-empty-cache-ack");
 if(!l::same_rng(before,host.lifetime().rng())||boot!=host.lifetime().boot_generation()||publications!=host.lifetime().publications())stop("card-dispatch","ring-or-boot-changed");
 // Completion count updates precede the global progress-generation invariant.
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
  h::Options options;unsigned mode_option=0,audit_option=0,action_option=0;std::string boot_path;
  for(char** entry=environ;entry&&*entry;++entry){
   const std::string text(*entry);const auto split=text.find('=');if(split==std::string::npos)stop("config","malformed-environment");
   auto key=text.substr(0,split),value=text.substr(split+1);
   if(key=="SRW_SFC_ACTION_RUNTIME"){if(++action_option!=1||value!="normal_menu_pending_v7")stop("config","explicit-action-pending-mode");continue;}
   if(key=="SRW_SFC_OWNED_BOOT")boot_path=value;
   if(key=="SRW_SFC_CARD_RUNTIME"){if(++mode_option!=1||value!="ordinary_sys_only_v1")stop("config","explicit-card-only-mode");continue;}
   if(key=="SRW_SFC_PROFILE_OUTCOME_AUDIT"){if(++audit_option!=1||value!="1")stop("config","outcome-option");}
   options.emplace_back(std::move(key),std::move(value));
  }
  if(mode_option!=1||audit_option!=1||action_option!=1)stop("config","explicit-card-and-audit-required");
  h::Config config;if(h::parse_config(options,config)!=h::Error::none)stop("config","strict-config");
  check(host.prepare(config),"prepare");
  // Bounded source read and all allocations precede durable seed reservation.
  std::ifstream input(boot_path,std::ios::binary|std::ios::ate);
  if(!input||input.tellg()!=1232896)stop("action-prepare","source-size");
  std::vector<std::uint8_t> boot(1232896);input.seekg(0);
  if(!input.read(reinterpret_cast<char*>(boot.data()),static_cast<std::streamsize>(boot.size()))||input.peek()!=std::ifstream::traits_type::eof()||input.bad())stop("action-prepare","source-read");
  a::Source source;if(a::authenticate(boot,source)!=a::Error::none)stop("action-prepare","source-identity");
  action=std::make_unique<a::Recognizer>(host.lifetime(),source);
  // All fallible setup, including normal-exit registration, precedes reserve.
  if(std::atexit(normal_exit)!=0)stop("prepare","exit-registration");
  psx_mod_set_savestate_blocked(1);psx_mod_set_rewind_blocked(1);
  if(!savestate_title_blocked()||!psx_rewind_title_blocked())stop("prepare","snapshot-blocks");
  b::Hooks hooks{nullptr,phase_notice,nullptr};
#ifdef SRW_SFC_CARD_RUNTIME_TEST
  hooks.entropy_word=synthetic_entropy;
#endif
  check(host.start(hooks),"start");
  initial_ring=host.lifetime().rng(); // fixed-size, no throw or allocation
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
extern "C" int srw_sfc_rifle_admit(CPUState*) noexcept {stop("admit","unsupported-battle");}
extern "C" int srw_sfc_rifle_evasion(CPUState*) noexcept {stop("evasion","unsupported-battle");}
extern "C" int srw_sfc_rifle_barrier(CPUState*) noexcept {stop("barrier","unsupported-battle");}
extern "C" int srw_sfc_rifle_publish(CPUState*) noexcept {stop("publish","unsupported-battle");}
extern "C" int srw_sfc_rifle_producer_finish(CPUState*,unsigned) noexcept {stop("producer-finish","unsupported-battle");}
extern "C" int srw_sfc_rifle_commit_enter(CPUState*) noexcept {stop("commit-enter","unsupported-battle");}
extern "C" int srw_sfc_rifle_commit_finish(CPUState*,unsigned) noexcept {stop("commit-finish","unsupported-battle");}
extern "C" int srw_sfc_rifle_original_decision(CPUState*,unsigned) noexcept {return notice(h::Hook::original_decision);}
extern "C" int srw_sfc_rifle_cleanup_scan_enter(CPUState*) noexcept {return notice(h::Hook::cleanup_scan_enter);}
extern "C" int srw_sfc_rifle_cleanup_scan_finish(CPUState*,unsigned) noexcept {return notice(h::Hook::cleanup_scan_finish);}
extern "C" int srw_sfc_rifle_cleanup_pop_enter(CPUState*) noexcept {return notice(h::Hook::cleanup_pop_enter);}
extern "C" int srw_sfc_rifle_cleanup_pop_finish(CPUState*,unsigned) noexcept {return notice(h::Hook::cleanup_pop_finish);}
extern "C" int srw_sfc_rifle_vm_decode_finish(CPUState*) noexcept {return notice(h::Hook::vm_decode_finish);}
#ifdef SRW_SFC_CARD_RUNTIME_TEST
extern "C" void srw_sfc_card_test_failure(int step) noexcept {if(host.stage()!=h::Stage::empty)stop("test","late-injection");injected_failure=step;}
#endif

extern "C" int srw_sfc_card_before(CPUState* cpu) noexcept {return card_dispatch(cpu,true);}
extern "C" int srw_sfc_card_after(CPUState* cpu) noexcept {return card_dispatch(cpu,false);}

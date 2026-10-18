// Private prototype additions; no new license grant.
// Bounded title-only integration of the candidate boot policy, not gameplay.
#include "runtime_bridge.hpp"
#include "../sfc-production-host/production_host.hpp"
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#if defined(PSX_HAS_OVERLAY_DISPATCH) || defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error Title probe requires the pinned static native target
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
h::Host host;
l::RngState initial_ring{};
std::atomic_flag busy=ATOMIC_FLAG_INIT;
unsigned entropy_requests=0,guest_entries=0;
#ifdef SRW_SFC_TITLE_PROBE_TEST
int injected_failure=-1;
#endif
[[noreturn]] void stop(const char* site,const char* reason) noexcept {
 std::fprintf(stderr,"SRW_SFC_TITLE_PROBE rejected site=%s reason=%s; no fallback\n",site,reason);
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
#ifdef SRW_SFC_TITLE_PROBE_TEST
 if(static_cast<int>(step)==injected_failure)return false;
#endif
 return true;
}
#ifdef SRW_SFC_TITLE_PROBE_TEST
bool synthetic_entropy(void*,std::uint16_t& seed) noexcept {seed=0x1234;return true;}
#endif
void audit(const char* event) noexcept {
 const auto& life=host.lifetime();
 std::fprintf(stderr,"SRW_SFC_TITLE_PROBE outcome=%s boot=%u generation=%llu entropy_requests=%u guest_entries=%u publication=%llu completed=%llu\n",event,life.started()?1u:0u,static_cast<unsigned long long>(life.boot_generation()),entropy_requests,guest_entries,static_cast<unsigned long long>(life.publications()),static_cast<unsigned long long>(life.completed_battles()));
 std::fflush(stderr);
}
void unchanged() noexcept {
 if(!savestate_title_blocked()||!psx_rewind_title_blocked())stop("lifecycle","snapshot-blocks-lost");
 const auto& life=host.lifetime();
 if(host.stage()!=h::Stage::ready||guest_entries!=1||life.phase()!=l::Phase::idle||life.progress_generation()!=1||life.encounter_epoch()!=0||life.operation_serial()!=0||life.publications()!=0||life.completed_battles()!=0||!l::same_rng(initial_ring,life.rng()))stop("lifecycle","unexpected-state");
}
void normal_exit() noexcept {Scope guard;unchanged();audit("process-exit");}
int notice(h::Hook hook) noexcept {
 Scope guard;
 if(host.route(hook)!=h::Route::nonowning_notification)stop("notification","not-ready");
 unchanged();return 0;
}
}
extern "C" void srw_sfc_production_prepare_and_start(void) noexcept {
 Scope guard;
 if(host.stage()!=h::Stage::empty)stop("prepare","already-entered");
 try {
  h::Options options;unsigned title=0,audit_option=0;
  for(char** entry=environ;entry&&*entry;++entry){
   const std::string text(*entry);const auto split=text.find('=');if(split==std::string::npos)stop("config","malformed-environment");
   auto key=text.substr(0,split),value=text.substr(split+1);
   if(key=="SRW_SFC_TITLE_PROBE"){if(++title!=1||value!="title_exit_only_v1")stop("config","explicit-title-only-mode");continue;}
   if(key=="SRW_SFC_PROFILE_OUTCOME_AUDIT"){if(++audit_option!=1||value!="1")stop("config","outcome-option");}
   options.emplace_back(std::move(key),std::move(value));
  }
  if(title!=1||audit_option!=1)stop("config","explicit-title-and-audit-required");
  h::Config config;if(h::parse_config(options,config)!=h::Error::none)stop("config","strict-config");
  check(host.prepare(config),"prepare");
  // All fallible setup, including normal-exit registration, precedes reserve.
  if(std::atexit(normal_exit)!=0)stop("prepare","exit-registration");
  psx_mod_set_savestate_blocked(1);psx_mod_set_rewind_blocked(1);
  if(!savestate_title_blocked()||!psx_rewind_title_blocked())stop("prepare","snapshot-blocks");
  b::Hooks hooks{nullptr,phase_notice,nullptr};
#ifdef SRW_SFC_TITLE_PROBE_TEST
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
#ifdef SRW_SFC_TITLE_PROBE_TEST
extern "C" void srw_sfc_title_test_failure(int step) noexcept {if(host.stage()!=h::Stage::empty)stop("test","late-injection");injected_failure=step;}
#endif

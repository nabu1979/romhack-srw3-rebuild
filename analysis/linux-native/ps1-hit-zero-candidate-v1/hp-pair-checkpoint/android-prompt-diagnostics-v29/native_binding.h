#ifndef SRW_PS1_MAP_PRESENTATION_BINDING_V1_H
#define SRW_PS1_MAP_PRESENTATION_BINDING_V1_H
#include "native_input.h"
#include "withdrawal_receipt.h"
#include "no_animation.h"
#include <array>
#include <cstddef>
#include <cstdint>
namespace srw3::native_binding {
using Memory=ps1_input::Memory;
// Proofs supplied only by the fixed-source runtime owner. All default false.
enum class Failure {
 none, source_wait, source_epoch, source_environment, source_fixed_code,
 source_sticky, source_dirty_range, source_native_range, source_bios_variant,
 source_small_script, source_small_table, source_current_script, source_stack_script, source_dynamic_script,
 source_unspecified, frame_invalid, epoch_invalid, counter_exhausted,
 packet_sequence, vm_gp, dispatch_unpaired, dispatch_frame, dispatch_stack,
 dispatch_interactive, calc_admission, machine_dispatch, return_frame,
 return_stack, return_base_depth, return_base_prefix, return_push_depth,
 return_push_slot, return_value, return_e8_target, return_pop_depth,
 return_pop_operand, return_pop_clear, return_e7_resume, return_preserved_prefix,
 return_depth, shared_scope_dispatch, shared_scope_return, machine_return, commit_frame, event_unknown, branch_view,
 branch_decision, exit_receipt, exit_watch_context, reentrant, root_reset, timeline_change
};
const char* failure_name(Failure) noexcept;
enum class LiveScript { not_checked, pinned, external, invalid };
// fixed_scripts authenticates the small immutable prompt/battle anchor. Live
// prelude provenance is reported separately and is never upgraded to pinned.
struct Proof {
 bool native{}, fixed_scripts{}, fixed_tables{}, serialized{};
 Failure failure{}; LiveScript live{}; // unchanged aggregate, including opaque ancestors
 // Individual provenance facts. Ignoring a caller body is not pinning it.
 bool components{}; LiveScript current{};
 unsigned return_count{}; std::array<LiveScript,32> returns{};
};
struct Frame { const std::uint32_t* g{}; Memory memory{}; std::uint64_t epoch{}; Proof proof{}; };
enum Counter { note, packet_valid, packet_invalid, source_reject, sequence_reject,
 input_accept, confirmed, calculation, branch_accept, commit_complete, completed,
 cancelled, timeline_change, counter_count };
using Counters=std::array<std::uint64_t,counter_count>;
struct PublishedCalculation {
 bool valid{};
 const unsigned char* memory_owner{};
 std::uint64_t epoch{},root{},token{},confirmed{},calculation{},occurrence{};
 native_no_animation::Publication publication{};
};
class Binding {
public:
 bool presentation_ready(const Frame&) noexcept;
 CompletedWithdrawal completed_withdrawal(Memory) const noexcept;
 // Caller supplies the current frame proof from Sources inspection of this RAM.
 // A stale/fabricated proof is not authorization; this method never syncs state.
 PublishedCalculation published_calculation(const Frame&) const noexcept;
 void note(const Frame&,std::uint32_t event,std::uint32_t a,std::uint32_t b) noexcept;
 bool confirm(const Frame&,std::uint32_t synthetic,bool player) noexcept;
 bool branch(const Frame&, bool override_animation=true) noexcept;
 void cancel(Failure reason=Failure::none) noexcept;
 Failure token_failure() const noexcept { return token_failure_; }
 const Counters& counters() const noexcept { return counts_; }
 ps1_input::Snapshot input_status() const noexcept { return input_.snapshot(); }
 native_no_animation::Status branch_status() const noexcept { return branch_.status(); }
private:
 struct Decode { bool active{},open{},header{},valid{},word{}; std::uint32_t sp{},ra{},port{},next{},raw{},status{},id{}; } decode_;
 struct Call { bool valid{}; std::uint64_t occurrence{}; std::uint32_t sp{},opcode{},operand{},sub{},target{},depth{},wide_sub{},indirect_target{},subhandler{}; std::array<std::uint32_t,32> stack{}; std::array<std::uint32_t,9> saved{}; } call_;
 bool sync(const Frame&) noexcept;
 bool passive_animation() const noexcept;
 LiveScript active_scripts(const Frame&) const noexcept;
 void fail(Counter,Failure) noexcept;
 void diagnose_shared_rejection(const Frame&,const char* site) noexcept;
 // Observation only: never used by any admission or state transition.
 struct PromptObservation {
  bool valid{},forwarded{}; std::uint64_t epoch{},root{},occurrence{},exit_occurrence{};
  unsigned phase{},profile{},live{},current{},active{},full{},operand{},opcode{},sub{},target{},depth{},menu{},menu10{},menu11{},busy{};
  std::array<std::uint32_t,6> prefix{};
  unsigned player_fail{},enemy_fail{};
 } last_prompt_observation_{};
 bool diagnostic_square_{};
 PromptObservation observe_prompt(const Frame&,std::uint32_t target) const noexcept;
 void diagnose_prompt_dispatch(const Frame&,std::uint32_t target) noexcept;
 void diagnose_prompt_square(const Frame&,bool accepted,bool player) noexcept;

 std::array<std::uint64_t,3> diagnosed_shared_token_{};
 void cancel_observation(Failure,bool preserve_terminal) noexcept;
 void record_failure(Failure) noexcept;
 void bump(Counter) noexcept;
 bool increment(std::uint64_t&) noexcept;
 ps1_input::View input_view(const Frame&,std::uint32_t) const noexcept;
 native_no_animation::View branch_view(const Frame&,std::uint32_t,bool&) const noexcept;
 Failure stack_failure(const Frame&,unsigned floor,bool returning) const noexcept;
 bool stack_owned(const Frame& f,unsigned floor,bool returning) const noexcept { return stack_failure(f,floor,returning)==Failure::none; }
 struct B9Addresses { std::uint32_t operand,a_return,b_return,join; };
 struct B9Lease {
  const unsigned char* memory{};
  std::uint32_t operand{};
  std::array<unsigned char,8> bytes{};
  std::array<std::uint32_t,8> prefix{};
  std::uint64_t epoch{},root{},token{},occurrence{},confirmed{},calculation{};
  bool sealed{};
 } b9_lease_{};
 B9Addresses b9_context() const noexcept;
 bool b9_base_known() const noexcept;
 bool b9_capture(const Frame&) noexcept;
 bool b9_lease_valid(Memory) const noexcept;
 bool b9_push(const Frame&) const noexcept;
 bool b9_dialogue(const Frame&) const noexcept;
 bool b9_active_{},b9_seen_{},b9_replay_pending_{},b9_second_{},b9_join_pending_{}; // exact callback lease, not generic depth permission
 bool battle_e8() const noexcept;
 bool shared_e8() const noexcept;
 bool shared_external(const Frame&) const noexcept;
 bool shared_dispatch(const Frame&) noexcept;
 bool shared_return(const Frame&) const noexcept;
 void shared_returned() noexcept;
 bool battle_e7() const noexcept;
 void returned_stack() noexcept;
 bool begin_branch(const Frame&) noexcept;
 bool tracked() const noexcept; // action owner only
 bool has_token() const noexcept;
 bool exit_owned(const Frame&) const noexcept;
 ps1_input::Adapter input_;
 native_no_animation::Machine branch_;
 ps1_input::Token token_{};
 std::uint64_t epoch_{},root_{1},generation_{},occurrence_{};
 bool disabled_{},pending_{},started_{},exit_watch_{};
 // Only frames created by the exact pending battle E8/FFF5 push.
 std::array<bool,32> e8_frames_{};
 enum class Shared { none, opening, enter, select, push, dynamic, restore, flag, pop, done };
 Shared shared_{Shared::none};
 Counters counts_{};
 bool failure_armed_{}; Failure token_failure_{};
};
}
#endif

// New private-authored reconstruction. No new license grant.
#include "script_owner.hpp"
#include <cstring>
#include <limits>

namespace srw::semantic_skip {
namespace {
constexpr std::array<std::size_t, 2> capacities{{kFirstCapacity, kSecondCapacity}};
bool all(const InstallProof& p) noexcept {
  return p.evaluated_visual_lease && p.current_entry && p.source_identity &&
      p.permitted_finite_tape && p.task_writer_closure && p.resource_ownership &&
      p.serialized_callbacks && p.ordinary_store_path;
}
bool all(const PhaseProof& p) noexcept {
  return p.exact_retirement_seam && p.original_vm_prefix && p.no_live_vm_references &&
      p.no_live_or_pending_tasks && p.quiet_producers && p.ordinary_store_path &&
      p.retained_control_flow;
}
bool all(const TerminalProof& p) noexcept {
  return p.original_cleanup_finished && p.original_result_commit_finished &&
      p.output_release_boundary_verified && p.no_new_producers && p.serialized_owner;
}
bool all(const RearmProof& p) noexcept {
  return p.previous_output_lease_ended && p.new_prompt_qualified && p.fresh_square_request &&
      p.original_result_owner && p.serialized_owner;
}
bool valid_memory(const Memory& m) noexcept {
  if (!m.context || !m.read || !m.write || m.base != 0x80000000u || m.size != 0x200000u)
    return false;
  for (std::size_t i = 0; i < 2; ++i)
    if (kOwnedAddresses[i] < m.base || capacities[i] > m.size ||
        kOwnedAddresses[i] - m.base > m.size - capacities[i]) return false;
  return true;
}
}
Result Owner::fail(Reject why) noexcept {
  state_ = State::failed;
  terminal_ = false;
  return {Outcome::failed, Disposition::stop_dispatch, why};
}
Result Owner::refuse(Reject why) const noexcept {
  return {Outcome::refused, Disposition::continue_original, why};
}
void Owner::clear_images() noexcept {
  for (auto& a : original_) a.fill(0);
  for (auto& a : replacement_) a.fill(0);
  memory_ = {};
  token_ = {};
  terminal_ = false;
}
bool Owner::compatible(const Memory& m) const noexcept {
  return valid_memory(m) && m.context == memory_.context && m.base == memory_.base &&
      m.size == memory_.size && m.read == memory_.read && m.write == memory_.write;
}
bool Owner::equal_images(const std::array<Image, 2>& a,
                         const std::array<Image, 2>& b) noexcept {
  return std::memcmp(a[0].data(), b[0].data(), capacities[0]) == 0 &&
      std::memcmp(a[1].data(), b[1].data(), capacities[1]) == 0;
}
bool Owner::read_images(const Memory& m, std::array<Image, 2>& images) noexcept {
  const std::array<ReadSpan, 2> spans{{
      {kOwnedAddresses[0], images[0].data(), capacities[0]},
      {kOwnedAddresses[1], images[1].data(), capacities[1]}}};
  return m.read(m.context, spans);
}
bool Owner::write_images(const Memory& m, const std::array<Image, 2>& images) noexcept {
  const std::array<WriteSpan, 2> spans{{
      {kOwnedAddresses[0], images[0].data(), capacities[0]},
      {kOwnedAddresses[1], images[1].data(), capacities[1]}}};
  return m.write(m.context, spans);
}
Result Owner::install(const InstallRequest& r, const Memory& supplied_memory) noexcept {
  const Memory m = supplied_memory;
  const Token requested = r.token;
  if (busy_) return fail(Reject::reentry);
  if (state_ == State::failed) return fail(Reject::state);
  if (state_ == State::installed) {
    if (requested == token_) return {Outcome::already_installed, Disposition::continue_owned, Reject::none};
    return fail(Reject::token);
  }
  if (state_ == State::completed)
    return {Outcome::already_restored, Disposition::continue_restored, Reject::state};
  if (!timeline_ || requested.timeline != timeline_) return refuse(Reject::timeline);
  if (requested.battle && requested.battle <= retired_battle_) return fail(Reject::token);
  if (!requested.battle ||
      (armed_battle_ && requested.battle != armed_battle_)) return refuse(Reject::token);
  if (!all(r.proof)) return refuse(Reject::proof);
  if (r.addresses != kOwnedAddresses) return refuse(Reject::shape);
  for (std::size_t i = 0; i < 2; ++i)
    if (!r.original[i].bytes || !r.replacement[i].bytes ||
        r.original[i].size != capacities[i] || r.replacement[i].size != capacities[i])
      return refuse(Reject::shape);
  if (!valid_memory(m)) return refuse(Reject::memory);
  // Copy caller images before invoking any callback. The caller cannot alter a
  // saved backup/replacement by changing a borrowed buffer during a callback.
  for (std::size_t i = 0; i < 2; ++i) {
    std::memcpy(original_[i].data(), r.original[i].bytes, capacities[i]);
    std::memcpy(replacement_[i].data(), r.replacement[i].bytes, capacities[i]);
  }
  busy_ = true;
  std::array<Image, 2> observed{};
  const bool read_ok = read_images(m, observed);
  if (state_ == State::failed) { busy_ = false; return fail(Reject::reentry); }
  if (!read_ok || !equal_images(observed, original_)) {
    clear_images(); busy_ = false;
    return refuse(read_ok ? Reject::original_bytes : Reject::read);
  }
  memory_ = m; token_ = requested; terminal_ = false;
  // This transition MUST precede even the first potentially partial store.
  state_ = State::installed;
  const bool wrote = write_images(m, replacement_);
  if (state_ == State::failed) { busy_ = false; return fail(Reject::reentry); }
  if (!wrote) { busy_ = false; return fail(Reject::write); }
  const bool verified = read_images(m, observed);
  busy_ = false;
  if (state_ == State::failed) return fail(Reject::reentry);
  if (!verified || !equal_images(observed, replacement_)) return fail(Reject::readback);
  return {Outcome::installed, Disposition::continue_owned, Reject::none};
}
Result Owner::phase(Token t, const PhaseProof& p, const Memory& supplied_memory) noexcept {
  const Memory m = supplied_memory;
  if (busy_) return fail(Reject::reentry);
  if (state_ == State::failed) return fail(Reject::state);
  if (state_ == State::empty && t.timeline == timeline_ && t.battle &&
      t.battle <= retired_battle_) return fail(Reject::token);
  if (state_ == State::empty) return refuse(Reject::state);
  if (t != token_) return fail(Reject::token);
  if (state_ == State::completed)
    return {Outcome::already_restored, Disposition::continue_restored, Reject::none};
  if (!all(p)) return fail(Reject::proof);
  if (!compatible(m)) return fail(Reject::memory);
  busy_ = true;
  std::array<Image, 2> observed{};
  const bool read_ok = read_images(m, observed);
  if (state_ == State::failed) { busy_ = false; return fail(Reject::reentry); }
  if (!read_ok || !equal_images(observed, replacement_)) {
    busy_ = false; return fail(read_ok ? Reject::owned_bytes : Reject::read);
  }
  const bool wrote = write_images(m, original_);
  if (state_ == State::failed) { busy_ = false; return fail(Reject::reentry); }
  if (!wrote) { busy_ = false; return fail(Reject::write); }
  const bool verified = read_images(m, observed);
  busy_ = false;
  if (state_ == State::failed) return fail(Reject::reentry);
  if (!verified || !equal_images(observed, original_)) return fail(Reject::readback);
  state_ = State::completed;
  return {Outcome::restored, Disposition::continue_restored, Reject::none};
}
Result Owner::finish_battle(Token t, const TerminalProof& p, const Memory& supplied_memory) noexcept {
  const Memory m = supplied_memory;
  if (busy_) return fail(Reject::reentry);
  if (state_ == State::empty && t.timeline == timeline_ && t.battle &&
      t.battle <= retired_battle_) return fail(Reject::token);
  if (state_ == State::empty) return refuse(Reject::state);
  if (state_ != State::completed) return fail(Reject::state);
  if (t != token_) return fail(Reject::token);
  if (!all(p)) return fail(Reject::proof);
  if (!compatible(m)) return fail(Reject::memory);
  busy_ = true;
  std::array<Image, 2> observed{};
  const bool verified = read_images(m, observed);
  busy_ = false;
  if (state_ == State::failed) return fail(Reject::reentry);
  if (!verified || !equal_images(observed, original_)) return fail(Reject::readback);
  terminal_ = true;
  return {Outcome::terminal, Disposition::continue_restored, Reject::none};
}
Result Owner::rearm(Token next, const RearmProof& p) noexcept {
  if (busy_) return fail(Reject::reentry);
  if (state_ == State::failed || state_ == State::installed) return fail(Reject::state);
  if (state_ != State::completed || !terminal_)
    return {Outcome::refused, Disposition::continue_restored, Reject::not_released};
  if (next.timeline != timeline_ || !next.battle || next.battle <= token_.battle)
    return {Outcome::refused, Disposition::continue_restored, Reject::token};
  if (!all(p)) return {Outcome::refused, Disposition::continue_restored, Reject::proof};
  retired_battle_ = token_.battle; armed_battle_ = next.battle;
  clear_images(); state_ = State::empty;
  return {Outcome::rearmed, Disposition::continue_original, Reject::none};
}
Result Owner::change_timeline(std::uint64_t next) noexcept {
  if (busy_) return fail(Reject::reentry);
  if (!next || next < timeline_) return fail(Reject::timeline);
  if (next == timeline_) {
    if (state_ == State::failed) return fail(Reject::state);
    return {Outcome::unchanged, state_ == State::installed ? Disposition::continue_owned :
        state_ == State::completed ? Disposition::continue_restored : Disposition::continue_original,
        Reject::none};
  }
  clear_images(); retired_battle_ = 0; armed_battle_ = 0;
  timeline_ = next; state_ = State::empty;
  return {Outcome::timeline_changed, Disposition::continue_original, Reject::none};
}
}

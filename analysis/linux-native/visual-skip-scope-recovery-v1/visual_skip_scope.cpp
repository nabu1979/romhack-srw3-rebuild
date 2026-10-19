#include "visual_skip_scope.h"

namespace srw3::visual_skip {
namespace {
constexpr auto maximum = std::numeric_limits<std::uint64_t>::max();
constexpr bool usable(std::uint64_t value) noexcept { return value && value != maximum; }
constexpr bool aligned_nonzero(std::uint32_t value) noexcept {
    return value && (value & 3u) == 0;
}
}
bool supported(const Capability& c) noexcept {
    return c.renderer == Renderer::software_sdl2 && c.aspect_4_3 && c.input_supported &&
        !c.render_thread && !c.present_thread && !c.frame_generation && !c.xr &&
        !c.netplay && !c.replay && !c.headless && !c.other_fast_forward && !c.other_hard_mute;
}
Result Coordinator::exhaust() noexcept {
    phase_ = Phase::disabled;
    armed_ = false;
    lease_ = {};
    commit_ = {};
    return Result::exhausted;
}
Result Coordinator::restore(std::uint64_t epoch) noexcept {
    if (phase_ == Phase::disabled) return Result::exhausted;
    if (!usable(epoch)) return exhaust();
    if (epoch <= epoch_) {
        // A purported restore may never preserve a pending/active old scope.
        (void)exhaust();
        return Result::stale_context;
    }
    epoch_ = epoch;
    context_ = {epoch, 0, 0};
    lease_ = {};
    commit_ = {};
    serial_ = generation_ = 0;
    armed_ = consumed_ = false;
    phase_ = Phase::idle;
    return Result::ok;
}
Result Coordinator::open_prompt(Context context) noexcept {
    if (phase_ == Phase::disabled) return Result::exhausted;
    if (context.epoch != epoch_ || !usable(epoch_) || !context.battle || !context.prompt)
        return Result::invalid_context;
    if (context.battle == maximum || context.prompt == maximum) return exhaust();
    if (suppress_outputs() || phase_ == Phase::requested) return Result::wrong_phase;
    if (context.battle < context_.battle ||
        (context.battle == context_.battle &&
         (context.prompt <= context_.prompt || consumed_))) return Result::stale_context;
    if (context.battle != context_.battle) consumed_ = false;
    context_ = context;
    lease_ = {};
    commit_ = {};
    armed_ = false;
    // generation_ is deliberately retained across prompts in this timeline.
    phase_ = Phase::prompt;
    return Result::ok;
}
Result Coordinator::sample(const Sample& s) noexcept {
    if (phase_ == Phase::disabled) return Result::exhausted;
    if (s.context != context_) return Result::invalid_context;
    if (phase_ != Phase::prompt || consumed_) return Result::wrong_phase;
    if (s.raw_generation == maximum || s.mapped_generation == maximum) return exhaust();
    const auto old_generation = generation_;
    // Even an invalid packet raises the floor. It cannot be repaired and replayed.
    if (s.raw_generation > generation_) generation_ = s.raw_generation;
    if (s.mapped_generation > generation_) generation_ = s.mapped_generation;
    if (!s.raw_generation || s.raw_generation != s.mapped_generation ||
        s.raw_generation <= old_generation) {
        armed_ = false;
        return Result::invalid_generation;
    }
    if (!s.packet_valid || !s.identity_mapping || !s.eligible || s.synthetic ||
        s.raw_active_low > released_buttons || s.mapped_active_low > released_buttons ||
        s.raw_active_low != s.mapped_active_low) {
        armed_ = false;
        return Result::invalid_sample;
    }
    if (s.raw_active_low == released_buttons) {
        armed_ = true;
        return Result::ok;
    }
    const bool request = armed_ && s.raw_active_low == square_only_buttons;
    armed_ = false;
    if (!request) return Result::invalid_sample;
    const auto serial = next_counter(serial_);
    if (!usable(serial)) return exhaust();
    serial_ = serial;
    lease_ = {context_, serial_};
    phase_ = Phase::requested;
    return Result::request_created;
}
Lease Coordinator::pending_lease() const noexcept {
    return phase_ == Phase::requested ? lease_ : Lease{};
}
Result Coordinator::can_begin(Lease lease, const Capability& cap, bool same_battle,
                              bool original_admission) const noexcept {
    if (phase_ == Phase::disabled) return Result::exhausted;
    if (phase_ != Phase::requested || consumed_) return Result::wrong_phase;
    if (!usable(lease.serial) || lease != lease_) return Result::invalid_lease;
    if (!supported(cap)) return Result::unsupported_capability;
    if (!same_battle || !original_admission) return Result::invalid_proof;
    return Result::ok;
}
Result Coordinator::begin(Lease lease, const Capability& cap, BeginProof proof) noexcept {
    const auto preflight = can_begin(lease, cap, proof.same_battle, proof.original_admission);
    if (preflight != Result::ok) return preflight;
    if (!proof.host_accepted) return Result::host_refused;
    consumed_ = true;
    phase_ = Phase::active;
    return Result::ok;
}
Result Coordinator::bad_owned_proof() noexcept {
    phase_ = Phase::cancelled;
    armed_ = false;
    lease_ = {};
    commit_ = {};
    // consumed_ deliberately survives: cancellation does not free this battle.
    return Result::invalid_proof;
}
Result Coordinator::commit_enter(Lease lease, CommitProof proof) noexcept {
    if (phase_ == Phase::disabled) return Result::exhausted;
    if (!lease.serial || lease != lease_) return Result::invalid_lease;
    if (phase_ != Phase::active) {
        if (phase_ == Phase::committing) return bad_owned_proof();
        return Result::wrong_phase;
    }
    if (proof.occurrence == maximum) return exhaust();
    if (!proof.verified || !usable(proof.occurrence) ||
        !aligned_nonzero(proof.sp) || !aligned_nonzero(proof.ra)) return bad_owned_proof();
    commit_ = proof;
    phase_ = Phase::committing;
    return Result::ok;
}
Result Coordinator::normal_tail(Lease lease, TailProof proof) noexcept {
    if (phase_ == Phase::disabled) return Result::exhausted;
    if (!lease.serial || lease != lease_) return Result::invalid_lease;
    if (phase_ != Phase::committing) {
        if (phase_ == Phase::active) return bad_owned_proof();
        return Result::wrong_phase;
    }
    if (!proof.restored_registers || !proof.normal_return ||
        proof.occurrence != commit_.occurrence || proof.sp != commit_.sp ||
        proof.ra != commit_.ra || proof.return_value != original_normal_return)
        return bad_owned_proof();
    phase_ = Phase::completed;
    lease_ = {};
    commit_ = {};
    return Result::ok;
}
Result Coordinator::cancel(Context context) noexcept {
    if (phase_ == Phase::disabled) return Result::exhausted;
    if (context != context_ || !usable(epoch_)) return Result::invalid_context;
    if (phase_ != Phase::completed) phase_ = Phase::cancelled;
    armed_ = false;
    lease_ = {};
    commit_ = {};
    return Result::ok;
}
bool Coordinator::suppress_outputs() const noexcept {
    return phase_ == Phase::active || phase_ == Phase::committing;
}
Snapshot Coordinator::snapshot() const noexcept {
    return {phase_, context_, lease_, generation_, armed_, consumed_};
}
} // namespace srw3::visual_skip

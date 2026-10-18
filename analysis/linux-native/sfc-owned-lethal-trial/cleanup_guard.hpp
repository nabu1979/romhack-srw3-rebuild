#pragma once
#include "trial_model.hpp"

// Host-side, read-only boundary checks. No guest writes, callbacks, dispatcher
// calls, logging, runtime installation or automatic completion occurs here.
namespace srw3::sfc_owned_lethal_trial::cleanup {
struct Memory { const std::uint8_t* bytes=nullptr; std::uint32_t size=0; };
enum class Error { none, memory, phase, token, contract, unsupported, frame,
                   script, identity, removal_set, endpoint };
enum class Phase { absent, captured, armed, scanning, scanned, popping, popped,
                   resumed, outer_popping, outer_popped, complete };
// Receipt made only from a completed, token-bound enemy-removal guard.
// Carries the prior roots/identity and retained owned RNG into ONE explicitly
// opted-in later reference encounter. It is never a fabricated alive witness.
struct RetiredEnemy {
    bool present=false;
    Token token{};
    Binding binding{};
    resolution::RngState after_rng{};
    std::array<std::uint32_t,3> roots{};
    std::uint32_t unit=0,robot=0,pilot=0;
};
struct State {
    Phase phase=Phase::absent;
    Token token{};
    Binding binding{};
    // Independent admission seal: a later self-consistent replacement of the
    // owner's input/contract must not redefine this cleanup transaction.
    lethal::Contract admitted_contract{};
    resolution::RngState admission_rng{};
    std::array<std::uint32_t,3> roots{};
    std::array<std::uint32_t,2> units{}, robots{}, pilots{};
    std::array<std::uint32_t,2> admitted_hp{}, finished_hp{};
    lethal::ResultRecords committed_records{};
    std::array<std::uint32_t,6> vm_stack{};
    std::uint32_t outer_sp=0;
    bool enemy_death=false, first_decode_seen=false;
    RetiredEnemy retired{};
};
// Capture after the trial model has accepted its owned/reference token.
// The dedicated adapter must separately pin code/backend and raw eligibility.
Error capture(Memory, const std::uint32_t* gpr, const sfc_owned_lethal_trial::State&, State&,
              const RetiredEnemy* prior=nullptr) noexcept;
// Pure host receipt construction after complete_cleanup succeeds. No RAM read
// or change to the completed model/guard. Rejects reused or incomplete receipts.
Error retain_removed_enemy(const sfc_owned_lethal_trial::State& completed,
                           const State& finished,RetiredEnemy& output) noexcept;
// Called only after the original commit tail and successful model commit_finish.
// Allied first-kill and reference death are unsupported. The bridge must reject
// reference kill bits at commit entry, before allowing the original commit.
Error arm(Memory, const std::uint32_t* gpr, std::uint32_t latched_return,
          const sfc_owned_lethal_trial::State&, State&) noexcept;
// Original8008C2D8 entry and its unique8008C3C8 normal return after delay/flush.
Error scan_enter(Memory, const std::uint32_t* gpr, const sfc_owned_lethal_trial::State&, State&) noexcept;
Error scan_finish(Memory, const std::uint32_t* gpr, std::uint32_t latched_return,
                  const sfc_owned_lethal_trial::State&, State&) noexcept;
// Observe both the cleanup subroutine's08 at11F50 and its caller's08 at11E94.
// Other nested08 returns are ignored only in the explicit waiting phases.
// A target-opcode occurrence in any wrong phase is rejected.
Error pop_enter(Memory, const std::uint32_t* gpr, const sfc_owned_lethal_trial::State&, State&) noexcept;
Error pop_finish(Memory, const std::uint32_t* gpr, std::uint32_t latched_return,
                 const sfc_owned_lethal_trial::State&, State&) noexcept;
// After original69D38 pointer/opcode stores and delay/flush. The first post-
// commit decode and later exact outer decode provide causal title-hook return
// facts. Produces a witness only after scan+specific pop+outer decode succeeded.
// This is caller-opcode decode completion, not execution of that opcode or UI
// readiness. The adapter must consume both Error::none and produced==true.
Error decoded(Memory, const std::uint32_t* gpr, const sfc_owned_lethal_trial::State&,
              State&, CleanupWitness& output, bool& produced) noexcept;
} // namespace srw3::sfc_owned_lethal_trial::cleanup

// Explicit authored ordinary-receipt derivative; no new license grant.
#pragma once
#include "../sfc-gm-saber-trial/saber_source.hpp"
#include "../sfc-gm-saber-trial/saber_packet_contract.hpp"
#include <array>
#include <cstdint>

// Pure encounter model. The sibling runtime adapter and causal cleanup guard
// supply live read-only evidence; this model does not access guest memory.
namespace srw3::ordinary_gm_saber_v2 {
// Validation metadata only, not a compilation/runtime switch. Corrected native
// publication and cleanup have not been demonstrated by host tests.
inline constexpr bool runtime_connection_ready=false;
using Digest = std::array<std::uint8_t,32>;
namespace lethal = saber_contract;
namespace resolution = sfc_resolution;
namespace packet = sfc_owned_packet;
enum class Policy : std::uint32_t {
    unknown=0, fixed_pair_gm_saber_counter_v1=3,
};
enum class Route : std::uint32_t { none=0, owned=1, reference=2 };
enum class Phase : std::uint32_t {
    absent, idle, admitted, evasion0, barrier0, published0,
    evasion1, barrier1, published1, committing, awaiting_cleanup, terminal,
};
enum class Error : std::uint32_t {
    none, policy, binding, source, identity, target_mapping, reversed_pair,
    live_domain, phase, token, limit, overflow, packet, wrong_route,
    records, hp, frame, cleanup_incomplete,
};
// Historical values are retained only for fail-closed adapter compatibility.
enum class Terminal : std::uint32_t {
    none, two_owned_complete, owned_death, fixed_actor_lost_in_reference, one_owned_complete,
};
struct Binding { Digest source{}, rules{}, mapping{}, cleanup_trace{}; };
struct ActorKey {
    std::uint32_t slot=0, row=0, robot=0, pilot=0;
};
inline constexpr std::array<ActorKey,2> fixed_actors{{{62,22,224,322},{7,9,211,170}}};
struct Battle {
    std::array<ActorKey,2> actors{};
    // Caller has read occupied rows and the reviewed ordinary script dispatch.
    // This is an attestation; the model itself cannot validate guest memory.
    bool occupied_rows_verified=false, ordinary_dispatch_verified=false;
    std::uint32_t entry_sp=0, caller_ra=0;
    Digest raw_identity{};
};
struct Token {
    std::uint64_t epoch=0, owned_ticket=0;
    Route route=Route::none;
    Battle battle{};
    Digest admitted_snapshot{};
    // Compatibility field. Must remain false in this one-battle profile.
    bool post_death_reference=false;
};
struct LiveCapture {
    std::uint64_t capture_epoch=0;
    std::array<std::uint32_t,2> hp{}, maximum_hp{}, morale{}, en{};
    std::array<std::uint32_t,2> map_flags{}, linked_target{};
    std::array<std::array<std::uint32_t,2>,2> coordinates{};
    // Includes exact manual saber action, weapon/mount/level, Dra-C stage3 and
    // GM stage0, retained
    // typed-space mapping, neutral/no-parts/no-variant/no-upgrade raw scope,
    // and zero selected EN costs/effects. Resource row snapshots belong to the
    // adapter; unrelated finite spray ammo is never a saber qualification.
    bool fixed_fields_verified=false;
    bool manual_selection_snapshot_verified=false;
    Digest raw_snapshot{};
};
using Source = saber_source::Source;
struct CommitTail {
    std::uint32_t sp=0, ra=0, latched_return=0, v0=0;
    bool original_preserved_frame_verified=false;
};
enum class DeathDisposition : std::uint32_t {
    none=0, side0_enemy_removed, side1_allied_event_resolved, reference_original_path_complete,
};
struct CleanupWitness {
    // The producer must attest this exact encounter, never reuse a prior return.
    Token token{};
    Digest reviewed_trace{};
    // The causal cleanup adapter establishes these facts independently.
    // Pure model tests may supply synthetic attestations instead.
    bool subdispatcher_restored=false;
    bool vm_class6_dispatched=false;
    bool title_extension_returned=false;
    bool normal_script_resumed=false;
    bool dead_unit_cleanup_complete=false;
    bool fixed_pair_alive=true;
    DeathDisposition disposition=DeathDisposition::none;
    // Compatibility field. Must remain false in this nonlethal profile.
    bool retired_enemy_preserved=false;
};
struct State {
    Policy policy=Policy::unknown;
    Phase phase=Phase::absent;
    Terminal terminal=Terminal::none;
    Binding binding{};
    resolution::RngState rng{};
    std::uint64_t last_epoch=0, last_owned_ticket=0;
    std::uint32_t owned_completed=0;
    bool any_reference_seen=false, reference_touched_fixed_actor=false;
    Token active{};
    LiveCapture live{};
    lethal::Input admitted_input{};
    resolution::RngState admission_rng{};
    lethal::Contract contract{};
    // Observations of the original result stores and commit. No guest writer.
    lethal::ResultRecords commit_records{};
    std::array<std::uint32_t,2> commit_entry_hp{}, commit_finished_hp{};
    bool death_path=false;
    bool post_death_reference_completed=false;
    // Legacy continuation/death fields are all required to remain false.
    bool owned_enemy_retired=false;
};

// All rejecting calls leave destination objects unchanged. initialize requires
// an explicit nonzero reviewed cleanup binding, never an invented live proof.
Error initialize(State&, Policy, const Binding&, const resolution::RngState&) noexcept;
// Only the fixed actor order is accepted. An unrelated/reversed/mismatched
// pair is rejected, never admitted as reference or continuation.
Error classify(const Battle&, Route&) noexcept;
// Rebuild through existing SFC source preparation using a COPY with captured
// morales. Never trust Source.values.exchanges or any PS1 computed operand.
Error prepare_owned(const Source&, const LiveCapture&, std::uint32_t owned_index,
                    lethal::Input&) noexcept;
// Exactly one first qualified encounter. Full HP/morale100 and the original
// source-derived nonlethality remain. Current coordinates/EN are bound to the
// separately authenticated real manual selection snapshot, never a PST.
Error begin(State&, const Battle&, const Source*, const LiveCapture*, Token&) noexcept;
// The sole admitted route is owned. No reference encounter is supported.
Error hook_route(const State&, const Token&, Route&) noexcept;
Error evasion(State&, const Token&) noexcept;
Error barrier(State&, const Token&) noexcept;
Error publish(State&, const Token&, std::uint32_t direction, packet::Packet&) noexcept;
// Original result/HP observations must match the sealed nonlethal pair
// contract. Frame/source checks belong to the adapter.
Error commit_enter(State&, const Token&, const lethal::ResultRecords&,
                   const std::array<std::uint32_t,2>& raw_hp) noexcept;
Error commit_finish(State&, const Token&, const lethal::ResultRecords&,
                    const std::array<std::uint32_t,2>& raw_hp, const CommitTail&) noexcept;
// Commit completion does not permit another admission. Only this later checked
// boundary moves to the one-owned terminal after both original script returns
// and a token-bound, both-alive/no-deaths witness. There is no second admission.
Error complete_cleanup(State&, const Token&, const CleanupWitness&) noexcept;
bool equal(const Token&, const Token&) noexcept;
} // namespace srw3::ordinary_gm_saber_v2

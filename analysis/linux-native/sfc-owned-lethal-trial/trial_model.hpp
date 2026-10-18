#pragma once
#include "../sfc-fixed-exchange/fixed_exchange.hpp"
#include "../sfc-lethal-contract/sfc_lethal_contract.hpp"
#include <array>
#include <cstdint>

// Pure encounter model. The sibling runtime adapter and causal cleanup guard
// supply live read-only evidence; this model does not access guest memory.
namespace srw3::sfc_owned_lethal_trial {
// Validation metadata only, not a compilation/runtime switch. The dedicated
// bridge and causal producer are implemented; second-owned/actual-lethal
// runtime completion remains unverified.
inline constexpr bool runtime_connection_ready=false;
using Digest = std::array<std::uint8_t,32>;
namespace lethal = sfc_lethal_contract;
namespace resolution = sfc_resolution;
namespace packet = sfc_owned_packet;
enum class Policy : std::uint32_t {
    unknown=0, explicit_experimental_mixed_reference=1,
    explicit_experimental_post_enemy_reference_once=2,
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
enum class Terminal : std::uint32_t { none, two_owned_complete, owned_death, fixed_actor_lost_in_reference };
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
    // Separately opted-in, one-use reference encounter after owned enemy death.
    bool post_death_reference=false;
};
struct LiveCapture {
    std::uint64_t capture_epoch=0;
    std::array<std::uint32_t,2> hp{}, maximum_hp{}, morale{}, en{};
    std::array<std::uint32_t,2> map_flags{}, linked_target{};
    std::uint32_t gm_ammo=0;
    // Includes exact weapon/mount/level/terrain/upgrades, zero selected EN
    // costs/effects and finite GM ammo-index proof. First EN91/80; second
    // EN91|96/80 only, with carrier/mapflag2 excluded. Never a default fallback.
    bool fixed_fields_verified=false;
    Digest raw_snapshot{};
};
struct Source {
    // Filled by the existing pinned reader before use; cached exchanges ignored.
    fixed_exchange::Result values{};
    std::array<std::uint32_t,2> capability{}, attributes{};
    Digest verified_source{};
};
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
    // Causal proof that the previously removed fixed enemy stayed retired.
    // This is exclusive to a post-death reference cleanup witness.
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
    // Original reference observations only; no PS1 arithmetic is reproduced.
    lethal::ResultRecords commit_records{};
    std::array<std::uint32_t,2> commit_entry_hp{}, commit_finished_hp{};
    bool death_path=false;
    bool post_death_reference_completed=false;
    // Set only by a checked owned counter-kill cleanup of fixed enemy side 0.
    bool owned_enemy_retired=false;
};

// All rejecting calls leave destination objects unchanged. initialize requires
// an explicit nonzero reviewed cleanup binding, never an invented live proof.
Error initialize(State&, Policy, const Binding&, const resolution::RngState&) noexcept;
// Actor classification is independent of HP, weapon and all target eligibility.
// A fixed-slot/row mismatch or reversed fixed pair cannot become reference.
Error classify(const Battle&, Route&) noexcept;
// Rebuild through existing SFC source preparation using a COPY with captured
// morales. Never trust Source.values.exchanges or any PS1 computed operand.
Error prepare_owned(const Source&, const LiveCapture&, std::uint32_t owned_index,
                    lethal::Input&) noexcept;
// The default profile admits only from idle. The separate post-enemy profile
// may admit exactly one reference from owned_death after checked enemy removal;
// the retired enemy slot/row is ineligible and the owned terminal stays latched.
Error begin(State&, const Battle&, const Source*, const LiveCapture*, Token&) noexcept;
// A bridge asks for the latched route first. Reference returns to original guest
// code without invoking owned helper/publication functions or changing RNG.
Error hook_route(const State&, const Token&, Route&) noexcept;
Error evasion(State&, const Token&) noexcept;
Error barrier(State&, const Token&) noexcept;
Error publish(State&, const Token&, std::uint32_t direction, packet::Packet&) noexcept;
// Reference observations remain original-PS1 data: retain entry records/HP,
// require unchanged records and bounded non-increasing HP at finish. Either
// kill8 or HP0 requires death cleanup. The one-use post-death reference must
// remain nonlethal. Owned observations must match the sealed lethal value
// contract. Frame/source checks belong to the adapter.
Error commit_enter(State&, const Token&, const lethal::ResultRecords&,
                   const std::array<std::uint32_t,2>& raw_hp) noexcept;
Error commit_finish(State&, const Token&, const lethal::ResultRecords&,
                    const std::array<std::uint32_t,2>& raw_hp, const CommitTail&) noexcept;
// Commit completion does not permit another admission. Only this later checked
// boundary can move to idle/terminal after the causal runtime guard supplies
// its token-bound witness.
Error complete_cleanup(State&, const Token&, const CleanupWitness&) noexcept;
bool equal(const Token&, const Token&) noexcept;
} // namespace srw3::sfc_owned_lethal_trial

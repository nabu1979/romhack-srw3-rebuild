// Explicit authored ordinary-receipt derivative; no new license grant.
#pragma once
#include "cleanup_guard.hpp"
#include "../sfc-ordinary-saber-producer-receipt-v3/producer_receipt.hpp"
#include <array>

// Read-only guest-memory adapter. Publication is prospective host state plus
// values; the separately guarded bridge owns the three existing result stores.
namespace srw_ordinary_saber_runtime_v3 {
namespace model = srw3::ordinary_gm_saber_v3;
namespace cleanup = model::cleanup;
namespace resolution = model::resolution;
using Memory = cleanup::Memory;
using Source = model::Source;
enum class Error { none, memory, source, raw_profile, state, sequence, frame,
                   prepared, flags, model_rejected, unsupported, commit_identity,
                   commit_result, commit_endpoint, cleanup_rejected,
                   cleanup_arm_memory, cleanup_arm_phase, cleanup_arm_token,
                   cleanup_arm_contract, cleanup_arm_unsupported, cleanup_arm_frame,
                   cleanup_arm_script, cleanup_arm_identity, cleanup_arm_removal_set,
                   cleanup_arm_endpoint,
                   raw_script_pointer, raw_script_opcode, raw_script_dispatch, raw_actor_slot, raw_actor_occupied, raw_actor_row, raw_actor_record, raw_actor_pair, raw_selected_weapon, raw_unit_linkword, raw_unit_header, raw_initial_position, raw_pilot_level, raw_unit_upgrade, raw_weapon_upgrade, raw_reference_hp, raw_tile_coordinate, raw_terrain, raw_scenario_nibble, raw_table_root, raw_table_entry, raw_mount, raw_descriptor, admit_live_domain, cleanup_retirement };
struct Sample { unsigned address=0,value=0,width=0; };
struct Snapshot { std::array<Sample,512> fields{}; unsigned count=0; };
struct CommitProof {
    bool active=false;
    model::Token token{};
    model::Binding binding{};
    resolution::RngState rng{};
    unsigned entry_sp=0,return_pc=0,outer_return=0,operand=0;
    std::array<unsigned,9> saved{};
    std::array<unsigned,5> roots{};
    std::array<unsigned,2> units{},robots{},pilots{},results{},descriptors{};
};
struct State {
    model::State model{};
    cleanup::State cleanup{};
    Snapshot raw{};
    model::Digest raw_seal{};
    std::array<unsigned,2> selected_ws{};
    CommitProof commit{};
};
struct Publication { unsigned result_address=0,flags=0,damage=0,direction=0; };
Error initialize(State&, const model::Binding&, const resolution::RngState&,
                 model::Policy=model::Policy::fixed_pair_gm_saber_counter_v1) noexcept;
// Internal reader: the enclosing Adapter validates the opaque producer receipt.
Error admit(Memory, const unsigned* gpr, const Source&,
            const srw3::ordinary_saber_producer_v3::Snapshot&,State&) noexcept;
// Only the admitted initial owned route is valid. Any reference, later battle
// or changed action rejects before an original helper can become a fallback.
Error evasion(Memory, const unsigned* gpr, State&) noexcept;
Error barrier(Memory, const unsigned* gpr, State&) noexcept;
Error prepare_publication(Memory, const unsigned* gpr, const State&, State& next, Publication&) noexcept;
Error commit_enter(Memory, const unsigned* gpr, State&) noexcept;
Error commit_finish(Memory, const unsigned* gpr, unsigned latched_return, State&) noexcept;
Error complete_cleanup(const model::CleanupWitness&,State&) noexcept;
const char* error_name(Error) noexcept;
} // namespace srw_ordinary_saber_runtime_v3

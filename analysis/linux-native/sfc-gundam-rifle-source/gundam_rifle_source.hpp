#pragma once
#include "scene1_source_adapter.hpp"
#include <array>
#include <cstdint>
#include <vector>

namespace srw3::gundam_rifle_source {
namespace adapter = scene1_source_adapter;
namespace mapping = scene1_actor_mapping;
struct ActorKey { std::uint32_t map_slot, row, robot, pilot; };
struct Request {
    mapping::Scene1LookupRequest attacker;
    ActorKey player, enemy;
};
struct SpaceMetadata {
    std::uint32_t pilot_rank, unit_rank, joint_percent, size_percent, capability;
};
struct MountRange {
    std::uint32_t weapon, slot, group, range_upper;
    std::size_t record_offset;
};
struct EnemySource {
    // Equal source-record aliases, not a newly selected campaign person.
    std::array<std::uint32_t, 2> pilot_aliases;
    std::uint32_t unit;
    std::size_t pilot_record, unit_record;
    sfc_prepared_input::PilotValues raw_pilot;
    std::uint32_t raw_sp, growth_descriptor;
    sfc_prepared_input::UnitValues raw_unit;
    std::array<adapter::GrowthSelection, 5> growth;
    SpaceMetadata space;
    std::array<MountRange, 2> sfc_mounts;
    std::array<MountRange, 2> ps1_mounts;
};
struct RifleMetadata {
    std::uint32_t attributes, range_upper, max_ammo, base_en, threshold;
    std::uint32_t sfc_group, ps1_group, ps1_mapped_index;
    std::uint32_t ps1_range_lower, ps1_range_upper, ps1_max_ammo, ps1_base_en;
    std::uint32_t ps1_qualification, space_rank, space_percent;
    std::size_t ps1_record_offset;
};
enum class Error : std::uint32_t;
struct SourceAudit;
class InitialRoleMetadata {
public:
    InitialRoleMetadata() noexcept = default;
    bool source_authenticated() const noexcept { return authenticated_; }
    std::uint32_t policy_low_bits() const noexcept { return policy_; }
    bool critical_halving() const noexcept { return critical_halving_; }
    constexpr std::uint32_t candidate_count() const noexcept { return 2U; }
    constexpr bool establishes_current_policy() const noexcept { return false; }
private:
    bool authenticated_ = false;
    std::uint32_t policy_ = 0U;
    bool critical_halving_ = false;
    InitialRoleMetadata(std::uint32_t policy, bool halving) noexcept
        : authenticated_(true), policy_(policy), critical_halving_(halving) {}
    friend Error decode_sources(const std::vector<std::uint8_t>&,
        const std::vector<std::uint8_t>&, const Request&, SourceAudit&);
};
struct TileConsensus {
    std::uint32_t scenario, tileset, hit_percent, damage_percent;
    std::array<std::uint32_t,4> candidate_classes;
    // Always unresolved; this is not a PS1 tile-to-SFC class conversion.
    constexpr bool exact_class_unresolved() const noexcept { return true; }
};
// Audit snapshots only. No function accepts this as authenticated source.
// No source bytes, borrowed pointers, tile guesses, effective response or RNG.
struct SourceAudit {
    adapter::DecodedSources player;
    EnemySource enemy;
    SpaceMetadata player_space;
    RifleMetadata rifle;
    InitialRoleMetadata enemy_initial_role;
    TileConsensus tile;
};
enum class Error : std::uint32_t {
    none = 0, unsupported_request, source_adapter_rejected,
    bounds, invalid_sfc_pointer, unexpected_record, alias_mismatch,
    invalid_relative_table, invalid_relative_pointer,
    conditional_mount, duplicate_mount, missing_terminator, unexpected_mount,
    invalid_growth_extent, unexpected_growth, static_profile_mismatch,
    role_source_hash_mismatch, initial_role_mismatch, tile_candidates_disagree,
    origin_not_current_declaration, invalid_capture_contract,
    wrong_live_identity, wrong_context, moved, wrong_distance,
    unsupported_live_state, outside_profile_level_or_morale, unsupported_stage,
    invalid_hp_or_en, invalid_ammo, wrong_resource_binding, wrong_space,
    arithmetic_rejected,
};

// This records caller claims; neither enum nor matching integers proves that a
// reader actually captured current RAM. There is deliberately no guest reader.
enum class FactOrigin : std::uint32_t { unknown = 0, caller_current_capture = 1, saved_snapshot = 2, synthetic = 3 };
struct CaptureClaim {
    FactOrigin origin;
    std::uint64_t session, generation, capture, tick;
};
struct AdmissionMoment {
    std::uint64_t session, generation, capture, tick;
};
struct Position { std::uint32_t x, y; };
struct ActorFacts {
    ActorKey key;
    Position current, action_origin; // action_origin is consumed only for player.
    std::uint32_t level, morale, hp, max_hp, en, max_en;
    adapter::NeutralState pilot_state, unit_state;
    adapter::PartsState parts;
    std::uint32_t unsupported_status, part_count;
    std::array<std::uint32_t, 4> machine_stages;
    // Caller-decoded ordinary state declarations, never names for raw bit4000.
    std::uint32_t linked_actor; // 255 means explicitly no link.
    std::uint32_t embarked, special_action;
};
enum class RoleContinuity : std::uint32_t { unknown = 0, declared_initial_role_preserved = 1, changed = 2 };
struct LiveFacts {
    CaptureClaim claim;
    RoleContinuity enemy_role_continuity;
    ActorFacts player, enemy;
    std::uint32_t scenario_selector, map_selector, environment_mode;
    std::uint32_t player_movement_environment, enemy_movement_environment;
    std::uint32_t player_tile, enemy_tile;
    std::uint32_t selected_attacker, selected_target, selected_weapon, selected_slot;
    std::uint32_t player_action, enemy_action;
    std::uint32_t rifle_stage, ammo_map_index, current_ammo;
    ActorKey ammo_owner;
    std::uint32_t ammo_weapon_slot, distance_map_value;
};

// No ready variant and no caller-supplied response enum exist. A completed
// subset check is still held even when every currently implemented check passes.
enum class HeldContract : std::uint32_t {
    ordinary_action_and_target_semantics = 1U,
    enemy_nonweapon_response_semantics = 2U,
    resource_single_commit = 4U,
    player_first_result_and_cleanup = 8U,
    rng_and_restore_lifecycle = 16U,
    current_capture_reader_binding = 32U,
};
class Qualification {
public:
    Qualification() noexcept = default;
    bool subset_checked() const noexcept { return checked_; }
    constexpr bool battle_ready() const noexcept { return false; }
    constexpr bool ordinary_attack_eligible() const noexcept { return false; }
    constexpr bool effective_response_resolved() const noexcept { return false; }
    constexpr std::uint32_t held_contracts() const noexcept { return 63U; }
    const sfc_growth_input::GrownPilotValues& player_growth() const noexcept { return player_; }
    const sfc_growth_input::GrownPilotValues& enemy_growth() const noexcept { return enemy_; }
    const LiveFacts& declarations() const noexcept { return facts_; }
private:
    bool checked_ = false;
    sfc_growth_input::GrownPilotValues player_{};
    sfc_growth_input::GrownPilotValues enemy_{};
    LiveFacts facts_{};
    friend Error qualify_subset(const std::vector<std::uint8_t>&,
        const std::vector<std::uint8_t>&, const Request&, const LiveFacts&,
        const AdmissionMoment&, Qualification&);
};

// Actual size/header/hash authentication is through the unchanged public
// scene1 adapter. This narrower entry accepts only the current UI rifle tuple.
// Output is unchanged on every reported failure and allocation exception.
Error decode_sources(const std::vector<std::uint8_t>& rom,
                     const std::vector<std::uint8_t>& ui_boot,
                     const Request&, SourceAudit& output);
// Reauthenticates buffers; no caller-mutated SourceAudit is consumed. Consistent
// current declarations validate only the named subset, not actual live provenance.
Error qualify_subset(const std::vector<std::uint8_t>& rom,
                     const std::vector<std::uint8_t>& ui_boot,
                     const Request&, const LiveFacts&, const AdmissionMoment&,
                     Qualification& output);
} // namespace srw3::gundam_rifle_source

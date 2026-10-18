#pragma once

#include "scene1_actor_mapping.hpp"
#include "sfc_growth_input.hpp"
#include "sfc_mech_input.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace srw3::scene1_source_adapter {
namespace mapping = scene1_actor_mapping;

inline constexpr std::size_t original_sfc_size = 1572864U;
inline constexpr std::size_t original_boot_size = 1230848U;
inline constexpr std::size_t ui_boot_size = 1232896U;

struct GrowthSelection {
    std::uint32_t group;
    std::uint32_t pattern;
    std::size_t pointer_file_offset;
    std::size_t stream_file_offset;
    std::size_t verified_stream_size;
};
struct SourceOffsets {
    std::size_t pilot_record;
    std::size_t unit_record;
    std::size_t weapon_record;
};
// Scalar values and source-selection metadata only. No source buffer, pointers,
// growth bytes, terrain, morale, parts, status or initial-level assumptions.
struct DecodedSources {
    mapping::SfcCombatSource selection;
    mapping::Ps1SourceRevision authenticated_boot_revision;
    SourceOffsets offsets;
    sfc_prepared_input::PilotValues raw_pilot;
    std::uint32_t raw_sp;
    sfc_prepared_input::UnitValues raw_unit;
    sfc_prepared_input::WeaponBaseValues weapon_base;
    std::uint32_t growth_descriptor;
    // Named by documented order: attack, piloting, accuracy, reaction, SP.
    std::array<GrowthSelection, 5> growth;
};

enum class NeutralState : std::uint32_t {
    unresolved = 0, explicitly_neutral = 1, known_non_neutral = 2,
};
enum class PartsState : std::uint32_t {
    unresolved = 0, explicitly_absent = 1, known_present = 2,
};
enum class StageSemantics : std::uint32_t {
    unresolved = 0, explicitly_sfc_armor_limit = 1,
};
// Caller declarations must come from outside this source decoder. They are
// never inferred from ROM defaults, BOOT identity, lookup membership or level.
struct ArithmeticDeclarations {
    NeutralState pilot_state;
    NeutralState unit_state;
    PartsState parts;
    StageSemantics stage_semantics;
    std::uint32_t unsupported_special_flags;
    std::uint32_t displayed_level; // Explicit 1..99 arithmetic domain.
    std::uint32_t armor_stage;     // Explicit decoded SFC stage 0..7.
    std::uint32_t limit_stage;     // Explicit decoded SFC stage 0..7.
};
struct ActorValues {
    DecodedSources source;
    ArithmeticDeclarations declarations;
    sfc_growth_input::GrownPilotValues grown;
    sfc_prepared_input::UnitValues upgraded_unit;
};

enum class Error : std::uint32_t {
    none = 0,
    lookup_unsupported_revision,
    lookup_numeric_field_out_of_range,
    lookup_undocumented_tuple,
    wrong_rom_size,
    invalid_rom_header,
    wrong_rom_hash,
    wrong_boot_size,
    invalid_boot_header,
    wrong_boot_hash,
    boot_revision_mismatch,
    source_bounds,
    invalid_bank04_pointer,
    selected_record_offset_mismatch,
    selected_growth_offset_mismatch,
    invalid_growth_extent,
    conditional_mount,
    missing_mount_terminator,
    selected_mount_not_unique_at_exact_slot,
    unknown_or_non_neutral_pilot,
    unknown_or_non_neutral_unit,
    unknown_or_present_parts,
    unresolved_stage_semantics,
    unsupported_special_flags,
    outside_level_domain,
    invalid_stage,
    growth_builder_rejected,
    mech_builder_rejected,
};

// Authenticated read-only entry: exact lookup, full size/header/SHA-256 gates,
// actual BOOT/request revision agreement, selected pointer and mount checks.
// A valid lookup does not prove live actor identity, reachability or legality.
// Const host buffers must remain alive and unmodified throughout the call.
// Both functions preserve output on failure. Allocation exceptions propagate
// (they are not converted to Error), also preserving output. SHA
// uses the existing unchanged fixed-exchange/sha256.hpp utility only; no fixed
// exchange selections, actor derivation, terrain or replay code are linked.
Error decode_scene1_sources(const std::vector<std::uint8_t>& rom,
                           const std::vector<std::uint8_t>& boot,
                           const mapping::Scene1LookupRequest& request,
                           DecodedSources& output);

// Re-authenticates original source buffers; accepts no pre-grown/pre-upgraded
// values. Each builder is applied exactly once, always to decoded raw bases.
// Returns only actor-side inputs: no adversary, morale, terrain or size policy.
Error build_scene1_actor(const std::vector<std::uint8_t>& rom,
                        const std::vector<std::uint8_t>& boot,
                        const mapping::Scene1LookupRequest& request,
                        const ArithmeticDeclarations& declarations,
                        ActorValues& output);
} // namespace srw3::scene1_source_adapter

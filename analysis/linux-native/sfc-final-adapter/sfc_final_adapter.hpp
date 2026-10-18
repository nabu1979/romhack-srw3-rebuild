// SPDX-License-Identifier: MIT
#pragma once

#include <cstdint>
#include <optional>

// Pure values only: this interface does not read a result record or unit work
// memory, resolve a hit, own RNG, commit HP, or invoke a game continuation.
namespace srw3::sfc_final_adapter {

enum class Profile : std::uint32_t {
    unknown = 0,
    ps1_resolved_sfc_ordinary_v1 = 1,
};

enum class NeutralEvidence : std::uint32_t {
    unknown = 0,
    // A caller declaration, not proof obtained by the adapter from game RAM.
    declared_neutral_fixture = 1,
};

enum class SpiritProjection : std::uint32_t {
    unknown = 0,
    // Explicit projection from PS1 UNIT_WORK+8: heat bit17, mercy bit22,
    // soul bit27. This is not a raw SFC or full PS1 status-word interface.
    ps1_unit_work_plus_8_heat_mercy_soul = 1,
};

struct Input {
    Profile profile = Profile::unknown;
    NeutralEvidence neutral_evidence = NeutralEvidence::unknown;
    SpiritProjection spirit_projection = SpiritProjection::unknown;
    // Use wide scalars so invalid narrow-field values can be rejected before
    // narrowing. Signed or wider external representations need caller checks.
    std::uint32_t ps1_result_flags = 0; // u16 result-record field
    // Defender/opponent action, not the attacker's selected weapon.
    // u8: weapon slots 0..17, 0xfc defend, 0xfd evade. This deliberately
    // limited weapon range is not a claim about the full game's slot limit.
    std::uint32_t ps1_action = 0;
    std::uint32_t ps1_linked_index = 0; // u8; only 0xff is ordinary/unlinked
    std::uint32_t projected_spirit_bits = 0;
    std::uint32_t unsupported_effects = 0; // Explicit declaration; must be zero
    std::uint32_t current_hp = 0;       // u16; a read-only value
    std::optional<std::uint32_t> core_damage; // 0..10200, required on a hit
};

enum class CoreTrace : std::uint32_t {
    unknown = 0,
    provided = 1,
    omitted_on_miss = 2,
};

enum class ResolutionOrigin : std::uint32_t {
    unknown = 0,
    ps1_resolved = 1,
};

struct Result {
    ResolutionOrigin resolution_origin = ResolutionOrigin::unknown;
    bool hit = false;
    bool natural_critical = false;
    bool heat = false;
    CoreTrace core_trace = CoreTrace::unknown;
    bool core_present = false;
    // Absent only when the caller omitted the core on a miss. A supplied zero
    // remains a genuine, present zero rather than an omitted measurement.
    std::optional<std::uint32_t> after_defend;
    bool hit_stages_present = false;
    std::uint32_t after_double = 0;
    std::uint32_t before_hp_cap = 0;
    std::uint32_t damage_result = 0;
    bool lethal = false;
    // These are PS1 semantic results, never historical SFC reference flags.
    std::uint32_t ps1_result_flags = 0;
    std::uint32_t ps1_action = 0;
};

enum class Error : std::uint32_t {
    none = 0,
    unknown_profile,
    undeclared_neutral_context,
    unknown_spirit_projection,
    outside_field_width,
    unsupported_result_flags,
    unsupported_action_mode,
    unsupported_action,
    action_mode_mismatch,
    unsupported_linked_result,
    unsupported_spirit_bits,
    unsupported_effects,
    critical_on_miss,
    missing_hit_core,
    outside_core_domain,
    reference_core_rejected,
};

// Every rejection leaves output entirely unchanged. All arithmetic delegates
// to sfc_reference::evaluate_resolved_ordinary; no final formula is duplicated.
Error evaluate(const Input& input, Result& output) noexcept;

} // namespace srw3::sfc_final_adapter

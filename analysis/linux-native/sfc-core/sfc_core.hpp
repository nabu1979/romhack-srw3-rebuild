// SPDX-License-Identifier: MIT
#pragma once

#include <cstdint>

// Pure value-in/value-out reference arithmetic. This API neither interprets
// game memory nor owns RNG, HP, presentation, resources, or persistent state.
namespace srw3::sfc_reference {

enum class Error : std::uint32_t {
    none = 0,
    outside_prepared_domain,
    unknown_final_profile,
    outside_final_domain,
};

// All fields are explicit; none is inferred from a PS1 identifier or stat.
// weapon_base_power must already exclude weapon-upgrade contributions.
struct PreparedCoreInput {
    std::uint32_t pilot_attack_scaled;
    std::uint32_t weapon_base_power;
    std::uint32_t weapon_terrain_percent;
    std::uint32_t attack_terrain_percent;
    std::uint32_t attack_morale;
    std::uint32_t defense_value;
    std::uint32_t defense_terrain_percent;
    std::uint32_t defense_morale;
    std::uint32_t tile_damage_percent;
    std::uint32_t weapon_accuracy;
    std::uint32_t attacker_accuracy;
    std::uint32_t defender_evasion;
    std::uint32_t size_percent;
    std::uint32_t tile_hit_percent;
};

struct CoreResult {
    std::uint32_t damage_core;
    // Internal 0..255 core value, NOT a display percentage or hit decision.
    std::uint32_t hit_core;
};

// A failed call leaves output unchanged. No silent clamping of invalid input.
Error evaluate_prepared_core(const PreparedCoreInput& input,
                             CoreResult& output) noexcept;

enum class FinalProfile : std::uint32_t {
    unknown = 0,
    // Historical observed neutral ordinary path, not adopted product policy.
    observed_sfc_neutral_ordinary = 1,
};

struct ResolvedOrdinaryInput {
    FinalProfile profile;
    std::uint32_t core_damage; // 0..10200; artificial raw-u16 cases rejected.
    std::uint32_t current_hp;  // 0..65535; read-only explicit fixture input.
    bool hit;                 // Already resolved elsewhere.
    bool defend;
    bool doubled;             // One branch: resolved critical OR heat.
};

struct OrdinaryResult {
    std::uint32_t after_defend;
    // The following stages are zero/absent on a miss, never fabricated as a hit.
    bool hit_stages_present;
    std::uint32_t after_double;
    std::uint32_t before_hp_cap;
    std::uint32_t damage_result;
    bool lethal;
    // Historical SFC flags; NOT a PS1 result-record ABI.
    std::uint32_t sfc_reference_flags;
};

// Unknown special/status profiles must not be mapped to the neutral profile.
// A failed call leaves output unchanged. No HP subtraction or other commit.
Error evaluate_resolved_ordinary(const ResolvedOrdinaryInput& input,
                                 OrdinaryResult& output) noexcept;

} // namespace srw3::sfc_reference

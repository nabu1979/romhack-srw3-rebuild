// SPDX-License-Identifier: MIT
#pragma once

#include "sfc_core.hpp"
#include <cstdint>

namespace srw3::sfc_prepared_input {

enum class Profile : std::uint32_t {
    unknown = 0,
    observed_neutral_sfc_values = 1,
};

enum class TerrainResolution : std::uint32_t {
    unresolved = 0,
    // A caller declaration, not an automatic proof of a game/map mapping.
    explicit_sfc_coefficients = 1,
};

struct PilotValues {
    std::uint32_t attack;
    std::uint32_t piloting;
    std::uint32_t accuracy;
    std::uint32_t reaction;
    std::uint32_t intuition;
};

// Already resolved SFC machine values, with armor still in raw tens scale.
// No machine-upgrade/parts/level policy is selected or applied here.
struct UnitValues {
    std::uint32_t armor_raw;
    std::uint32_t limit;
};

struct ActorValues {
    PilotValues pilot;
    UnitValues unit;
    std::uint32_t morale;
};

struct WeaponBaseValues {
    // The explicit SFC record+5 scalar, 0..255; base power = this * 10.
    // There is intentionally no upgrade-stage or additive-bonus parameter.
    std::uint32_t power_tens;
    std::uint32_t accuracy_unsigned;
};

struct TerrainValues {
    TerrainResolution resolution;
    std::uint32_t weapon_percent;
    std::uint32_t attacker_percent;
    std::uint32_t defender_percent;
    std::uint32_t tile_damage_percent;
    std::uint32_t tile_hit_percent;
};

struct NeutralSfcInput {
    Profile profile;
    ActorValues attacker;
    ActorValues defender;
    WeaponBaseValues weapon;
    TerrainValues terrain;
    // Explicit SFC size coefficient: 80, 100, 120, or 140.
    std::uint32_t target_size_percent;
};

enum class BuildError : std::uint32_t {
    none = 0,
    unknown_profile,
    unresolved_terrain,
    invalid_actor_value,
    invalid_base_weapon_value,
    invalid_terrain_factor,
    unsupported_size,
};

// Pure preparation only. No ID lookup, live memory, rank/map decoding,
// growth, special modifiers, RNG, game hooks, resources, HP, or save writes.
// Failure leaves the fourteen-field output entirely unchanged.
BuildError build_prepared_input(const NeutralSfcInput& input,
    sfc_reference::PreparedCoreInput& output) noexcept;

} // namespace srw3::sfc_prepared_input

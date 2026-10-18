// SPDX-License-Identifier: MIT
#include "sfc_prepared_input.hpp"

namespace srw3::sfc_prepared_input {
namespace {
bool valid_actor(const ActorValues& actor) noexcept {
    return actor.pilot.attack <= 255 && actor.pilot.piloting <= 255 &&
           actor.pilot.accuracy <= 255 && actor.pilot.reaction <= 255 &&
           actor.pilot.intuition <= 255 && actor.unit.armor_raw <= 255 &&
           actor.unit.limit <= 255 && actor.morale <= 200;
}

std::uint32_t cap(std::uint32_t value, std::uint32_t limit) noexcept {
    return value < limit ? value : limit;
}
} // namespace

BuildError build_prepared_input(const NeutralSfcInput& i,
    sfc_reference::PreparedCoreInput& output) noexcept {
    if (i.profile != Profile::observed_neutral_sfc_values) {
        return BuildError::unknown_profile;
    }
    if (i.terrain.resolution != TerrainResolution::explicit_sfc_coefficients) {
        return BuildError::unresolved_terrain;
    }
    if (!valid_actor(i.attacker) || !valid_actor(i.defender)) {
        return BuildError::invalid_actor_value;
    }
    if (i.weapon.power_tens > 255 || i.weapon.accuracy_unsigned > 255) {
        return BuildError::invalid_base_weapon_value;
    }
    if (i.terrain.weapon_percent > 100 || i.terrain.attacker_percent > 100 ||
        i.terrain.defender_percent > 100 || i.terrain.tile_damage_percent > 100 ||
        i.terrain.tile_hit_percent > 100) {
        return BuildError::invalid_terrain_factor;
    }
    if (i.target_size_percent != 80 && i.target_size_percent != 100 &&
        i.target_size_percent != 120 && i.target_size_percent != 140) {
        return BuildError::unsupported_size;
    }

    const auto defender_piloting = cap(i.defender.pilot.piloting, i.defender.unit.limit);
    const auto defender_reaction = cap(i.defender.pilot.reaction, i.defender.unit.limit);
    output = {
        i.attacker.pilot.attack * 10,
        i.weapon.power_tens * 10,
        i.terrain.weapon_percent,
        i.terrain.attacker_percent,
        i.attacker.morale,
        i.defender.unit.armor_raw * 10 + defender_piloting + defender_reaction,
        i.terrain.defender_percent,
        i.defender.morale,
        i.terrain.tile_damage_percent,
        i.weapon.accuracy_unsigned,
        cap(i.attacker.pilot.accuracy, i.attacker.unit.limit) + i.attacker.pilot.intuition,
        defender_piloting + defender_reaction + i.defender.pilot.intuition,
        i.target_size_percent,
        i.terrain.tile_hit_percent,
    };
    return BuildError::none;
}

} // namespace srw3::sfc_prepared_input

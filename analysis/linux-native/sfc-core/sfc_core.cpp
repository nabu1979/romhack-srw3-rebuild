// SPDX-License-Identifier: MIT
#include "sfc_core.hpp"

namespace srw3::sfc_reference {
namespace {
using Wide = std::uint64_t;
constexpr Wide lesser(Wide left, Wide right) noexcept {
    return left < right ? left : right;
}
} // namespace

Error evaluate_prepared_core(const PreparedCoreInput& i,
                             CoreResult& output) noexcept {
    if (i.pilot_attack_scaled > 2550 || i.weapon_base_power > 2550 ||
        i.weapon_terrain_percent > 100 || i.attack_terrain_percent > 100 ||
        i.attack_morale > 200 || i.defense_value > 3060 ||
        i.defense_terrain_percent > 100 || i.defense_morale > 200 ||
        i.tile_damage_percent > 100 || i.weapon_accuracy > 255 ||
        i.attacker_accuracy > 510 || i.defender_evasion > 765 ||
        i.size_percent > 140 || i.tile_hit_percent > 100) {
        return Error::outside_prepared_domain;
    }

    const Wide weapon = Wide{i.weapon_base_power} * i.weapon_terrain_percent / 100;
    const Wide attack = (Wide{i.pilot_attack_scaled} + weapon) *
                        i.attack_terrain_percent * i.attack_morale;
    const Wide defense = Wide{i.defense_value} * i.defense_terrain_percent *
                         i.defense_morale;
    const Wide difference = attack > defense ? attack - defense : 0;
    const Wide damage = (difference / 10000) * i.tile_damage_percent / 100;

    const Wide accuracy = Wide{i.weapon_accuracy} + i.attacker_accuracy;
    const Wide raw_hit = accuracy > i.defender_evasion
                             ? accuracy - i.defender_evasion : 0;
    const Wide sized_hit = raw_hit * i.size_percent / 100;
    const Wide tiled_hit = sized_hit * i.tile_hit_percent / 100;
    output = {static_cast<std::uint32_t>(damage),
              static_cast<std::uint32_t>(lesser(255, tiled_hit))};
    return Error::none;
}

Error evaluate_resolved_ordinary(const ResolvedOrdinaryInput& i,
                                 OrdinaryResult& output) noexcept {
    if (i.profile != FinalProfile::observed_sfc_neutral_ordinary) {
        return Error::unknown_final_profile;
    }
    if (i.core_damage > 10200 || i.current_hp > 65535) {
        return Error::outside_final_domain;
    }

    OrdinaryResult next{};
    next.after_defend = i.defend ? i.core_damage / 2 : i.core_damage;
    next.sfc_reference_flags = i.defend ? 0x100U : 0;
    if (!i.hit) {
        next.sfc_reference_flags |= 0x20U;
        output = next;
        return Error::none;
    }

    next.hit_stages_present = true;
    next.after_double = i.doubled
        ? static_cast<std::uint32_t>(lesser(9999, Wide{next.after_defend} * 2))
        : next.after_defend;
    next.before_hp_cap = next.after_double == 0 ? 1 : next.after_double;
    next.lethal = next.before_hp_cap >= i.current_hp;
    next.damage_result = static_cast<std::uint32_t>(
        lesser(next.before_hp_cap, i.current_hp));
    if (i.doubled) next.sfc_reference_flags |= 0x10U;
    if (next.lethal) next.sfc_reference_flags |= 0x8000U;
    output = next;
    return Error::none;
}

} // namespace srw3::sfc_reference

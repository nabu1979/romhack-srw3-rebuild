// SPDX-License-Identifier: MIT
#include "sfc_final_adapter.hpp"
#include "sfc_core.hpp"

namespace srw3::sfc_final_adapter {

Error evaluate(const Input& i, Result& output) noexcept {
    if (i.profile != Profile::ps1_resolved_sfc_ordinary_v1) {
        return Error::unknown_profile;
    }
    if (i.neutral_evidence != NeutralEvidence::declared_neutral_fixture) {
        return Error::undeclared_neutral_context;
    }
    if (i.spirit_projection !=
        SpiritProjection::ps1_unit_work_plus_8_heat_mercy_soul) {
        return Error::unknown_spirit_projection;
    }
    if (i.ps1_result_flags > 0xffffU || i.ps1_action > 0xffU ||
        i.ps1_linked_index > 0xffU || i.current_hp > 0xffffU) {
        return Error::outside_field_width;
    }
    if ((i.ps1_result_flags & ~0x003fU) != 0) {
        return Error::unsupported_result_flags;
    }
    const auto mode = i.ps1_result_flags & 0x30U;
    if (mode == 0x10U) {
        return Error::unsupported_action_mode;
    }
    if (i.ps1_action > 17U && i.ps1_action != 0xfcU &&
        i.ps1_action != 0xfdU) {
        return Error::unsupported_action;
    }
    const auto action_mode = i.ps1_action == 0xfcU ? 0x20U :
                             i.ps1_action == 0xfdU ? 0x30U : 0U;
    if (mode != action_mode) {
        return Error::action_mode_mismatch;
    }
    if (i.ps1_linked_index != 0xffU) {
        return Error::unsupported_linked_result;
    }
    if ((i.projected_spirit_bits & ~0x00020000U) != 0) {
        return Error::unsupported_spirit_bits;
    }
    if (i.unsupported_effects != 0) {
        return Error::unsupported_effects;
    }

    const bool hit = (i.ps1_result_flags & 2U) != 0;
    const bool natural_critical = (i.ps1_result_flags & 4U) != 0;
    const bool heat = (i.projected_spirit_bits & 0x00020000U) != 0;
    if (!hit && natural_critical) {
        return Error::critical_on_miss;
    }
    if (hit && !i.core_damage.has_value()) {
        return Error::missing_hit_core;
    }
    if (i.core_damage.has_value() && *i.core_damage > 10200U) {
        return Error::outside_core_domain;
    }

    sfc_reference::OrdinaryResult ordinary{};
    const sfc_reference::ResolvedOrdinaryInput resolved{
        sfc_reference::FinalProfile::observed_sfc_neutral_ordinary,
        i.core_damage.value_or(0U), i.current_hp, hit, mode == 0x20U,
        natural_critical || heat};
    // Exactly one call owns all arithmetic. The zero placeholder on a miss
    // with no core cannot enter hit-only stages and is never reported as a
    // calculated core/after-defend value below.
    if (sfc_reference::evaluate_resolved_ordinary(resolved, ordinary) !=
        sfc_reference::Error::none) {
        return Error::reference_core_rejected;
    }

    Result next{};
    next.resolution_origin = ResolutionOrigin::ps1_resolved;
    next.hit = hit;
    next.natural_critical = natural_critical;
    next.heat = heat;
    next.core_present = i.core_damage.has_value();
    next.core_trace = next.core_present ? CoreTrace::provided :
                                         CoreTrace::omitted_on_miss;
    if (next.core_present) next.after_defend = ordinary.after_defend;
    next.hit_stages_present = ordinary.hit_stages_present;
    next.after_double = ordinary.after_double;
    next.before_hp_cap = ordinary.before_hp_cap;
    next.damage_result = ordinary.damage_result;
    next.lethal = ordinary.lethal;
    // Preserve only validated context bit0 and action mode. Rebuild hit,
    // natural critical, and lethal from their meanings, removing stale kill8.
    // Heat alone does not fabricate a PS1 natural-critical marker. Historical
    // SFC reference flags are intentionally never read or copied here.
    next.ps1_result_flags = (i.ps1_result_flags & 0x31U) |
        (hit ? 2U : 0U) | (natural_critical ? 4U : 0U) |
        (ordinary.lethal ? 8U : 0U);
    next.ps1_action = i.ps1_action;
    output = next;
    return Error::none;
}

} // namespace srw3::sfc_final_adapter

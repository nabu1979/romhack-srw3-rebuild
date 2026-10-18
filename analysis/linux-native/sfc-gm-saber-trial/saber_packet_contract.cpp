#include "saber_packet_contract.hpp"
#include <algorithm>
#include <tuple>

namespace srw3::saber_contract {
namespace {
namespace r = sfc_resolution;
namespace p = sfc_owned_packet;
bool same(const r::Input& a, const r::Input& b) noexcept {
    return std::tie(a.profile, a.neutral_evidence, a.status_encoding,
                    a.adjusted_hit, a.attacker_reaction, a.attacker_limit,
                    a.defender_reaction, a.defender_limit, a.attacker_status_word,
                    a.defender_status_word, a.attacker_raw_flags,
                    a.defender_raw_flags, a.unsupported_effects) ==
           std::tie(b.profile, b.neutral_evidence, b.status_encoding,
                    b.adjusted_hit, b.attacker_reaction, b.attacker_limit,
                    b.defender_reaction, b.defender_limit, b.attacker_status_word,
                    b.defender_status_word, b.attacker_raw_flags,
                    b.defender_raw_flags, b.unsupported_effects);
}
bool same(const r::Result& a, const r::Result& b) noexcept {
    return std::tie(a.resolution_origin, a.critical_origin, a.hit,
                    a.natural_critical, a.heat, a.heat_applied, a.doubled,
                    a.draw_count, a.pointer_before, a.pointer_after,
                    a.hit_raw_word, a.hit_remainder, a.delta_before_half,
                    a.effective_delta, a.critical_threshold,
                    a.critical_raw_word, a.critical_low_byte) ==
           std::tie(b.resolution_origin, b.critical_origin, b.hit,
                    b.natural_critical, b.heat, b.heat_applied, b.doubled,
                    b.draw_count, b.pointer_before, b.pointer_after,
                    b.hit_raw_word, b.hit_remainder, b.delta_before_half,
                    b.effective_delta, b.critical_threshold,
                    b.critical_raw_word, b.critical_low_byte);
}
bool same(const sfc_reference::OrdinaryResult& a,
          const sfc_reference::OrdinaryResult& b) noexcept {
    return std::tie(a.after_defend, a.hit_stages_present, a.after_double,
                    a.before_hp_cap, a.damage_result, a.lethal,
                    a.sfc_reference_flags) ==
           std::tie(b.after_defend, b.hit_stages_present, b.after_double,
                    b.before_hp_cap, b.damage_result, b.lethal,
                    b.sfc_reference_flags);
}
bool same(const p::Packet& a, const p::Packet& b) noexcept {
    return same(a.resolution, b.resolution) && same(a.arithmetic, b.arithmetic) &&
           a.ps1_flags == b.ps1_flags;
}
bool same(const r::RngState& a, const r::RngState& b) noexcept {
    return a.byte_pointer == b.byte_pointer && a.words == b.words;
}
bool same(const p::Input& a, const p::Input& b) noexcept {
    return a.profile == b.profile && same(a.resolution, b.resolution) &&
           a.core_damage == b.core_damage && a.current_hp == b.current_hp &&
           a.ps1_context_bit == b.ps1_context_bit;
}
bool same(const Input& a, const Input& b) noexcept {
    return a.profile == b.profile && a.pair_evidence == b.pair_evidence &&
           a.current_hp == b.current_hp && a.maximum_hp == b.maximum_hp &&
           a.map_flags == b.map_flags && a.linked_target == b.linked_target &&
           same(a.attacks[0], b.attacks[0]) && same(a.attacks[1], b.attacks[1]);
}
Error admit(const Input& in) noexcept {
    if (in.profile != Profile::fixed_pair_gm_saber_first_nonlethal_v1)
        return Error::unknown_profile;
    if (in.pair_evidence != PairEvidence::caller_verified_fixed_pair)
        return Error::undeclared_pair;
    constexpr std::array<std::uint32_t, 2> full_hp{800u, 900u};
    if (in.current_hp != full_hp || in.maximum_hp != full_hp)
        return Error::outside_hp_domain;
    for (std::uint32_t i = 0; i < 2; ++i) {
        if (in.map_flags[i] > 255u || in.linked_target[i] > 255u)
            return Error::outside_map_field_width;
        if ((in.map_flags[i] & 4u) != 0)
            return Error::target_substitution;
        if ((in.map_flags[i] & 2u) != 0)
            return Error::carrier_target;
        if (in.linked_target[i] != 255u)
            return Error::linked_target;
        if (in.attacks[i].ps1_context_bit != 1u)
            return Error::wrong_direction_context;
        if (in.attacks[i].current_hp != in.current_hp[1u - i])
            return Error::inconsistent_pair;
        const auto& q = in.attacks[i].resolution;
        if (q.attacker_status_word != 0 || q.defender_status_word != 0 ||
            q.attacker_raw_flags != (i == 0 ? 0x0100u : 0u) || q.defender_raw_flags != 0 ||
            q.unsupported_effects != 0)
            return Error::non_neutral_context;
        // Reject the otherwise-supported threshold256 shortcut even on a miss.
        // Fixed-pair ordinary hits require a distinct natural-critical draw.
        if (q.attacker_raw_flags == 0 &&
            std::min(q.attacker_reaction, q.attacker_limit) == 255u &&
            std::min(q.defender_reaction, q.defender_limit) == 0u)
            return Error::unsupported_critical_profile;
        // Admission must not depend on a lucky miss or noncritical RNG draw.
        // Use the unchanged shared final arithmetic, including its minimum-one
        // damage rule and doubled cap, rather than duplicating those rules.
        sfc_reference::OrdinaryResult upper{};
        if (sfc_reference::evaluate_resolved_ordinary({
                sfc_reference::FinalProfile::observed_sfc_neutral_ordinary,
                in.attacks[i].core_damage, in.attacks[i].current_hp,
                true, false, true}, upper) != sfc_reference::Error::none)
            return Error::packet_rejected;
        if (upper.lethal || upper.before_hp_cap >= in.attacks[i].current_hp)
            return Error::potential_lethality;
    }
    const auto& a = in.attacks[0].resolution;
    const auto& b = in.attacks[1].resolution;
    if (a.attacker_reaction != b.defender_reaction ||
        a.attacker_limit != b.defender_limit ||
        a.defender_reaction != b.attacker_reaction ||
        a.defender_limit != b.attacker_limit)
        return Error::inconsistent_pair;
    return Error::none;
}
} // namespace

Error prepare(const Input& input, const r::RngState& before,
              Contract& output) noexcept {
    const auto error = admit(input);
    if (error != Error::none)
        return error;
    Contract next{};
    next.input = input;
    next.before = before;
    next.after = before;
    for (std::uint32_t i = 0; i < 2; ++i) {
        if (p::evaluate(input.attacks[i], next.after, next.generated[i]) != p::Error::none)
            return Error::packet_rejected;
    }
    // Redundant postcondition deliberately fails closed if packet arithmetic
    // ever changes; this profile never normalizes a kill or suppresses a counter.
    if (next.generated[0].arithmetic.lethal || next.generated[1].arithmetic.lethal ||
        next.generated[0].arithmetic.damage_result >= input.current_hp[1] ||
        next.generated[1].arithmetic.damage_result >= input.current_hp[0] ||
        ((next.generated[0].ps1_flags | next.generated[1].ps1_flags) & 8u) != 0)
        return Error::potential_lethality;
    next.commit_flags = {next.generated[0].ps1_flags, next.generated[1].ps1_flags};
    next.applied_damage = {next.generated[0].arithmetic.damage_result,
                          next.generated[1].arithmetic.damage_result};
    next.final_hp = {input.current_hp[0] - next.applied_damage[1],
                     input.current_hp[1] - next.applied_damage[0]};
    next.outgoing_attack_mask = 3u;
    next.outcome = Outcome::no_kill;
    output = next;
    return Error::none;
}
bool equal(const Contract& a, const Contract& b) noexcept {
    return same(a.input, b.input) && same(a.before, b.before) && same(a.after, b.after) &&
           same(a.generated[0], b.generated[0]) && same(a.generated[1], b.generated[1]) &&
           a.commit_flags == b.commit_flags && a.applied_damage == b.applied_damage &&
           a.final_hp == b.final_hp && a.outgoing_attack_mask == b.outgoing_attack_mask &&
           a.outcome == b.outcome;
}
Error validate(const Contract& contract) noexcept {
    Contract expected{};
    const auto error = prepare(contract.input, contract.before, expected);
    if (error != Error::none)
        return error;
    return equal(contract, expected) ? Error::none : Error::replay_mismatch;
}
Error validate_against(const Contract& contract, const Input& trusted_input,
                       const r::RngState& trusted_before) noexcept {
    if (!same(contract.input, trusted_input) || !same(contract.before, trusted_before))
        return Error::admission_mismatch;
    return validate(contract);
}
Error check_result_records(const Contract& contract, const ResultRecords& actual) noexcept {
    const auto error = validate(contract);
    if (error != Error::none)
        return error;
    if (actual.flags != contract.commit_flags)
        return Error::result_mismatch;
    for (std::uint32_t i = 0; i < 2; ++i)
        if (actual.damage[i] != contract.generated[i].arithmetic.damage_result)
            return Error::result_mismatch;
    return Error::none;
}
Error check_actor_hp(const Contract& contract, HpBoundary boundary,
                    const std::array<std::uint32_t, 2>& actual) noexcept {
    const auto error = validate(contract);
    if (error != Error::none)
        return error;
    if (boundary != HpBoundary::admitted_current && boundary != HpBoundary::committed_current)
        return Error::unknown_hp_boundary;
    const auto& expected = boundary == HpBoundary::admitted_current ?
                           contract.input.current_hp : contract.final_hp;
    return actual == expected ? Error::none : Error::hp_mismatch;
}
Error check_initial_descriptor_hp(const Contract& contract,
                                 const std::array<std::uint32_t, 2>& current,
                                 const std::array<std::uint32_t, 2>& maximum) noexcept {
    const auto error = validate(contract);
    if (error != Error::none)
        return error;
    return current == contract.input.current_hp && maximum == contract.input.maximum_hp ?
           Error::none : Error::hp_mismatch;
}
} // namespace srw3::saber_contract

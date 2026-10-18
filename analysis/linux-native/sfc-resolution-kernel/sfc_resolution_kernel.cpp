// Historical notice for pre-existing portions: SPDX-License-Identifier: MIT.
// That prior permission is retained, not revoked. The 2026-10-18 directional-v2
// additions are a private prototype and carry no new third-party permission.
// The historical notice does not grant MIT permission for those new additions.
#include "sfc_resolution_kernel.hpp"

#include <algorithm>

namespace srw3::sfc_resolution {
namespace {

bool valid_pointer(std::uint32_t pointer) noexcept {
    return pointer <= 126u && (pointer & 1u) == 0u;
}

// The caller has validated the pointer. Unsigned additions avoid any reliance
// on signed-negative bitwise arithmetic; +128 is the ring modulus.
std::uint16_t draw_unchecked(RngState& state) noexcept {
    const auto p = state.byte_pointer;
    const auto tap_a = ((p + 128u - 0x6eu) & 0x7eu) / 2u;
    const auto tap_b = ((p + 128u - 0x30u) & 0x7eu) / 2u;
    const auto raw = static_cast<std::uint16_t>(state.words[tap_a] ^ state.words[tap_b]);
    state.words[p / 2u] = raw;
    state.byte_pointer = (p + 2u) & 0x7eu;
    return raw;
}

Error validate(const Input& input, const RngState& state) noexcept {
    if (input.profile != Profile::sfc_ordinary_explicit_state_v1 &&
        input.profile != Profile::sfc_ordinary_directional_flags_v2)
        return Error::unknown_profile;
    if (input.neutral_evidence != NeutralEvidence::declared_neutral_fixture)
        return Error::undeclared_neutral_context;
    if (input.status_encoding != (input.profile == Profile::sfc_ordinary_explicit_state_v1
            ? StatusEncoding::sfc_raw_status_and_flag_words
            : StatusEncoding::sfc_status_and_critical_bit_projection_v2))
        return Error::unknown_status_encoding;
    if (input.adjusted_hit > 255u || input.attacker_reaction > 255u ||
        input.attacker_limit > 255u || input.defender_reaction > 255u ||
        input.defender_limit > 255u || input.attacker_status_word > 65535u ||
        input.defender_status_word > 65535u || input.attacker_raw_flags > 65535u ||
        input.defender_raw_flags > 65535u)
        return Error::outside_field_width;
    if ((input.attacker_status_word & ~0x4000u) != 0u ||
        input.defender_status_word != 0u)
        return Error::unsupported_status_bits;
    if ((input.attacker_raw_flags & ~0x0100u) != 0u ||
        (input.profile == Profile::sfc_ordinary_explicit_state_v1
            ? input.defender_raw_flags != 0u
            : (input.defender_raw_flags & ~0x0100u) != 0u))
        return Error::unsupported_raw_flags;
    if (input.unsupported_effects != 0u)
        return Error::unsupported_effects;
    if (!valid_pointer(state.byte_pointer))
        return Error::invalid_rng_pointer;
    return Error::none;
}

} // namespace

Error step_rng(RngState& state, RngDraw& output) noexcept {
    if (!valid_pointer(state.byte_pointer))
        return Error::invalid_rng_pointer;
    auto next = state;
    RngDraw result{};
    result.pointer_before = next.byte_pointer;
    result.raw_word = draw_unchecked(next);
    result.pointer_after = next.byte_pointer;
    state = next;
    output = result;
    return Error::none;
}

Error resolve_ordinary(const Input& input, RngState& state, Result& output) noexcept {
    const auto error = validate(input, state);
    if (error != Error::none)
        return error;

    auto next = state;
    Result result{};
    result.resolution_origin = ResolutionOrigin::sfc_explicit_rng_state;
    result.pointer_before = next.byte_pointer;
    result.heat = input.attacker_status_word == 0x4000u;
    // Even hit0/hit100..255 consumes this draw.
    result.hit_raw_word = draw_unchecked(next);
    result.draw_count = 1u;
    result.hit_remainder = result.hit_raw_word % 100u;
    result.hit = result.hit_remainder < input.adjusted_hit;

    if (!result.hit) {
        result.critical_origin = CriticalOrigin::skipped_on_miss;
    } else if (result.heat) {
        result.heat_applied = true;
        result.doubled = true;
        result.critical_origin = CriticalOrigin::heat_without_critical_draw;
    } else {
        const auto attacker = std::min(input.attacker_reaction, input.attacker_limit);
        const auto defender = std::min(input.defender_reaction, input.defender_limit);
        auto delta = attacker > defender ? attacker - defender : 0u;
        result.delta_before_half = delta;
        if (input.attacker_raw_flags == 0x0100u)
            delta /= 2u;
        result.effective_delta = delta;
        const auto threshold = delta + 1u;
        result.critical_threshold = threshold;
        if (threshold == 256u) {
            result.natural_critical = true;
            result.critical_origin = CriticalOrigin::threshold_wrap_without_critical_draw;
        } else {
            const auto raw = draw_unchecked(next);
            result.draw_count = 2u;
            result.critical_raw_word = raw;
            result.critical_low_byte = raw & 255u;
            result.natural_critical = *result.critical_low_byte < threshold;
            result.critical_origin = CriticalOrigin::raw_low_byte_comparison;
        }
        result.doubled = result.natural_critical;
    }

    result.pointer_after = next.byte_pointer;
    state = next;
    output = result;
    return Error::none;
}

} // namespace srw3::sfc_resolution

// Historical notice for pre-existing portions: SPDX-License-Identifier: MIT.
// That prior permission is retained, not revoked. The 2026-10-18 directional-v2
// additions are a private prototype and carry no new third-party permission.
// The historical notice does not grant MIT permission for those new additions.
#pragma once

#include <array>
#include <cstdint>
#include <optional>

// Pure explicit-state arithmetic. No game memory, runtime hooks, callbacks,
// platform RNG, seed/init policy, serialization, final damage, or HP writes.
namespace srw3::sfc_resolution {

enum class Error : std::uint32_t {
    none = 0,
    unknown_profile,
    undeclared_neutral_context,
    unknown_status_encoding,
    outside_field_width,
    unsupported_status_bits,
    unsupported_raw_flags,
    unsupported_effects,
    invalid_rng_pointer,
};

struct RngState {
    // The fixed-size/narrow type enforces exactly 64 u16 words. Callers must
    // validate a signed or wider external representation BEFORE narrowing.
    std::array<std::uint16_t, 64> words{};
    // Kept wide so invalid values are rejected, never silently masked.
    std::uint32_t byte_pointer = 0; // even 0..126, NOT a word index
};

struct RngDraw {
    std::uint16_t raw_word = 0;
    std::uint32_t pointer_before = 0;
    std::uint32_t pointer_after = 0;
};

// Exactly one ring update; both state and output remain unchanged on failure.
Error step_rng(RngState& state, RngDraw& output) noexcept;

enum class Profile : std::uint32_t {
    unknown = 0,
    sfc_ordinary_explicit_state_v1 = 1,
    // Same directional formula; validates and preserves defender0100 as a
    // known role flag that is not consumed by this attack direction.
    sfc_ordinary_directional_flags_v2 = 2,
};

enum class NeutralEvidence : std::uint32_t {
    unknown = 0,
    // Explicit caller declaration, not automatic proof of live eligibility.
    // Neutral except the two supported attacker modifiers below.
    declared_neutral_fixture = 1,
};

enum class StatusEncoding : std::uint32_t {
    unknown = 0,
    sfc_raw_status_and_flag_words = 1,
    // v2 only: status words remain raw; flag fields are explicitly the
    // source-backed direction-specific critical bit0100 projection.
    // Caller separately proves all other effects; never a neutral-mask fallback.
    sfc_status_and_critical_bit_projection_v2 = 2,
};

struct Input {
    Profile profile = Profile::unknown;
    NeutralEvidence neutral_evidence = NeutralEvidence::unknown;
    StatusEncoding status_encoding = StatusEncoding::unknown;
    // Wide scalars permit width checks. This is the already-adjusted u8
    // working hit, not display-clipped percent and not an unadjusted core.
    std::uint32_t adjusted_hit = 0; // 0..255
    std::uint32_t attacker_reaction = 0; // u8
    std::uint32_t attacker_limit = 0;    // u8, this attacker's own limit
    std::uint32_t defender_reaction = 0; // u8
    std::uint32_t defender_limit = 0;    // u8, this defender's own limit
    // Raw SFC status words, not PS1 layouts. v1 flags are raw restricted words;
    // v2 flags are the explicit critical-bit projection named by its encoding.
    // Attacker status4000 (heat) and critical bit0100 are supported.
    // The defender flag domain depends on the explicit profile below.
    std::uint32_t attacker_status_word = 0; // u16; allowed mask 0x4000
    std::uint32_t defender_status_word = 0; // u16; must be zero
    std::uint32_t attacker_raw_flags = 0;   // u16; allowed mask 0x0100
    std::uint32_t defender_raw_flags = 0;   // u16; v1 zero, v2 allowed mask0100
    std::uint32_t unsupported_effects = 0; // explicit declaration, must be zero
};

enum class ResolutionOrigin : std::uint32_t {
    unknown = 0,
    sfc_explicit_rng_state = 1,
};

enum class CriticalOrigin : std::uint32_t {
    unknown = 0,
    skipped_on_miss,
    heat_without_critical_draw,
    threshold_wrap_without_critical_draw,
    raw_low_byte_comparison,
};

struct Result {
    ResolutionOrigin resolution_origin = ResolutionOrigin::unknown;
    CriticalOrigin critical_origin = CriticalOrigin::unknown;
    bool hit = false;
    bool natural_critical = false;
    bool heat = false;         // whether the explicit input has status4000
    bool heat_applied = false; // heat && hit, not consumption/clearing policy
    bool doubled = false;     // hit && (natural_critical || heat_applied)
    std::uint32_t draw_count = 0; // total draws for THIS resolution: 1 or 2
    std::uint32_t pointer_before = 0;
    std::uint32_t pointer_after = 0;
    std::uint16_t hit_raw_word = 0;
    std::uint32_t hit_remainder = 0; // raw % 100
    // Absent on miss/heat: the critical calculation was skipped.
    std::optional<std::uint32_t> delta_before_half;
    std::optional<std::uint32_t> effective_delta;
    std::optional<std::uint32_t> critical_threshold; // 1..256, never u8-wrapped
    // Absent if no critical draw occurred, including guaranteed threshold256.
    std::optional<std::uint16_t> critical_raw_word;
    std::optional<std::uint32_t> critical_low_byte;
};

// Validate ALL input first, even fields skipped on miss/heat. Resolution uses
// a local state copy and publishes state/output only after success. This is a
// logical failure-atomic call, not a cross-thread or save/commit transaction.
Error resolve_ordinary(const Input& input, RngState& state, Result& output) noexcept;

} // namespace srw3::sfc_resolution

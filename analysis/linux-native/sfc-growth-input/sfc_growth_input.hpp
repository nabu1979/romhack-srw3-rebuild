// SPDX-License-Identifier: MIT
#pragma once

#include "sfc_prepared_input.hpp"
#include <cstddef>
#include <cstdint>

namespace srw3::sfc_growth_input {

enum class Profile : std::uint32_t {
    unknown = 0,
    // Explicit caller declaration; this module cannot establish game identity,
    // choose a growth table, or discover whether a status is neutral.
    observed_neutral_sfc_growth = 1,
};

// A borrowed, read-only host span. The caller owns its storage/lifetime and must
// supply readable bytes. Only ceil(displayed_level / 2) bytes are accessed.
// Null and insufficient spans are rejected; arbitrary dangling pointers cannot
// be diagnosed by a C++ span. No address is treated as a game/RAM address.
struct PackedGrowthSpan {
    const std::uint8_t* data;
    std::size_t size;
};

// Already selected SFC growth streams, named to avoid a positional table-group
// assumption. Each byte supplies the earlier high nibble, then the low nibble.
struct AbilityGrowthSpans {
    PackedGrowthSpan attack;
    PackedGrowthSpan piloting;
    PackedGrowthSpan accuracy;
    PackedGrowthSpan reaction;
    PackedGrowthSpan sp;
};

struct NeutralGrowthInput {
    Profile profile;
    // This boundary supports zero only. Unknown/non-neutral bits fail closed;
    // this is not a copied SFC or PS1 flag layout.
    std::uint32_t unsupported_special_flags;
    // 1..99 is this module's validated domain, not a claimed game level cap.
    std::uint32_t displayed_level;
    // Raw SFC step-zero bases, NOT the values displayed at level one.
    sfc_prepared_input::PilotValues raw_pilot;
    std::uint32_t raw_sp;
    AbilityGrowthSpans growth;
};

struct GrownPilotValues {
    // Directly usable as an ActorValues::pilot by the existing pure builder.
    sfc_prepared_input::PilotValues pilot;
    // Grown SP is retained separately; it is not one of the fourteen inputs.
    std::uint32_t sp;
};

enum class GrowthError : std::uint32_t {
    none = 0,
    unknown_profile,
    unsupported_special_flags,
    outside_validated_level_domain,
    invalid_raw_value,
    null_growth_span,
    insufficient_growth_span,
};

// Pure arithmetic: min(255, raw + first displayed_level nibble increments).
// Intuition is copied unchanged. All validation precedes reads/calculation;
// any failure leaves every output field unchanged. No allocation or I/O.
// No ID/pattern inference, level initialization, weapon stages, or game hook.
GrowthError build_grown_pilot(const NeutralGrowthInput& input,
                             GrownPilotValues& output) noexcept;

} // namespace srw3::sfc_growth_input

// SPDX-License-Identifier: MIT
#include "sfc_growth_input.hpp"

namespace srw3::sfc_growth_input {
namespace {
std::uint32_t grow(std::uint32_t base, PackedGrowthSpan span,
                   std::uint32_t level) noexcept {
    std::uint32_t value = base;
    for (std::uint32_t step = 0; step < level; ++step) {
        const auto packed = static_cast<std::uint32_t>(span.data[step / 2U]);
        const auto shift = (step % 2U == 0U) ? 4U : 0U;
        value += (packed >> shift) & 15U;
    }
    // At most 255 + 99 * 15 = 1740, so this cannot overflow uint32_t.
    return value > 255U ? 255U : value;
}
} // namespace

GrowthError build_grown_pilot(const NeutralGrowthInput& i,
                             GrownPilotValues& output) noexcept {
    if (i.profile != Profile::observed_neutral_sfc_growth) {
        return GrowthError::unknown_profile;
    }
    if (i.unsupported_special_flags != 0) {
        return GrowthError::unsupported_special_flags;
    }
    if (i.displayed_level < 1 || i.displayed_level > 99) {
        return GrowthError::outside_validated_level_domain;
    }
    if (i.raw_pilot.attack > 255 || i.raw_pilot.piloting > 255 ||
        i.raw_pilot.accuracy > 255 || i.raw_pilot.reaction > 255 ||
        i.raw_pilot.intuition > 255 || i.raw_sp > 255) {
        return GrowthError::invalid_raw_value;
    }
    const PackedGrowthSpan spans[] = {i.growth.attack, i.growth.piloting,
        i.growth.accuracy, i.growth.reaction, i.growth.sp};
    const auto needed = static_cast<std::size_t>((i.displayed_level + 1U) / 2U);
    for (const auto span : spans) {
        if (span.data == nullptr) {
            return GrowthError::null_growth_span;
        }
        if (span.size < needed) {
            return GrowthError::insufficient_growth_span;
        }
    }

    const GrownPilotValues grown{{
        grow(i.raw_pilot.attack, i.growth.attack, i.displayed_level),
        grow(i.raw_pilot.piloting, i.growth.piloting, i.displayed_level),
        grow(i.raw_pilot.accuracy, i.growth.accuracy, i.displayed_level),
        grow(i.raw_pilot.reaction, i.growth.reaction, i.displayed_level),
        i.raw_pilot.intuition,
    }, grow(i.raw_sp, i.growth.sp, i.displayed_level)};
    output = grown;
    return GrowthError::none;
}

} // namespace srw3::sfc_growth_input

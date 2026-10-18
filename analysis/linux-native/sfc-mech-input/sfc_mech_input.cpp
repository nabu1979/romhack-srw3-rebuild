// SPDX-License-Identifier: MIT
#include "sfc_mech_input.hpp"

namespace srw3::sfc_mech_input {
namespace {
std::uint32_t cap_byte(std::uint32_t value) noexcept {
    return value > 255U ? 255U : value;
}
} // namespace

MechError build_upgraded_unit(const NeutralMechInput& i,
                             sfc_prepared_input::UnitValues& output) noexcept {
    if (i.profile != Profile::observed_neutral_sfc_mech) {
        return MechError::unknown_profile;
    }
    if (i.parts != PartsState::explicitly_absent) {
        return MechError::unresolved_or_unsupported_parts;
    }
    if (i.special != SpecialState::explicitly_neutral) {
        return MechError::unresolved_or_unsupported_special;
    }
    if (i.raw_unit.armor_raw > 255U || i.raw_unit.limit > 255U) {
        return MechError::invalid_raw_value;
    }
    if (i.armor_stage > 7U || i.limit_stage > 7U) {
        return MechError::invalid_stage;
    }

    // Maximum intermediate values are 290 for armor and 325 for limit.
    const sfc_prepared_input::UnitValues upgraded{
        cap_byte(i.raw_unit.armor_raw + 5U * i.armor_stage),
        cap_byte(i.raw_unit.limit + 10U * i.limit_stage),
    };
    output = upgraded;
    return MechError::none;
}

} // namespace srw3::sfc_mech_input

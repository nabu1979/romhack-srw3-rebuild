// SPDX-License-Identifier: MIT
#pragma once

#include "sfc_prepared_input.hpp"
#include <cstdint>

namespace srw3::sfc_mech_input {

enum class Profile : std::uint32_t {
    unknown = 0,
    observed_neutral_sfc_mech = 1,
};

enum class PartsState : std::uint32_t {
    unresolved = 0,
    explicitly_absent = 1,
};

enum class SpecialState : std::uint32_t {
    unresolved = 0,
    explicitly_neutral = 1,
};

struct NeutralMechInput {
    // These tags are caller declarations, not proof of a live game mapping.
    Profile profile;
    PartsState parts;
    SpecialState special;
    // Unmodified SFC record bases. armor_raw is still in tens scale, NOT
    // displayed/effective PS1 armor or an already upgraded/parts-added value.
    sfc_prepared_input::UnitValues raw_unit;
    // Already selected and decoded SFC machine stages, each 0..7.
    // No weapon stage, packed-state decoder, or menu purchase is supported.
    std::uint32_t armor_stage;
    std::uint32_t limit_stage;
};

enum class MechError : std::uint32_t {
    none = 0,
    unknown_profile,
    unresolved_or_unsupported_parts,
    unresolved_or_unsupported_special,
    invalid_raw_value,
    invalid_stage,
};

// Pure arithmetic only: armor=min(255,raw+5*stage), limit=min(255,raw+10*stage).
// Every failure preserves all output fields. Success also supports output
// aliasing input.raw_unit: all validation and calculations precede assignment.
// No ID/parts/status inference, allocation, I/O, RAM access, or game hook.
MechError build_upgraded_unit(const NeutralMechInput& input,
                             sfc_prepared_input::UnitValues& output) noexcept;

} // namespace srw3::sfc_mech_input

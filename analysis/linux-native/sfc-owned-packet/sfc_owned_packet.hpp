// SPDX-License-Identifier: MIT
#pragma once
#include "../sfc-resolution-kernel/sfc_resolution_kernel.hpp"
#include "../sfc-core/sfc_core.hpp"
namespace srw3::sfc_owned_packet {
enum class Profile { unknown=0, explicit_neutral_normal_attack=1 };
enum class Error { none, unknown_profile, unsupported_context, outside_core_domain,
                   outside_hp_domain, resolution_rejected, final_rejected };
struct Input {
    Profile profile=Profile::unknown;
    sfc_resolution::Input resolution{};
    std::uint32_t core_damage=0;
    std::uint32_t current_hp=0;
    // Only PS1 result-record bit0; no existing hit/critical/kill/action flags.
    std::uint32_t ps1_context_bit=0;
};
struct Packet {
    sfc_resolution::Result resolution{};
    sfc_reference::OrdinaryResult arithmetic{};
    std::uint32_t ps1_flags=0;
};
// Only an explicit neutral NORMAL attack, not defend/evade/linked/special.
// Caller proves live eligibility. No policy selection, RAM writes or HP commit.
// Both RNG and output are unchanged on any failure.
Error evaluate(const Input&,sfc_resolution::RngState&,Packet&) noexcept;
}

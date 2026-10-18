#pragma once
#include "../sfc-owned-packet/sfc_owned_packet.hpp"
// Private authored prototype; no new third-party license grant.
// Pure value contract only. Caller declarations are not live-state proof.
namespace srw3::sfc_one_sided {
enum class Response { unknown=0, source_policy00_all_range_rejected=1 };
enum class Error { none, response, context, packet };
struct Input {
    Response response=Response::unknown;
    sfc_owned_packet::Input attack{};
    // Explicit declarations tied to the source-qualified initial-role profile.
    unsigned enemy_policy=0xffffffffu;
    bool neutral_response_proven=false;
    bool all_mounts_out_of_range=false;
    bool resource_unavailable_candidate=false;
};
struct Output {
    sfc_owned_packet::Packet primary{};
    unsigned sfc_response_flag=0;
    unsigned secondary_ps1_flags=0,secondary_damage=0,secondary_draws=0;
    bool runtime_ready=false;
};
// SFC D15D..D1B1 skips counter resolution for response0400, including lethal
// primary outcomes. It must not generate then discard a counter RNG packet.
// No guest memory, resource writer, state restore or publication is performed.
Error evaluate(const Input&,sfc_resolution::RngState&,Output&) noexcept;
}

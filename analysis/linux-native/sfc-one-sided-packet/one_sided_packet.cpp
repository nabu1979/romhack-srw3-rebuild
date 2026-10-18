#include "one_sided_packet.hpp"
namespace srw3::sfc_one_sided {
Error evaluate(const Input& in,sfc_resolution::RngState& rng,Output& out) noexcept {
    if(in.response!=Response::source_policy00_all_range_rejected)return Error::response;
    if(in.enemy_policy!=0||!in.neutral_response_proven||!in.all_mounts_out_of_range||in.resource_unavailable_candidate)return Error::context;
    // This profile excludes special/status action changes that could replace0400
    // with0C00; those require a separately reviewed schedule.
    if(in.attack.resolution.attacker_status_word!=0||in.attack.resolution.defender_status_word!=0||in.attack.resolution.unsupported_effects!=0)return Error::context;
    auto next_rng=rng;Output next{};
    if(sfc_owned_packet::evaluate(in.attack,next_rng,next.primary)!=sfc_owned_packet::Error::none)return Error::packet;
    next.sfc_response_flag=0x0400;
    // Proposed no-secondary publication values. Live PS1 FB/caller ownership is
    // not established by this pure function. Never copy SFC0400 as PS1 bits.
    rng=next_rng;out=next;return Error::none;
}
}

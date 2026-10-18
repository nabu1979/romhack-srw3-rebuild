// SPDX-License-Identifier: MIT
#include "sfc_owned_packet.hpp"
namespace srw3::sfc_owned_packet {
Error evaluate(const Input& in,sfc_resolution::RngState& rng,Packet& out) noexcept {
    if(in.profile!=Profile::explicit_neutral_normal_attack)return Error::unknown_profile;
    if(in.ps1_context_bit>1u)return Error::unsupported_context;
    if(in.core_damage>10200u)return Error::outside_core_domain;
    if(in.current_hp>65535u)return Error::outside_hp_domain;
    auto next_rng=rng;
    Packet next{};
    if(sfc_resolution::resolve_ordinary(in.resolution,next_rng,next.resolution)!=sfc_resolution::Error::none)
        return Error::resolution_rejected;
    const sfc_reference::ResolvedOrdinaryInput final{
        sfc_reference::FinalProfile::observed_sfc_neutral_ordinary,
        in.core_damage,in.current_hp,next.resolution.hit,false,next.resolution.doubled};
    if(sfc_reference::evaluate_resolved_ordinary(final,next.arithmetic)!=sfc_reference::Error::none)
        return Error::final_rejected;
    next.ps1_flags=in.ps1_context_bit | (next.resolution.hit?2u:0u) |
        (next.resolution.natural_critical?4u:0u) | (next.arithmetic.lethal?8u:0u);
    rng=next_rng;out=next;
    return Error::none;
}
}

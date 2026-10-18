// SPDX-License-Identifier: MIT
// Separate executable: real RNG kernel, deliberately failing finalizer double.
#include "sfc_owned_packet.hpp"
#include <array>
#include <cstring>
#include <cstdlib>
#include <iostream>
static unsigned calls=0;
namespace srw3::sfc_reference {
Error evaluate_resolved_ordinary(const ResolvedOrdinaryInput& i,OrdinaryResult& out) noexcept {
 ++calls;if(!i.hit||!i.doubled||i.defend)std::abort();
 out={17,true,34,34,34,true,65535};return Error::outside_final_domain;
}}
int main(){
 using namespace srw3;sfc_owned_packet::Input i{};i.profile=sfc_owned_packet::Profile::explicit_neutral_normal_attack;
 i.resolution.profile=sfc_resolution::Profile::sfc_ordinary_explicit_state_v1;
 i.resolution.neutral_evidence=sfc_resolution::NeutralEvidence::declared_neutral_fixture;
 i.resolution.status_encoding=sfc_resolution::StatusEncoding::sfc_raw_status_and_flag_words;
 i.resolution.adjusted_hit=100;i.core_damage=325;i.current_hp=900;
 sfc_resolution::RngState rng{};sfc_owned_packet::Packet out{};out.ps1_flags=123456u;
 auto before=rng;std::array<unsigned char,sizeof out> bytes{};std::memcpy(bytes.data(),&out,sizeof out);
 auto advance=rng;sfc_resolution::Result rr{};
 if(sfc_resolution::resolve_ordinary(i.resolution,advance,rr)!=sfc_resolution::Error::none||advance.byte_pointer!=4u)std::abort();
 if(sfc_owned_packet::evaluate(i,rng,out)!=sfc_owned_packet::Error::final_rejected)std::abort();
 if(calls!=1u||rng.words!=before.words||rng.byte_pointer!=before.byte_pointer||std::memcmp(bytes.data(),&out,sizeof out)!=0)std::abort();
 std::cout<<"PASS finalizer failure after two RNG draws: caller RNG and complete output unchanged\n";
}

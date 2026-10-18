// SPDX-License-Identifier: MIT
#include "../sfc-rng-wire/sfc_rng_wire.hpp"
#include "../sfc-owned-packet/sfc_owned_packet.hpp"
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
#include <vector>
int main(int argc,char**argv){
 if(argc!=2)return 2;
 using namespace srw3;
 const char* names[]={"ordinary_hits","both_critical","both_miss"};
 const unsigned dmg[3][2]={{325,357},{650,714},{0,0}};
 const unsigned ptr[3][2]={{4,8},{4,8},{2,4}};
 for(unsigned n=0;n<3;++n){
  std::ifstream f(std::string(argv[1])+"/"+names[n]+".rng",std::ios::binary);
  if(!f)throw std::runtime_error("missing fixture");
  std::vector<std::uint8_t>b((std::istreambuf_iterator<char>(f)),{});
  sfc_resolution::RngState rng{};
  if(sfc_rng_wire::decode(b.data(),b.size(),rng)!=sfc_rng_wire::Error::none)throw std::runtime_error("wire decode");
  for(unsigned side=0;side<2;++side){
   sfc_owned_packet::Input in{};
   in.profile=sfc_owned_packet::Profile::explicit_neutral_normal_attack;
   in.current_hp=side?800:900;in.core_damage=side?357:325;
   auto&r=in.resolution;r.profile=sfc_resolution::Profile::sfc_ordinary_explicit_state_v1;
   r.neutral_evidence=sfc_resolution::NeutralEvidence::declared_neutral_fixture;
   r.status_encoding=sfc_resolution::StatusEncoding::sfc_raw_status_and_flag_words;
   r.adjusted_hit=side?86:99;r.attacker_reaction=side?54:59;r.defender_reaction=side?59:54;
   r.attacker_limit=side?105:115;r.defender_limit=side?115:105;r.attacker_raw_flags=side?0:0x100;
   sfc_owned_packet::Packet out{};
   if(sfc_owned_packet::evaluate(in,rng,out)!=sfc_owned_packet::Error::none)throw std::runtime_error("evaluate");
   if(out.arithmetic.damage_result!=dmg[n][side]||rng.byte_pointer!=ptr[n][side])throw std::runtime_error("expected mismatch");
   std::cout<<names[n]<<" side="<<side<<" damage="<<out.arithmetic.damage_result<<" flags="<<out.ps1_flags<<" pointer="<<rng.byte_pointer<<"\n";
  }
 }
}

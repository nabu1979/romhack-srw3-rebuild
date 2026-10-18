// SPDX-License-Identifier: MIT
#include "sfc_owned_packet.hpp"
#include <array>
#include <cstdlib>
#include <cstring>
#include <iostream>
using namespace srw3;
static unsigned checks=0;
static void check(bool b){++checks;if(!b){std::cerr<<"failed check "<<checks<<'\n';std::exit(1);}}
static sfc_owned_packet::Input input(){
 sfc_owned_packet::Input i{};
 i.profile=sfc_owned_packet::Profile::explicit_neutral_normal_attack;
 i.resolution.profile=sfc_resolution::Profile::sfc_ordinary_explicit_state_v1;
 i.resolution.neutral_evidence=sfc_resolution::NeutralEvidence::declared_neutral_fixture;
 i.resolution.status_encoding=sfc_resolution::StatusEncoding::sfc_raw_status_and_flag_words;
 i.resolution.adjusted_hit=99;i.resolution.attacker_reaction=59;i.resolution.attacker_limit=115;
 i.resolution.defender_reaction=54;i.resolution.defender_limit=105;i.resolution.attacker_raw_flags=256;
 i.core_damage=325;i.current_hp=900;return i;
}
static bool same(const sfc_resolution::RngState&a,const sfc_resolution::RngState&b){return a.words==b.words&&a.byte_pointer==b.byte_pointer;}
int main(){
 for(unsigned seed=0;seed<32;++seed)for(unsigned hp: {0u,1u,324u,325u,650u,900u,65535u})
 for(unsigned core:{0u,1u,325u,357u,10200u})for(unsigned hit:{0u,1u,99u,100u,255u})for(unsigned heat:{0u,16384u}){
  auto i=input();i.current_hp=hp;i.core_damage=core;i.resolution.adjusted_hit=hit;i.resolution.attacker_status_word=heat;i.ps1_context_bit=seed&1u;
  sfc_resolution::RngState r{};r.byte_pointer=(seed*4u)&126u;
  for(unsigned x=0;x<64;++x)r.words[x]=static_cast<std::uint16_t>((x+1u)*4093u+seed*511u);
  auto reference=r;sfc_resolution::Result rr{};check(sfc_resolution::resolve_ordinary(i.resolution,reference,rr)==sfc_resolution::Error::none);
  sfc_reference::OrdinaryResult ff{};check(sfc_reference::evaluate_resolved_ordinary({sfc_reference::FinalProfile::observed_sfc_neutral_ordinary,core,hp,rr.hit,false,rr.doubled},ff)==sfc_reference::Error::none);
  sfc_owned_packet::Packet p{};check(sfc_owned_packet::evaluate(i,r,p)==sfc_owned_packet::Error::none);
  check(same(r,reference));check(p.arithmetic.damage_result==ff.damage_result);check(p.arithmetic.lethal==ff.lethal);
  check(p.resolution.draw_count==rr.draw_count);check(p.resolution.hit==rr.hit);check(p.resolution.natural_critical==rr.natural_critical);
  check(p.ps1_flags==((seed&1u)|(rr.hit?2u:0u)|(rr.natural_critical?4u:0u)|(ff.lethal?8u:0u)));
  check(p.resolution.resolution_origin==rr.resolution_origin&&p.resolution.critical_origin==rr.critical_origin&&p.resolution.heat==rr.heat&&p.resolution.heat_applied==rr.heat_applied&&p.resolution.doubled==rr.doubled&&p.resolution.pointer_before==rr.pointer_before&&p.resolution.pointer_after==rr.pointer_after&&p.resolution.hit_raw_word==rr.hit_raw_word&&p.resolution.hit_remainder==rr.hit_remainder&&p.resolution.delta_before_half==rr.delta_before_half&&p.resolution.effective_delta==rr.effective_delta&&p.resolution.critical_threshold==rr.critical_threshold&&p.resolution.critical_raw_word==rr.critical_raw_word&&p.resolution.critical_low_byte==rr.critical_low_byte);
  check(p.arithmetic.after_defend==ff.after_defend&&p.arithmetic.hit_stages_present==ff.hit_stages_present&&p.arithmetic.after_double==ff.after_double&&p.arithmetic.before_hp_cap==ff.before_hp_cap&&p.arithmetic.sfc_reference_flags==ff.sfc_reference_flags);
  check((p.ps1_flags&~15u)==0u);check(!p.resolution.hit?(!p.arithmetic.lethal&&p.arithmetic.damage_result==0u):true);
 }
 // Compare every trace field in addition to flags in the composition loop.
 // Literal known outcomes: zero ring draws zero, natural critical succeeds.
 auto i=input();sfc_resolution::RngState r{};sfc_owned_packet::Packet p{};
 check(sfc_owned_packet::evaluate(i,r,p)==sfc_owned_packet::Error::none);check(p.ps1_flags==6u&&p.arithmetic.damage_result==650u&&p.resolution.draw_count==2u);
 i.resolution.attacker_status_word=16384;r={};check(sfc_owned_packet::evaluate(i,r,p)==sfc_owned_packet::Error::none);check(p.ps1_flags==2u&&p.arithmetic.damage_result==650u&&p.resolution.draw_count==1u);
 i.resolution.adjusted_hit=0;r={};check(sfc_owned_packet::evaluate(i,r,p)==sfc_owned_packet::Error::none);check(p.ps1_flags==0u&&p.arithmetic.damage_result==0u&&p.resolution.draw_count==1u);
 i=input();i.ps1_context_bit=1;i.resolution.attacker_reaction=255;i.resolution.attacker_limit=255;i.resolution.defender_reaction=0;i.resolution.attacker_raw_flags=0;r={};
 check(sfc_owned_packet::evaluate(i,r,p)==sfc_owned_packet::Error::none);check(p.ps1_flags==7u&&p.arithmetic.damage_result==650u&&p.resolution.draw_count==1u&&p.resolution.critical_threshold==256u&&!p.resolution.critical_raw_word.has_value());
 for(unsigned kind=0;kind<7;++kind){i=input();r={};p.ps1_flags=123456u;
  switch(kind){case 0:i.profile=sfc_owned_packet::Profile::unknown;break;case 1:i.ps1_context_bit=2;break;case 2:i.core_damage=10201;break;case 3:i.current_hp=65536;break;case 4:i.resolution.unsupported_effects=1;break;case 5:r.byte_pointer=1;break;default:i.resolution.adjusted_hit=256;}
  auto oldr=r;std::array<unsigned char,sizeof p> old{};std::memcpy(old.data(),&p,sizeof p);
  check(sfc_owned_packet::evaluate(i,r,p)!=sfc_owned_packet::Error::none);check(same(oldr,r));check(std::memcmp(old.data(),&p,sizeof p)==0);
 }
 std::cout<<"PASS "<<checks<<" checks; 11200 synthetic compositions; 7 rejects\n";
}

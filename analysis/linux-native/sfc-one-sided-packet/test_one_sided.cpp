#include "one_sided_packet.hpp"
#include <cassert>
#include <cstdio>
#include <tuple>
using namespace srw3;
static auto resolution_tuple(const sfc_resolution::Result& r){return std::tie(r.resolution_origin,r.critical_origin,r.hit,r.natural_critical,r.heat,r.heat_applied,r.doubled,r.draw_count,r.pointer_before,r.pointer_after,r.hit_raw_word,r.hit_remainder,r.delta_before_half,r.effective_delta,r.critical_threshold,r.critical_raw_word,r.critical_low_byte);}
static auto arithmetic_tuple(const sfc_reference::OrdinaryResult& r){return std::tie(r.after_defend,r.hit_stages_present,r.after_double,r.before_hp_cap,r.damage_result,r.lethal,r.sfc_reference_flags);}
static bool equal_packet(const sfc_owned_packet::Packet& a,const sfc_owned_packet::Packet& b){return a.ps1_flags==b.ps1_flags&&resolution_tuple(a.resolution)==resolution_tuple(b.resolution)&&arithmetic_tuple(a.arithmetic)==arithmetic_tuple(b.arithmetic);}
static bool equal_output(const sfc_one_sided::Output& a,const sfc_one_sided::Output& b){return equal_packet(a.primary,b.primary)&&std::tie(a.sfc_response_flag,a.secondary_ps1_flags,a.secondary_damage,a.secondary_draws,a.runtime_ready)==std::tie(b.sfc_response_flag,b.secondary_ps1_flags,b.secondary_damage,b.secondary_draws,b.runtime_ready);}
int main(){unsigned checks=0;
 for(unsigned seed=0;seed<1024;++seed)for(unsigned hp:{1u,800u,2000u})for(unsigned hit:{0u,50u,100u}){
  sfc_resolution::RngState rng{};for(unsigned j=0;j<64;++j)rng.words[j]=static_cast<unsigned short>(seed*31+j*997);rng.byte_pointer=2*(seed%64);
  auto baseline_rng=rng; sfc_one_sided::Input in{};in.response=sfc_one_sided::Response::source_policy00_all_range_rejected;in.enemy_policy=0;in.neutral_response_proven=true;in.all_mounts_out_of_range=true;
  in.attack.profile=sfc_owned_packet::Profile::explicit_neutral_normal_attack;in.attack.core_damage=725;in.attack.current_hp=hp;in.attack.ps1_context_bit=0;
  auto& r=in.attack.resolution;r.profile=sfc_resolution::Profile::sfc_ordinary_explicit_state_v1;r.neutral_evidence=sfc_resolution::NeutralEvidence::declared_neutral_fixture;r.status_encoding=sfc_resolution::StatusEncoding::sfc_raw_status_and_flag_words;r.adjusted_hit=hit;r.attacker_reaction=80;r.attacker_limit=120;r.defender_reaction=59;r.defender_limit=115;
  sfc_owned_packet::Packet primary{};assert(sfc_owned_packet::evaluate(in.attack,baseline_rng,primary)==sfc_owned_packet::Error::none);
  sfc_one_sided::Output out{};assert(sfc_one_sided::evaluate(in,rng,out)==sfc_one_sided::Error::none);++checks;
  assert(rng.words==baseline_rng.words&&rng.byte_pointer==baseline_rng.byte_pointer);++checks;
  assert(equal_packet(out.primary,primary));++checks;
  assert(out.secondary_draws==0&&out.secondary_damage==0&&out.secondary_ps1_flags==0&&out.sfc_response_flag==0x400&&!out.runtime_ready);++checks;
  const auto saved=rng;const auto prior=out;
  for(unsigned bad=0;bad<7;++bad){auto broken=in;switch(bad){case 0:broken.response=sfc_one_sided::Response::unknown;break;case 1:broken.enemy_policy=0x40;break;case 2:broken.neutral_response_proven=false;break;case 3:broken.all_mounts_out_of_range=false;break;case 4:broken.resource_unavailable_candidate=true;break;case 5:broken.attack.resolution.attacker_status_word=0x4000;break;case 6:broken.attack.resolution.profile=sfc_resolution::Profile::unknown;break;}
   assert(sfc_one_sided::evaluate(broken,rng,out)!=sfc_one_sided::Error::none);assert(rng.words==saved.words&&rng.byte_pointer==saved.byte_pointer&&equal_output(out,prior));++checks;
  }
 }
 std::printf("checks=%u\n",checks);
}

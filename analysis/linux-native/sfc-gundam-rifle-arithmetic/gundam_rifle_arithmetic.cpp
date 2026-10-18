#include "gundam_rifle_arithmetic.hpp"
namespace srw3::gundam_rifle_arithmetic {
Error evaluate_declared(const std::vector<std::uint8_t>& rom,
 const std::vector<std::uint8_t>& boot,const source::Request& request,
 const source::LiveFacts& facts,const source::AdmissionMoment& moment, const ResolutionDeclarations& declarations,
 sfc_resolution::RngState& rng,Output& out) {
 if(!declarations.player_critical_halving_explicitly_absent||!declarations.no_hit_adjustment_explicitly_confirmed)return Error::unresolved_modifier;
 source::SourceAudit s{};
 if(source::decode_sources(rom,boot,request,s)!=source::Error::none)return Error::source;
 source::Qualification q{};
 if(source::qualify_subset(rom,boot,request,facts,moment,q)!=source::Error::none)return Error::qualification;
 if(!q.subset_checked()||!s.enemy_initial_role.source_authenticated()||s.enemy_initial_role.policy_low_bits()!=0)return Error::qualification;
 for(const auto& mount:s.enemy.sfc_mounts)if(facts.distance_map_value<=mount.range_upper)return Error::range;
 // Qualification currently restricts both machine stages to zero. Use raw
 // source bases once, never PS1 stats or already-grown values as new bases.
 for(const auto x:facts.player.machine_stages)if(x)return Error::qualification;
 for(const auto x:facts.enemy.machine_stages)if(x)return Error::qualification;
 const sfc_prepared_input::NeutralSfcInput input{
  sfc_prepared_input::Profile::observed_neutral_sfc_values,
  {q.player_growth().pilot,s.player.raw_unit,facts.player.morale},
  {q.enemy_growth().pilot,s.enemy.raw_unit,facts.enemy.morale},s.player.weapon_base,
  {sfc_prepared_input::TerrainResolution::explicit_sfc_coefficients,
   s.rifle.space_percent,s.player_space.joint_percent,s.enemy.space.joint_percent,
   s.tile.damage_percent,s.tile.hit_percent},s.enemy.space.size_percent};
 Output next{};
 if(sfc_prepared_input::build_prepared_input(input,next.prepared)!=sfc_prepared_input::BuildError::none)return Error::prepare;
 if(sfc_reference::evaluate_prepared_core(next.prepared,next.core)!=sfc_reference::Error::none)return Error::core;
 sfc_one_sided::Input p{};
 p.response=sfc_one_sided::Response::source_policy00_all_range_rejected;
 p.enemy_policy=0;p.neutral_response_proven=true;p.all_mounts_out_of_range=true;
 p.attack.profile=sfc_owned_packet::Profile::explicit_neutral_normal_attack;
 p.attack.core_damage=next.core.damage_core;p.attack.current_hp=facts.enemy.hp;
 p.attack.ps1_context_bit=0;
 auto& r=p.attack.resolution;
 r.profile=sfc_resolution::Profile::sfc_ordinary_directional_flags_v2;
 r.defender_raw_flags=s.enemy_initial_role.critical_halving()?0x0100u:0u;
 r.neutral_evidence=sfc_resolution::NeutralEvidence::declared_neutral_fixture;
 r.status_encoding=sfc_resolution::StatusEncoding::sfc_status_and_critical_bit_projection_v2;
 r.adjusted_hit=next.core.hit_core;r.attacker_reaction=q.player_growth().pilot.reaction;
 r.attacker_limit=s.player.raw_unit.limit;r.defender_reaction=q.enemy_growth().pilot.reaction;
 r.defender_limit=s.enemy.raw_unit.limit;
 auto next_rng=rng;
 if(sfc_one_sided::evaluate(p,next_rng,next.packet)!=sfc_one_sided::Error::none)return Error::packet;
 rng=next_rng;out=next;return Error::none;
}
}

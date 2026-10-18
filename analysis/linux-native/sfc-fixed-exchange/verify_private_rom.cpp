// SPDX-License-Identifier: MIT
#include "fixed_exchange.hpp"
#include "sha256.hpp"
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>

namespace {
using namespace fixed_exchange;
std::vector<std::uint8_t> load(const char* path) {
    std::ifstream stream(path,std::ios::binary|std::ios::ate);
    detail::require(stream.is_open(),"Cannot open private input for reading");
    detail::require(stream.tellg()==static_cast<std::streamoff>(rom_size),"Unsupported ROM size");
    std::vector<std::uint8_t> bytes(rom_size);
    stream.seekg(0);
    stream.read(reinterpret_cast<char*>(bytes.data()),static_cast<std::streamsize>(bytes.size()));
    detail::require(static_cast<bool>(stream),"Private input read failed");
    return bytes;
}
void pilot(const srw3::sfc_prepared_input::PilotValues& p) {
    std::cout<<"{\"attack\":"<<p.attack<<",\"piloting\":"<<p.piloting<<",\"accuracy\":"<<p.accuracy
             <<",\"reaction\":"<<p.reaction<<",\"intuition\":"<<p.intuition<<"}";
}
void unit(const srw3::sfc_prepared_input::UnitValues& u) {
    std::cout<<"{\"armor_raw\":"<<u.armor_raw<<",\"limit\":"<<u.limit<<"}";
}
void actor(const Actor& a) {
    const auto& s=a.selected;
    std::cout<<"{\"ps1\":{\"robot\":"<<s.ps1_robot<<",\"pilot\":"<<s.ps1_pilot<<",\"weapon\":"<<s.ps1_weapon
             <<"},\"sfc\":{\"unit\":"<<s.unit_id<<",\"pilot_aliases\":["<<s.pilot_id;
    if(s.pilot_alias!=s.pilot_id) std::cout<<","<<s.pilot_alias;
    std::cout<<"],\"weapon\":"<<s.weapon_id<<"},\"source_record_offsets\":{\"pilot\":"<<a.pilot_record
             <<",\"unit\":"<<a.unit_record<<",\"weapon\":"<<a.weapon_record<<"},\"level\":"<<s.level
             <<",\"morale\":"<<s.morale<<",\"growth_terms\":"<<s.level<<",\"raw_pilot\":";
    pilot(a.raw_pilot);std::cout<<",\"raw_sp\":"<<a.raw_sp<<",\"grown_pilot\":";pilot(a.grown.pilot);
    std::cout<<",\"grown_sp\":"<<a.grown.sp<<",\"raw_unit\":";unit(a.raw_unit);
    std::cout<<",\"upgraded_unit\":";unit(a.unit);
    std::cout<<",\"armor_stage\":0,\"limit_stage\":0,\"weapon_base_power\":"<<a.weapon.power_tens*10
             <<",\"weapon_accuracy_unsigned\":"<<a.weapon.accuracy_unsigned<<",\"space_ranks\":{\"pilot\":"
             <<a.pilot_rank<<",\"unit\":"<<a.unit_rank<<",\"weapon\":"<<a.weapon_rank<<"},\"joint_percent\":"
             <<a.joint_percent<<",\"weapon_percent\":"<<a.weapon_percent<<",\"size_percent\":"<<a.size_percent<<"}";
}
void exchange_json(const Exchange& e) {
    const auto& p=e.prepared;
    std::cout<<"{\"prepared\":{\"pilot_attack_scaled\":"<<p.pilot_attack_scaled
             <<",\"weapon_base_power\":"<<p.weapon_base_power<<",\"weapon_terrain_percent\":"<<p.weapon_terrain_percent
             <<",\"attack_terrain_percent\":"<<p.attack_terrain_percent<<",\"attack_morale\":"<<p.attack_morale
             <<",\"defense_value\":"<<p.defense_value<<",\"defense_terrain_percent\":"<<p.defense_terrain_percent
             <<",\"defense_morale\":"<<p.defense_morale<<",\"tile_damage_percent\":"<<p.tile_damage_percent
             <<",\"weapon_accuracy\":"<<p.weapon_accuracy<<",\"attacker_accuracy\":"<<p.attacker_accuracy
             <<",\"defender_evasion\":"<<p.defender_evasion<<",\"size_percent\":"<<p.size_percent
             <<",\"tile_hit_percent\":"<<p.tile_hit_percent<<"},\"damage_core\":"<<e.core.damage_core
             <<",\"hit_core\":"<<e.core.hit_core<<",\"final_damage\":null,\"final_flags\":null,\"hit_miss\":null}";
}
}
int main(int argc,char** argv) {
    if(argc!=2) {std::cerr<<"Usage: verify-private-rom OWNED_SFC_ROM\n";return 2;}
    try {
        const auto bytes=load(argv[1]);
        const auto result=fixed_exchange::verify(bytes);
        fixed_exchange::detail::require(sha256(load(argv[1]))==rom_sha256,"Private input changed during verification");
        // Historical results are comparison targets only, never preparation inputs.
        fixed_exchange::detail::require(result.exchanges[0].core.damage_core==325 &&
            result.exchanges[0].core.hit_core==99 && result.exchanges[1].core.damage_core==357 &&
            result.exchanges[1].core.hit_core==86,"Derived cores differ from historical comparison targets");
        std::cout<<"{\"schema_version\":1,\"scope\":\"conditional_offline_selected_core_comparison\","
                 <<"\"source_sha256\":\""<<rom_sha256<<"\",\"source_bytes\":"<<rom_size
                 <<",\"source_unchanged\":true,\"not_live_hook\":true,\"historical_core_comparison_pass\":true,"
                 <<"\"weapon_upgrades_excluded\":true,\"final_rules_proven\":false,\"rng_proven\":false,"
                 <<"\"shield_mapping_proven\":false,\"game_or_save_writes\":0,\"game_runs\":0,"
                 <<"\"live_observers\":0,\"terrain\":{\"semantic\":\"space\",\"sfc_slot\":1,"
                 <<"\"ps1_slot\":3,\"sfc_exact_class\":null,\"sfc_candidate_classes\":[24,36,37,38],"
                 <<"\"semantic_scope\":\"documented_original_scenario0_tileset2_only\","
                 <<"\"label_and_producer_proof\":\"historical_literature_not_reexecuted\","
                 <<"\"tile_hit_percent\":"<<result.tile.hit<<",\"tile_damage_percent\":"<<result.tile.damage
                 <<"},\"assumptions\":[\"selected_one_call_PS1_tuple_and_levels\","
                 <<"\"preconfirmation_zero_machine_stages_absent_parts_variant0\","
                 <<"\"neutral_stat_preparation_only_not_neutral_final_rules\","
                 <<"\"same_documented_space_environment_on_both_sides\"],\"actors\":[";
        actor(result.actors[0]);std::cout<<",";actor(result.actors[1]);std::cout<<"],\"exchanges\":[";
        exchange_json(result.exchanges[0]);std::cout<<",";exchange_json(result.exchanges[1]);std::cout<<"]}\n";
    }catch(const std::exception& e) {std::cerr<<"Verification rejected: "<<e.what()<<"\n";return 1;}
}

#include "gundam_rifle_test_seam.hpp"
#include "test_support.hpp"
#include <cstring>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <type_traits>
namespace g=srw3::gundam_rifle_source;
namespace t=test_support;
unsigned checks=0U;
void check(bool yes,const char* message) { ++checks; if(!yes) throw std::runtime_error(message); }
template<class F> void unchanged(g::Error expected,F call) {
    g::test_only::SyntheticAudit out{};
    check(g::test_only::parse_synthetic(t::rom(),t::boot(),t::request(),out)==g::Error::none,"sentinel parse");
    std::array<unsigned char,sizeof(out)> old{}; std::memcpy(old.data(),&out,sizeof(out));
    check(call(out)==expected,"wrong error"); check(std::memcmp(old.data(),&out,sizeof(out))==0,"failure output changed");
}
void parse_tests() {
    const auto original=t::rom(), boot=t::boot(); auto r=original,b=boot;
    g::test_only::SyntheticAudit out{};
    check(g::test_only::parse_synthetic(r,b,t::request(),out)==g::Error::none,"synthetic parse");
    check(out.values.player.authenticated_boot_revision==g::mapping::Ps1SourceRevision::unknown,"synthetic authentication leakage");
    check(out.values.enemy.pilot_aliases[0]==161U && out.values.enemy.pilot_aliases[1]==169U,"aliases kept");
    check(out.values.enemy.raw_pilot.attack==67U && out.values.enemy.growth[0].verified_stream_size==50U,"raw source and extent");
    check(out.values.rifle.sfc_group==0U && out.values.rifle.ps1_group==1U && out.values.rifle.ps1_mapped_index==0U,"resource namespaces");
    auto fail=[&](g::Error e){unchanged(e,[&](auto& o){return g::test_only::parse_synthetic(r,b,t::request(),o);});r=original;b=boot;};
    t::put(r,0x20000U+2U*161U,0x7fffU); fail(g::Error::invalid_sfc_pointer);
    t::pointer(r,0x20000U+2U*169U,0x20e59U); fail(g::Error::alias_mismatch);
    t::pointer(r,0x20fc2U+2U*135U,0x22198U); fail(g::Error::unexpected_record);
    t::put(r,0x221adU,0x8000U|51U); fail(g::Error::conditional_mount);
    t::put(r,0x221afU,51U); fail(g::Error::duplicate_mount);
    t::put(r,0x221afU,0U); fail(g::Error::unexpected_mount);
    for(std::uint32_t i=0U;i<24U;++i) {t::put(r,0x221adU+2U*i,i+1U);t::pointer(r,0x22f21U+2U*(i+1U),0x23400U);}
    fail(g::Error::missing_terminator);
    r[0x1e1bU+2U*36U]=92U;fail(g::Error::tile_candidates_disagree);
    r[0x234f1U+4U]=4U; fail(g::Error::static_profile_mismatch);
    t::pointer(r,0x22af7U,0x22e8cU); fail(g::Error::unexpected_growth);
    // A new pointer one byte into the enemy-selected stream shrinks its extent.
    t::pointer(r,0x22ab7U+2U*15U,0x22d92U); fail(g::Error::invalid_growth_extent);
    b.resize(0x10001U); fail(g::Error::bounds);
    t::put(b,t::cpu(0x80021458U),0x70010000U,4U); fail(g::Error::invalid_relative_pointer);
    t::put(b,0x10000U,899U,4U); fail(g::Error::invalid_relative_table);
    t::put(b,0x10000U+4U,0xffffffffU,4U); fail(g::Error::invalid_relative_pointer);
    t::put(b,0x10000U+4U,0U,4U); fail(g::Error::invalid_relative_pointer);
    b[0x15c0eU]=0x80U; fail(g::Error::conditional_mount);
    t::put(b,0x15c10U,826U|(1U<<11U)); fail(g::Error::duplicate_mount);
    b[0x210f1U+10U]=4U; fail(g::Error::static_profile_mismatch);
    b[0x1da39U+12U]=11U; fail(g::Error::static_profile_mismatch);
    check(r==original && b==boot,"input fixture restoration");
    for(const auto n:{0U,1U,0x1ffffU,0x20182U,0x234b5U}) {
        auto short_rom=original; short_rom.resize(n);
        unchanged(g::Error::source_adapter_rejected,[&](auto& o){return g::test_only::parse_synthetic(short_rom,b,t::request(),o);});
    }
    auto q=t::request(); q.enemy.map_slot=64U;
    unchanged(g::Error::unsupported_request,[&](auto& o){return g::test_only::parse_synthetic(r,b,q,o);});
    q=t::request(); q.attacker.actor.weapon=g::mapping::Ps1WeaponStatId{1U};
    unchanged(g::Error::unsupported_request,[&](auto& o){return g::test_only::parse_synthetic(r,b,q,o);});
}
void facts_tests() {
    g::test_only::SyntheticAudit source{};
    check(g::test_only::parse_synthetic(t::rom(),t::boot(),t::request(),source)==g::Error::none,"facts fixture");
    auto f=t::facts(); auto now=t::moment();
    auto run=[&](){return g::test_only::check_declared_subset(source,t::request(),f,now);};
    auto fail=[&](g::Error e){check(run()==e,"facts wrong error");f=t::facts();now=t::moment();};
    check(run()==g::Error::none,"subset accepts declarations");
    for(std::uint32_t ammo=0U;ammo<=256U;++ammo) { f.current_ammo=ammo;check(run()==(ammo>=1U&&ammo<=10U?g::Error::none:g::Error::invalid_ammo),"ammo exhaustive byte boundary"); }
    f=t::facts();
    f.claim.origin=g::FactOrigin::saved_snapshot;fail(g::Error::origin_not_current_declaration);
    f.claim.origin=g::FactOrigin::synthetic;fail(g::Error::origin_not_current_declaration);
    f.claim.origin=static_cast<g::FactOrigin>(99U);fail(g::Error::origin_not_current_declaration);
    for(auto member:{&g::CaptureClaim::session,&g::CaptureClaim::generation,&g::CaptureClaim::capture,&g::CaptureClaim::tick}) { f.claim.*member=0U;fail(g::Error::invalid_capture_contract); }
    for(auto member:{&g::AdmissionMoment::session,&g::AdmissionMoment::generation,&g::AdmissionMoment::capture,&g::AdmissionMoment::tick}) { now.*member+=1U;fail(g::Error::invalid_capture_contract); }
    f.enemy.key.map_slot=64U;fail(g::Error::wrong_live_identity);f.player.key.pilot=151U;fail(g::Error::wrong_live_identity);
    f.scenario_selector=9U;fail(g::Error::wrong_context); f.selected_target=64U;fail(g::Error::wrong_context);
    f.enemy_action=0xfdU;fail(g::Error::wrong_context); f.player_action=0U;fail(g::Error::wrong_context);
    f.player.action_origin.x=5U;fail(g::Error::moved); f.enemy.action_origin.y=18U;check(run()==g::Error::none,"enemy movement is not attacker restriction");f=t::facts();
    f.player.current=f.player.action_origin={64U,20U};fail(g::Error::wrong_distance);
    f.player.current=f.player.action_origin={0xffffffffU,20U};fail(g::Error::wrong_distance);
    f.distance_map_value=3U;fail(g::Error::wrong_distance);
    f.enemy.current=f.enemy.action_origin=f.player.current;fail(g::Error::wrong_distance);
    f.player.level=9U;fail(g::Error::outside_profile_level_or_morale); f.enemy.morale=101U;fail(g::Error::outside_profile_level_or_morale);
    f.enemy_role_continuity=g::RoleContinuity::unknown;fail(g::Error::unsupported_live_state);
    f.player.pilot_state=g::adapter::NeutralState::unresolved;fail(g::Error::unsupported_live_state);
    f.enemy.unit_state=static_cast<g::adapter::NeutralState>(99U);fail(g::Error::unsupported_live_state);
    f.player.parts=g::adapter::PartsState::known_present;fail(g::Error::unsupported_live_state);
    f.enemy.part_count=1U;fail(g::Error::unsupported_live_state);
    f.player.unsupported_status=0x4000U;fail(g::Error::unsupported_live_state);
    f.enemy.linked_actor=10U;fail(g::Error::unsupported_live_state);
    f.player.embarked=1U;fail(g::Error::unsupported_live_state);f.enemy.special_action=1U;fail(g::Error::unsupported_live_state);
    for(std::size_t i=0U;i<4U;++i) {f.player.machine_stages[i]=1U;fail(g::Error::unsupported_stage);f.enemy.machine_stages[i]=1U;fail(g::Error::unsupported_stage);}
    f.rifle_stage=1U;fail(g::Error::unsupported_stage);
    f.player.hp=0U;fail(g::Error::invalid_hp_or_en);f.enemy.hp=901U;fail(g::Error::invalid_hp_or_en);
    f.player.max_hp=65536U;fail(g::Error::invalid_hp_or_en);f.enemy.en=101U;fail(g::Error::invalid_hp_or_en);f.enemy.max_en=256U;fail(g::Error::invalid_hp_or_en);
    f.ammo_map_index=1U;fail(g::Error::wrong_resource_binding);f.ammo_owner=f.enemy.key;fail(g::Error::wrong_resource_binding);f.ammo_weapon_slot=2U;fail(g::Error::wrong_resource_binding);
    f.environment_mode=1U;fail(g::Error::wrong_space);f.player_tile=36U;fail(g::Error::wrong_space);f.enemy_movement_environment=0U;fail(g::Error::wrong_space);
    // All target coordinates in the narrow map domain: only distance4 survives.
    for(std::uint32_t x=0U;x<64U;++x) for(std::uint32_t y=0U;y<64U;++y) {
        f=t::facts();f.enemy.current={x,y};
        const auto dx=x>6U?x-6U:6U-x,dy=y>20U?y-20U:20U-y;
        check(run()==(dx+dy==4U?g::Error::none:g::Error::wrong_distance),"coordinate distance matrix");
    }
    f=t::facts();
    g::Qualification q{};check(!q.subset_checked() && !q.battle_ready() && !q.ordinary_attack_eligible() && !q.effective_response_resolved() && q.held_contracts()==63U,"unbypassable held default");
    static_assert(!std::is_constructible<g::Qualification,bool>::value,"no true admission");
    static_assert(!std::is_convertible<g::test_only::SyntheticAudit,g::Qualification>::value,"no synthetic token");
}
void role_tests() {
    std::vector<std::uint8_t> r(0x302d0U,0U);
    for(const auto at:{0x302c0U,0x302c8U}) {r[at+2U]=161U;r[at+3U]=4U;r[at+4U]=135U;t::put(r,at+6U,0x1000U);}
    std::uint32_t policy=55U;
    check(g::test_only::inspect_role_synthetic(r,policy)==g::Error::none && policy==0U,"synthetic initial-role consensus");
    t::put(r,0x302ceU,0x1040U);policy=55U;
    check(g::test_only::inspect_role_synthetic(r,policy)==g::Error::initial_role_mismatch && policy==55U,"policy mismatch unchanged");
    t::put(r,0x302ceU,0x1000U);r[0x302cbU]=6U;
    check(g::test_only::inspect_role_synthetic(r,policy)==g::Error::initial_role_mismatch && policy==55U,"wrong level role");
    g::InitialRoleMetadata role{}; check(!role.source_authenticated() && !role.establishes_current_policy(),"role default unauthenticated");
    static_assert(!std::is_constructible<g::InitialRoleMetadata,std::uint32_t,bool>::value,"role no caller constructor");
}
int main() {
    try {parse_tests();facts_tests();role_tests();std::cout<<"synthetic_checks="<<checks<<" battle_ready=0\n";return 0;}
    catch(const std::exception& e) {std::cerr<<e.what()<<" after checks="<<checks<<'\n';return 1;}
}

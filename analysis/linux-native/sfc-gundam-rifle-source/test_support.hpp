#pragma once
#include "gundam_rifle_source.hpp"
#include <algorithm>
namespace test_support {
namespace g=srw3::gundam_rifle_source;
namespace m=srw3::scene1_actor_mapping;
namespace a=srw3::scene1_source_adapter;
inline g::Request request() {
    return {{{m::Ps1SourceRevision::ui_integrated_2c8fb04e,m::SfcSourceRevision::original_1edfef0c},
        {m::Ps1SceneSelector{1U},m::Ps1RobotStatId{1U},m::Ps1PilotStatId{181U},m::Ps1WeaponStatId{2U},m::Ps1MountSlot{1U}}},
        {10U,0U,1U,181U},{62U,22U,224U,322U}};
}
inline g::LiveFacts facts() {
    g::LiveFacts f{}; f.claim={g::FactOrigin::caller_current_capture,11U,22U,33U,44U};
    f.enemy_role_continuity=g::RoleContinuity::declared_initial_role_preserved;
    f.player.key=request().player; f.enemy.key=request().enemy;
    f.player.current=f.player.action_origin={6U,20U}; f.enemy.current=f.enemy.action_origin={3U,19U};
    f.player.level=8U; f.enemy.level=4U;
    for(auto* x:{&f.player,&f.enemy}) {
        x->morale=100U; x->hp=71U; x->max_hp=900U; x->en=17U; x->max_en=100U;
        x->pilot_state=x->unit_state=a::NeutralState::explicitly_neutral;
        x->parts=a::PartsState::explicitly_absent; x->linked_actor=255U;
    }
    f.scenario_selector=f.map_selector=1U; f.environment_mode=9U;
    f.player_movement_environment=f.enemy_movement_environment=1U;
    f.player_tile=f.enemy_tile=24U; f.selected_attacker=10U; f.selected_target=62U;
    f.selected_weapon=2U; f.selected_slot=1U; f.player_action=1U; f.enemy_action=0xfbU;
    f.current_ammo=7U; f.ammo_owner=f.player.key; f.ammo_weapon_slot=1U; f.distance_map_value=4U;
    return f;
}
inline g::AdmissionMoment moment() { return {11U,22U,33U,44U}; }
inline void put(std::vector<std::uint8_t>& b,std::size_t at,std::uint32_t value,unsigned width=2U) {
    for(unsigned i=0U;i<width;++i) b.at(at+i)=static_cast<std::uint8_t>((value>>(8U*i))&255U);
}
inline void pointer(std::vector<std::uint8_t>& b,std::size_t at,std::size_t target) {
    put(b,at,static_cast<std::uint32_t>(0x8000U+(target-0x20000U)));
}
inline std::vector<std::uint8_t> rom() {
    // Deliberately invented base/growth contents. Offsets are parser metadata.
    std::vector<std::uint8_t> b(0x24400U,0U);
    pointer(b,0x20006U,0x20182U); pointer(b,0x20000U+2U*161U,0x20e58U); pointer(b,0x20000U+2U*169U,0x20e58U);
    pointer(b,0x20fc2U+2U*39U,0x215dcU); pointer(b,0x20fc2U+2U*135U,0x22197U);
    for(const auto& x:std::array<std::array<std::size_t,2>,4>{{{{52U,0x23485U}},{{56U,0x234b5U}},{{51U,0x23479U}},{{61U,0x234f1U}}}})
        pointer(b,0x22f21U+2U*x[0],x[1]);
    put(b,0x215f2U,52U|(8U<<10U)); put(b,0x215f4U,56U);
    put(b,0x221adU,51U|(8U<<10U)); put(b,0x221afU,61U);
    put(b,0x20182U+11U,0x3289U); put(b,0x20e58U+11U,5U<<9U);
    for(const auto p:{0x20182U,0x20e58U}) {
        b[p+10U]=37U; b[p+13U]=41U; b[p+14U]=53U; b[p+15U]=67U; b[p+16U]=79U; b[p+17U]=83U;
    }
    put(b,0x20182U+7U,7U<<3U); put(b,0x20e58U+7U,6U<<3U);
    for(const auto u:{0x215dcU,0x22197U}) { put(b,u+8U,7U<<3U); b[u+17U]=27U; b[u+18U]=31U; }
    for(const auto c:{24U,36U,37U,38U}) {b[0x1e1bU+2U*c]=91U;b[0x1e1cU+2U*c]=87U;}
    put(b,0x1c5eU,100U); b[0x1b98U+14U]=100U; b[0x1b98U+13U]=95U; b[0x1cc9U+7U]=100U;
    for(std::size_t i=0U;i<40U;++i) pointer(b,0x22ab7U+2U*i,0x22b07U);
    constexpr std::array<std::size_t,10> slots{{0x22adbU,0x22abdU,0x22ac9U,0x22ae9U,0x22af9U,0x22ad7U,0x22ab7U,0x22ad1U,0x22ae7U,0x22af7U}};
    constexpr std::array<std::size_t,10> starts{{0x22df5U,0x22b9dU,0x22c97U,0x22c33U,0x22ebdU,0x22d91U,0x22b07U,0x22d5fU,0x22b07U,0x22e8bU}};
    constexpr std::array<std::size_t,10> marker_ids{{1U,2U,4U,5U,6U,7U,8U,10U,11U,12U}};
    for(std::size_t i=0U;i<10U;++i) {
        pointer(b,slots[i],starts[i]); pointer(b,0x22ab7U+2U*marker_ids[i],starts[i]+50U);
        std::fill_n(b.begin()+static_cast<std::ptrdiff_t>(starts[i]),50U,static_cast<std::uint8_t>(0x23U));
    }
    for(const auto w:{0x23485U,0x23479U,0x234f1U}) b[w+4U]=1U;
    put(b,0x234b5U,0x120U); b[0x234b5U+4U]=4U; b[0x234b5U+5U]=23U; b[0x234b5U+6U]=241U;
    b[0x234b5U+7U]=10U; put(b,0x234b5U+10U,7U<<3U);
    return b;
}
inline std::size_t cpu(std::uint32_t a) { return std::size_t{a-0x80010000U}+0x800U; }
inline void relative(std::vector<std::uint8_t>& b,std::size_t base,std::uint32_t id,std::size_t target) {
    const auto entry=base+4U*id; put(b,entry,static_cast<std::uint32_t>(target-entry),4U);
}
inline std::vector<std::uint8_t> boot() {
    std::vector<std::uint8_t> b(0x22000U,0U);
    put(b,cpu(0x80021458U),0x8001f800U,4U); // table file10000
    put(b,0x10000U,225U*4U,4U);
    relative(b,0x10000U,1U,0x122f2U); relative(b,0x10000U,224U,0x15bdcU);
    put(b,cpu(0x8002bd58U),0x80027800U,4U); // table file18000
    put(b,0x18000U,827U*4U,4U);
    relative(b,0x18000U,2U,0x1da39U); relative(b,0x18000U,826U,0x210f1U); relative(b,0x18000U,825U,0x210e0U);
    put(b,0x12322U,2U|(1U<<11U)); b[0x12324U]=1U;
    put(b,0x15c0cU,826U); b[0x15c0eU]=1U; put(b,0x15c10U,825U|(1U<<11U));
    b[0x1da39U+9U]=1U; b[0x1da39U+10U]=4U; b[0x1da39U+12U]=10U;
    for(const auto w:{0x210f1U,0x210e0U}) {b[w+9U]=1U;b[w+10U]=1U;}
    return b;
}
}

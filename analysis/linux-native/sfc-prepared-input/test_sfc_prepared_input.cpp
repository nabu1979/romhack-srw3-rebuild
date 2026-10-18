// SPDX-License-Identifier: MIT
#include "sfc_prepared_input.hpp"

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>

using namespace srw3::sfc_prepared_input;
using srw3::sfc_reference::PreparedCoreInput;
using srw3::sfc_reference::CoreResult;
namespace {
std::uint64_t checks = 0;
constexpr auto profile = Profile::observed_neutral_sfc_values;
constexpr auto resolved = TerrainResolution::explicit_sfc_coefficients;
void check(bool ok, const char* message) {
    ++checks;
    if (!ok) {
        std::cerr << "FAIL: " << message << '\n';
        std::exit(1);
    }
}

std::array<std::uint32_t, 14> values(const PreparedCoreInput& p) {
    return {p.pilot_attack_scaled, p.weapon_base_power, p.weapon_terrain_percent,
            p.attack_terrain_percent, p.attack_morale, p.defense_value,
            p.defense_terrain_percent, p.defense_morale, p.tile_damage_percent,
            p.weapon_accuracy, p.attacker_accuracy, p.defender_evasion,
            p.size_percent, p.tile_hit_percent};
}

std::array<std::uint32_t*, 24> scalars(NeutralSfcInput& i) {
    return {&i.attacker.pilot.attack, &i.attacker.pilot.piloting,
            &i.attacker.pilot.accuracy, &i.attacker.pilot.reaction,
            &i.attacker.pilot.intuition, &i.attacker.unit.armor_raw,
            &i.attacker.unit.limit, &i.attacker.morale,
            &i.defender.pilot.attack, &i.defender.pilot.piloting,
            &i.defender.pilot.accuracy, &i.defender.pilot.reaction,
            &i.defender.pilot.intuition, &i.defender.unit.armor_raw,
            &i.defender.unit.limit, &i.defender.morale,
            &i.weapon.power_tens, &i.weapon.accuracy_unsigned,
            &i.terrain.weapon_percent, &i.terrain.attacker_percent,
            &i.terrain.defender_percent, &i.terrain.tile_damage_percent,
            &i.terrain.tile_hit_percent, &i.target_size_percent};
}

constexpr std::array<std::uint32_t, 24> maximums{{
    255,255,255,255,255,255,255,200, 255,255,255,255,255,255,255,200,
    255,255, 100,100,100,100,100,140,
}};
constexpr ActorValues amuro{{34,47,77,73,200},{12,145},100};
constexpr ActorValues enemy{{17,34,61,59,160},{8,115},100};
constexpr ActorValues gm{{16,33,54,54,165},{10,105},100};

NeutralSfcInput amuro_input() {
    return {profile,amuro,amuro,{55,100},{resolved,100,100,100,100,100},100};
}

// A separately expressed field oracle. Named fixtures below are the independent
// stored-data anchor; synthetic cases test domain coverage, not game mappings.
PreparedCoreInput prepare_oracle(const NeutralSfcInput& i) {
    const auto dp = std::min(i.defender.unit.limit, i.defender.pilot.piloting);
    const auto dr = std::min(i.defender.unit.limit, i.defender.pilot.reaction);
    return {10U * i.attacker.pilot.attack, 10U * i.weapon.power_tens,
        i.terrain.weapon_percent, i.terrain.attacker_percent, i.attacker.morale,
        dp + dr + 10U * i.defender.unit.armor_raw,
        i.terrain.defender_percent, i.defender.morale, i.terrain.tile_damage_percent,
        i.weapon.accuracy_unsigned,
        i.attacker.pilot.intuition + std::min(i.attacker.unit.limit, i.attacker.pilot.accuracy),
        i.defender.pilot.intuition + dr + dp, i.target_size_percent, i.terrain.tile_hit_percent};
}

void check_link(const PreparedCoreInput& prepared, std::uint32_t damage, std::uint32_t hit) {
    CoreResult core{};
    check(srw3::sfc_reference::evaluate_prepared_core(prepared,core) ==
          srw3::sfc_reference::Error::none, "linked core accepts prepared output");
    check(core.damage_core == damage && core.hit_core == hit, "linked known core result");
}

void test_named_fixtures() {
    struct Fixture {
        NeutralSfcInput input;
        PreparedCoreInput prepared;
        std::uint32_t damage, hit;
    };
    const Fixture fixtures[] = {
        {amuro_input(),
         {340,550,100,100,100,240,100,100,100,100,277,320,100,100},650,57},
        {{profile,enemy,gm,{35,130},{resolved,100,95,90,100,100},100},
         {170,350,100,95,100,187,90,100,100,130,221,252,100,100},325,99},
        {{profile,gm,enemy,{42,120},{resolved,100,90,95,100,100},100},
         {160,420,100,90,100,173,95,100,100,120,219,253,100,100},357,86},
    };
    for (const auto& f : fixtures) {
        auto input = f.input;
        auto original = input;
        PreparedCoreInput output{};
        check(build_prepared_input(input,output) == BuildError::none, "named builder accepted");
        check(values(output) == values(f.prepared), "all fourteen known fields match");
        check_link(output,f.damage,f.hit);
        const auto before = scalars(original), after = scalars(input);
        for (std::size_t n = 0; n < before.size(); ++n) {
            check(*before[n] == *after[n], "input scalar unchanged");
        }
        check(original.profile == input.profile &&
              original.terrain.resolution == input.terrain.resolution, "input tags unchanged");
    }
}

void test_rejection_and_boundaries() {
    constexpr std::uint32_t huge = std::numeric_limits<std::uint32_t>::max();
    const PreparedCoreInput sentinel{1001,1002,1003,1004,1005,1006,1007,
                                     1008,1009,1010,1011,1012,1013,1014};
    for (std::size_t n = 0; n < maximums.size(); ++n) {
        const auto expected_error = n < 16 ? BuildError::invalid_actor_value :
            n < 18 ? BuildError::invalid_base_weapon_value :
            n < 23 ? BuildError::invalid_terrain_factor : BuildError::unsupported_size;
        for (const auto bad : {maximums[n] + 1, huge}) {
            auto i = amuro_input();
            *scalars(i)[n] = bad;
            auto output = sentinel;
            check(build_prepared_input(i,output) == expected_error, "out-of-range field rejected");
            check(values(output) == values(sentinel), "rejected field leaves output unchanged");
        }
        for (const auto boundary : {n == 23 ? 80U : 0U, maximums[n]}) {
            auto i = amuro_input();
            *scalars(i)[n] = boundary;
            PreparedCoreInput output{};
            check(build_prepared_input(i,output) == BuildError::none, "valid field boundary");
            check(values(output) == values(prepare_oracle(i)), "boundary preparation");
            CoreResult core{};
            check(srw3::sfc_reference::evaluate_prepared_core(output,core) ==
                  srw3::sfc_reference::Error::none, "boundary output fits linked core domain");
        }
    }
    for (const auto tag : {0U,2U,huge}) {
        auto i = amuro_input();
        i.profile = static_cast<Profile>(tag);
        auto output = sentinel;
        check(build_prepared_input(i,output) == BuildError::unknown_profile, "unknown profile");
        check(values(output) == values(sentinel), "unknown profile atomic rejection");
        i = amuro_input();
        i.terrain.resolution = static_cast<TerrainResolution>(tag);
        check(build_prepared_input(i,output) == BuildError::unresolved_terrain, "unknown terrain");
        check(values(output) == values(sentinel), "unknown terrain atomic rejection");
    }
    for (std::uint32_t size = 0; size <= 141; ++size) {
        auto i = amuro_input(); i.target_size_percent = size;
        auto output = sentinel;
        const bool supported = size == 80 || size == 100 || size == 120 || size == 140;
        check((build_prepared_input(i,output) == BuildError::none) == supported,
              "only four documented size coefficients");
        if (!supported) check(values(output) == values(sentinel), "unsupported size unchanged");
    }
}

void test_all_cap_pairs() {
    for (std::uint32_t limit = 0; limit <= 255; ++limit) {
        for (std::uint32_t stat = 0; stat <= 255; ++stat) {
            auto i = amuro_input();
            i.attacker.pilot.attack = stat;
            i.attacker.pilot.accuracy = stat;
            i.attacker.pilot.intuition = 255;
            i.attacker.unit.limit = limit;
            i.defender.pilot.piloting = stat;
            i.defender.pilot.reaction = 255 - stat;
            i.defender.pilot.intuition = 255;
            i.defender.unit.limit = limit;
            i.defender.unit.armor_raw = 255;
            PreparedCoreInput p{};
            check(build_prepared_input(i,p) == BuildError::none, "cap pair accepted");
            check(p.pilot_attack_scaled == stat * 10, "attack byte is not limit-capped");
            check(p.attacker_accuracy == std::min(stat,limit) + 255, "attacker accuracy cap");
            const auto sum = std::min(stat,limit) + std::min(255 - stat,limit);
            check(p.defense_value == 2550 + sum && p.defender_evasion == 255 + sum,
                  "two separate defender caps and armor scale");
        }
    }
}

void test_synthetic_preparation() {
    std::uint32_t state = 0x53525733U;
    for (std::uint32_t n = 0; n < 10000; ++n) {
        auto i = amuro_input();
        auto refs = scalars(i);
        for (std::size_t k = 0; k < refs.size(); ++k) {
            state ^= state << 13; state ^= state >> 17; state ^= state << 5;
            *refs[k] = state % (maximums[k] + 1);
        }
        i.target_size_percent = 80 + 20 * (state % 4);
        PreparedCoreInput actual{};
        check(build_prepared_input(i,actual) == BuildError::none, "synthetic prep accepted");
        const auto expected = prepare_oracle(i);
        check(values(actual) == values(expected), "synthetic independent prepared oracle");
        CoreResult a{}, b{};
        check(srw3::sfc_reference::evaluate_prepared_core(actual,a) ==
              srw3::sfc_reference::Error::none, "synthetic output accepted by core");
        check(srw3::sfc_reference::evaluate_prepared_core(expected,b) ==
              srw3::sfc_reference::Error::none, "synthetic reference accepted by core");
        check(a.damage_core == b.damage_core && a.hit_core == b.hit_core,
              "linked core parity for independently prepared inputs");
    }
}
} // namespace

int main() {
    test_named_fixtures();
    test_rejection_and_boundaries();
    test_all_cap_pairs();
    test_synthetic_preparation();
    std::cout << "PASS: " << checks << " checks; 3 documented linked fixtures, "
              << "65536 cap pairs, 10000 synthetic preparations; "
              << "unknown profile/terrain and invalid fields rejected; no game integration.\n";
}

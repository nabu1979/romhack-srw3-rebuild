// SPDX-License-Identifier: MIT
#include "sfc_mech_input.hpp"
#include "sfc_growth_input.hpp"
#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>

namespace mech = srw3::sfc_mech_input;
namespace prepared = srw3::sfc_prepared_input;
namespace growth = srw3::sfc_growth_input;
namespace core = srw3::sfc_reference;
using mech::MechError;
using mech::NeutralMechInput;
using prepared::UnitValues;

namespace {
std::uint64_t checks = 0;
void check(bool result, const char* what) {
    ++checks;
    if (!result) {
        std::cerr << "FAIL: " << what << '\n';
        std::exit(1);
    }
}

std::array<std::uint32_t, 2> fields(const UnitValues& v) {
    return {{v.armor_raw, v.limit}};
}
std::array<std::uint32_t, 7> fields(const NeutralMechInput& v) {
    return {{static_cast<std::uint32_t>(v.profile),
        static_cast<std::uint32_t>(v.parts), static_cast<std::uint32_t>(v.special),
        v.raw_unit.armor_raw, v.raw_unit.limit, v.armor_stage, v.limit_stage}};
}
std::array<std::uint32_t, 14> fields(const core::PreparedCoreInput& p) {
    return {{p.pilot_attack_scaled, p.weapon_base_power, p.weapon_terrain_percent,
        p.attack_terrain_percent, p.attack_morale, p.defense_value,
        p.defense_terrain_percent, p.defense_morale, p.tile_damage_percent,
        p.weapon_accuracy, p.attacker_accuracy, p.defender_evasion,
        p.size_percent, p.tile_hit_percent}};
}

NeutralMechInput input_for(std::uint32_t armor, std::uint32_t limit,
                          std::uint32_t armor_stage, std::uint32_t limit_stage) {
    return {mech::Profile::observed_neutral_sfc_mech,
        mech::PartsState::explicitly_absent, mech::SpecialState::explicitly_neutral,
        {armor, limit}, armor_stage, limit_stage};
}

// Independent oracle: one stage at a time, filling only available headroom.
// Unlike the implementation this does not multiply the stage or cap a sum.
std::uint32_t expected(std::uint32_t base, std::uint32_t step,
                       std::uint32_t stage) {
    for (std::uint32_t n = 0; n < stage; ++n) {
        const auto headroom = 255U - base;
        base += headroom < step ? headroom : step;
    }
    return base;
}

void test_all_valid_combinations() {
    // All 256^2 bases times all 8^2 named stages: 4,194,304 valid inputs.
    // The product catches cross-field dependencies, stage reversal, premature
    // narrowing, double armor scaling, and cap/zero-stage errors.
    for (std::uint32_t armor = 0; armor <= 255; ++armor) {
        for (std::uint32_t limit = 0; limit <= 255; ++limit) {
            for (std::uint32_t a = 0; a <= 7; ++a) {
                for (std::uint32_t l = 0; l <= 7; ++l) {
                    const auto input = input_for(armor, limit, a, l);
                    const auto before = fields(input);
                    UnitValues result{777, 888};
                    check(mech::build_upgraded_unit(input, result) == MechError::none,
                          "valid base/stage product accepted");
                    check(fields(result) == fields(UnitValues{
                        expected(armor, 5, a), expected(limit, 10, l)}),
                        "full input product matches independent step oracle");
                    check(fields(input) == before, "successful input remains unchanged");
                }
            }
        }
    }
}

void rejection(const NeutralMechInput& input, MechError error) {
    const auto before = fields(input);
    UnitValues result{0x12345678U, 0x87654321U};
    const auto sentinel = fields(result);
    check(mech::build_upgraded_unit(input, result) == error, "expected rejection");
    check(fields(result) == sentinel, "every failed output field unchanged");
    check(fields(input) == before, "failed input remains unchanged");

    auto aliased = input;
    const auto alias_before = fields(aliased);
    check(mech::build_upgraded_unit(aliased, aliased.raw_unit) == error,
          "aliased output rejects identically");
    check(fields(aliased) == alias_before, "failed alias also preserves all input");
}

void test_rejections() {
    const auto maximum = std::numeric_limits<std::uint32_t>::max();
    for (const auto value : {0U, 2U, 255U, maximum}) {
        auto input = input_for(10, 100, 1, 2);
        input.profile = static_cast<mech::Profile>(value);
        rejection(input, MechError::unknown_profile);
        input = input_for(10, 100, 1, 2);
        input.parts = static_cast<mech::PartsState>(value);
        rejection(input, MechError::unresolved_or_unsupported_parts);
        input = input_for(10, 100, 1, 2);
        input.special = static_cast<mech::SpecialState>(value);
        rejection(input, MechError::unresolved_or_unsupported_special);
    }
    for (const auto value : {256U, 65535U, 65536U, maximum}) {
        auto input = input_for(value, 100, 0, 0);
        rejection(input, MechError::invalid_raw_value);
        input = input_for(10, value, 7, 7);
        rejection(input, MechError::invalid_raw_value);
    }
    for (const auto value : {8U, 255U, 256U, 65535U, maximum}) {
        auto input = input_for(255, 255, value, 0);
        rejection(input, MechError::invalid_stage);
        input = input_for(255, 255, 7, value);
        rejection(input, MechError::invalid_stage);
    }
    NeutralMechInput zero{};
    rejection(zero, MechError::unknown_profile);
    zero.profile = mech::Profile::observed_neutral_sfc_mech;
    rejection(zero, MechError::unresolved_or_unsupported_parts);
    zero.parts = mech::PartsState::explicitly_absent;
    rejection(zero, MechError::unresolved_or_unsupported_special);
    zero.special = mech::SpecialState::explicitly_neutral;
    UnitValues result{99, 99};
    check(mech::build_upgraded_unit(zero, result) == MechError::none,
          "explicit neutral zero base/stage is supported");
    check(fields(result) == fields(UnitValues{0, 0}), "zero stage identity");

    // Lock down deterministic validation order, rather than letting invalid
    // tags accidentally become neutral when the arithmetic would be capped.
    auto invalid = input_for(maximum, maximum, maximum, maximum);
    invalid.parts = mech::PartsState::unresolved;
    invalid.special = mech::SpecialState::unresolved;
    rejection(invalid, MechError::unresolved_or_unsupported_parts);
    invalid.parts = mech::PartsState::explicitly_absent;
    rejection(invalid, MechError::unresolved_or_unsupported_special);
    invalid.special = mech::SpecialState::explicitly_neutral;
    rejection(invalid, MechError::invalid_raw_value);
}

void test_success_aliasing() {
    for (std::uint32_t base = 0; base <= 255; ++base) {
        for (std::uint32_t a = 0; a <= 7; ++a) {
            for (std::uint32_t l = 0; l <= 7; ++l) {
                auto input = input_for(base, 255U - base, a, l);
                const auto before = input;
                check(mech::build_upgraded_unit(input, input.raw_unit) == MechError::none,
                      "valid output may alias raw unit");
                check(fields(input.raw_unit) == fields(UnitValues{
                    expected(base, 5, a), expected(255U - base, 10, l)}),
                    "alias calculation observes both old bases");
                auto expected_input = before;
                expected_input.raw_unit = input.raw_unit;
                check(fields(input) == fields(expected_input),
                      "alias writes only designated output fields");
            }
        }
    }
}

core::PreparedCoreInput prepared_pipeline(const prepared::PilotValues& pilot,
    const NeutralMechInput& attacker, const NeutralMechInput& defender) {
    UnitValues attack_unit{}, defend_unit{};
    check(mech::build_upgraded_unit(attacker, attack_unit) == MechError::none,
          "pipeline attacker machine build");
    check(mech::build_upgraded_unit(defender, defend_unit) == MechError::none,
          "pipeline defender machine build");
    const prepared::NeutralSfcInput input{
        prepared::Profile::observed_neutral_sfc_values,
        {pilot, attack_unit, 100}, {pilot, defend_unit, 100}, {42, 120},
        {prepared::TerrainResolution::explicit_sfc_coefficients,100,100,100,100,100},100};
    core::PreparedCoreInput output{};
    check(prepared::build_prepared_input(input, output) == prepared::BuildError::none,
          "machine UnitValues links directly to existing prepared builder");
    return output;
}

void test_synthetic_pipeline() {
    // These are the sibling module's self-authored synthetic streams, with
    // different machine inputs. They do not represent a game pilot or unit.
    const std::array<std::array<std::uint8_t,2>,5> bytes{{
        {{0x12,0x3F}},{{0x45,0x6F}},{{0x78,0x9F}},{{0xAB,0xCF}},{{0xDE,0xFF}}}};
    const growth::NeutralGrowthInput input{
        growth::Profile::observed_neutral_sfc_growth,0,3,{10,20,30,40,50},60,
        {{bytes[0].data(),2},{bytes[1].data(),2},{bytes[2].data(),2},
         {bytes[3].data(),2},{bytes[4].data(),2}}};
    growth::GrownPilotValues grown{};
    check(growth::build_grown_pilot(input, grown) == growth::GrowthError::none,
          "synthetic growth fixture accepted");
    check(grown.pilot.attack == 16 && grown.pilot.piloting == 35 &&
          grown.pilot.accuracy == 54 && grown.pilot.reaction == 73 &&
          grown.pilot.intuition == 50 && grown.sp == 102,
          "synthetic grown inputs independently checked");
    const auto attacker = input_for(4,20,1,2); // raw9, limit40 after upgrades
    const auto defender = input_for(8,30,2,3); // raw18, limit60 after upgrades
    const auto p = prepared_pipeline(grown.pilot, attacker, defender);
    const std::array<std::uint32_t,14> expected_values{{
        160,420,100,100,100,275,100,100,100,120,90,145,100,100}};
    check(fields(p) == expected_values, "synthetic pipeline all fourteen inputs");
    core::CoreResult result{};
    check(core::evaluate_prepared_core(p, result) == core::Error::none,
          "pipeline core accepted");
    check(result.damage_core == 305 && result.hit_core == 65,
          "synthetic machine + growth pipeline core305/hit65");

    auto changed = attacker;
    changed.limit_stage = 0;
    const auto lower_attack_limit = prepared_pipeline(grown.pilot, changed, defender);
    check(lower_attack_limit.attacker_accuracy == 70 &&
          lower_attack_limit.pilot_attack_scaled == 160,
          "machine limit caps accuracy but never pilot attack");
    check(lower_attack_limit.weapon_base_power == 420,
          "machine stage never adds weapon power");
    changed = defender;
    changed.armor_stage = 0;
    const auto lower_armor = prepared_pipeline(grown.pilot, attacker, changed);
    check(lower_armor.defense_value == 175 && lower_armor.defender_evasion == 145,
          "two armor stages add raw10 then exactly defense100, no evasion effect");
    changed = defender;
    changed.limit_stage = 0;
    const auto lower_defend_limit = prepared_pipeline(grown.pilot, attacker, changed);
    check(lower_defend_limit.defense_value == 240 &&
          lower_defend_limit.defender_evasion == 110,
          "defender piloting and reaction are separately capped by machine limit");
    check(grown.sp == 102, "SP remains outside fourteen combat inputs");
}
} // namespace

int main() {
    test_all_valid_combinations();
    test_rejections();
    test_success_aliasing();
    test_synthetic_pipeline();
    std::cout << "PASS: " << checks << " checks; synthetic arithmetic/domain tests\n"
        << "Exhaustive accepted input product: 4,194,304 base/stage combinations\n"
        << "PASS: growth + machine -> fourteen prepared inputs -> core305/hit65\n"
        << "Game executions/hooks and historical program reruns: 0\n";
}

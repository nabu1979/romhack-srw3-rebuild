// SPDX-License-Identifier: MIT
#include "sfc_core.hpp"

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>

using namespace srw3::sfc_reference;
namespace {
constexpr auto profile = FinalProfile::observed_sfc_neutral_ordinary;
std::uint64_t checks = 0;

void check(bool condition, const char* context) {
    ++checks;
    if (!condition) {
        std::cerr << "FAIL: " << context << '\n';
        std::exit(1);
    }
}

bool equal(const CoreResult& a, const CoreResult& b) {
    return a.damage_core == b.damage_core && a.hit_core == b.hit_core;
}

bool equal(const OrdinaryResult& a, const OrdinaryResult& b) {
    return a.after_defend == b.after_defend &&
           a.hit_stages_present == b.hit_stages_present &&
           a.after_double == b.after_double &&
           a.before_hp_cap == b.before_hp_cap &&
           a.damage_result == b.damage_result && a.lethal == b.lethal &&
           a.sfc_reference_flags == b.sfc_reference_flags;
}

struct CoreGolden {
    const char* name;
    PreparedCoreInput input;
    CoreResult expected;
};
struct FinalGolden {
    const char* name;
    ResolvedOrdinaryInput input;
    OrdinaryResult expected;
};
#include "golden_vectors.inc"

struct Field {
    std::uint32_t PreparedCoreInput::*member;
    std::uint32_t maximum;
};
constexpr std::array<Field, 14> fields{{
    {&PreparedCoreInput::pilot_attack_scaled, 2550},
    {&PreparedCoreInput::weapon_base_power, 2550},
    {&PreparedCoreInput::weapon_terrain_percent, 100},
    {&PreparedCoreInput::attack_terrain_percent, 100},
    {&PreparedCoreInput::attack_morale, 200},
    {&PreparedCoreInput::defense_value, 3060},
    {&PreparedCoreInput::defense_terrain_percent, 100},
    {&PreparedCoreInput::defense_morale, 200},
    {&PreparedCoreInput::tile_damage_percent, 100},
    {&PreparedCoreInput::weapon_accuracy, 255},
    {&PreparedCoreInput::attacker_accuracy, 510},
    {&PreparedCoreInput::defender_evasion, 765},
    {&PreparedCoreInput::size_percent, 140},
    {&PreparedCoreInput::tile_hit_percent, 100},
}};

// Independently expressed signed oracle, used only within proven small bounds.
// Goldens above are the external correctness anchor, not this second formula.
CoreResult arithmetic_oracle(const PreparedCoreInput& i) {
    const std::int64_t weapon_component =
        (std::int64_t{i.weapon_base_power} * i.weapon_terrain_percent) / 100;
    const std::int64_t attacker =
        (i.pilot_attack_scaled + weapon_component) * i.attack_morale *
        i.attack_terrain_percent;
    const std::int64_t defender =
        std::int64_t{i.defense_value} * i.defense_morale * i.defense_terrain_percent;
    const auto damage = ((std::max<std::int64_t>(0, attacker - defender) / 10000) *
                         i.tile_damage_percent) / 100;
    const auto hit_difference = std::max<std::int64_t>(
        0, std::int64_t{i.weapon_accuracy} + i.attacker_accuracy - i.defender_evasion);
    const auto size_scaled = hit_difference * i.size_percent / 100;
    const auto final_hit = std::min<std::int64_t>(255, size_scaled * i.tile_hit_percent / 100);
    return {static_cast<std::uint32_t>(damage), static_cast<std::uint32_t>(final_hit)};
}

void test_stored_goldens() {
    for (const auto& fixture : core_goldens) {
        const auto original = fixture.input;
        CoreResult actual{999999, 999999};
        check(evaluate_prepared_core(fixture.input, actual) == Error::none, fixture.name);
        check(equal(actual, fixture.expected), fixture.name);
        for (const auto& field : fields) {
            check(fixture.input.*(field.member) == original.*(field.member),
                  "core input remains unchanged");
        }
    }
    for (const auto& fixture : final_goldens) {
        OrdinaryResult actual{};
        check(evaluate_resolved_ordinary(fixture.input, actual) == Error::none, fixture.name);
        check(equal(actual, fixture.expected), fixture.name);
    }
}

void test_rejections() {
    constexpr auto huge = std::numeric_limits<std::uint32_t>::max();
    for (const auto& field : fields) {
        for (const auto invalid : {field.maximum + 1, huge}) {
            auto i = core_goldens[0].input;
            i.*(field.member) = invalid;
            CoreResult output{123456, 654321};
            check(evaluate_prepared_core(i, output) == Error::outside_prepared_domain,
                  "invalid prepared field rejected");
            check(equal(output, {123456, 654321}), "failed core output unchanged");
        }
        for (const auto boundary : {0U, field.maximum}) {
            auto i = core_goldens[0].input;
            i.*(field.member) = boundary;
            CoreResult output{};
            check(evaluate_prepared_core(i, output) == Error::none,
                  "valid prepared field boundary accepted");
            check(equal(output, arithmetic_oracle(i)), "valid field boundary result");
        }
    }
    const OrdinaryResult sentinel{111, true, 222, 333, 444, true, 555};
    for (const auto unknown : {0U, 2U, huge}) {
        const ResolvedOrdinaryInput input{static_cast<FinalProfile>(unknown),
                                         650, 1500, true, false, false};
        auto output = sentinel;
        check(evaluate_resolved_ordinary(input, output) == Error::unknown_final_profile,
              "unknown profile rejected");
        check(equal(output, sentinel), "unknown profile output unchanged");
    }
    // Includes the three stored artificial raw-u16 observations. This API does
    // not promote those out-of-domain instruction tests into reachable gameplay.
    for (const auto invalid_core : {10201U, 32767U, 32768U, 65535U, huge}) {
        const ResolvedOrdinaryInput input{profile, invalid_core, 1500, true, false, true};
        auto output = sentinel;
        check(evaluate_resolved_ordinary(input, output) == Error::outside_final_domain,
              "out-of-domain final core rejected");
        check(equal(output, sentinel), "failed final output unchanged");
    }
    for (const auto invalid_hp : {65536U, huge}) {
        const ResolvedOrdinaryInput input{profile, 650, invalid_hp, true, false, false};
        auto output = sentinel;
        check(evaluate_resolved_ordinary(input, output) == Error::outside_final_domain,
              "invalid HP rejected");
        check(equal(output, sentinel), "invalid HP output unchanged");
    }
}

void test_synthetic_arithmetic() {
    // Fixed synthetic input enumeration, entirely unrelated to game PRNG state.
    std::uint32_t state = 0x53464333U;
    for (std::uint32_t n = 0; n < 20000; ++n) {
        PreparedCoreInput i{};
        for (const auto& field : fields) {
            state ^= state << 13;
            state ^= state >> 17;
            state ^= state << 5;
            i.*(field.member) = state % (field.maximum + 1);
        }
        CoreResult output{};
        check(evaluate_prepared_core(i, output) == Error::none, "synthetic core accepted");
        check(equal(output, arithmetic_oracle(i)), "synthetic independent oracle");
        check(output.damage_core <= 10200 && output.hit_core <= 255,
              "core output bounds");
        CoreResult again{};
        check(evaluate_prepared_core(i, again) == Error::none && equal(output, again),
              "core deterministic repeated evaluation");
    }
}

void test_final_exhaustive_domain() {
    constexpr std::array<std::uint32_t, 8> hp_values{{0, 1, 649, 650, 651, 9999, 10200, 65535}};
    for (std::uint32_t core = 0; core <= 10200; ++core) {
        for (const bool hit : {false, true}) {
            for (const bool defend : {false, true}) {
                for (const bool doubled : {false, true}) {
                    for (const auto hp : hp_values) {
                        const ResolvedOrdinaryInput i{profile, core, hp, hit, defend, doubled};
                        OrdinaryResult actual{};
                        check(evaluate_resolved_ordinary(i, actual) == Error::none,
                              "exhaustive final accepts bounded inputs");
                        std::uint32_t expected = defend ? core / 2 : core;
                        std::uint32_t flags = defend ? 256U : 0U;
                        bool lethal = false;
                        if (!hit) {
                            expected = 0;
                            flags += 32;
                        } else {
                            if (doubled) {
                                expected = std::min(9999U, expected * 2);
                                flags += 16;
                            }
                            expected = std::max(1U, expected);
                            lethal = expected >= hp;
                            if (lethal) flags += 32768;
                            expected = std::min(hp, expected);
                        }
                        check(actual.damage_result == expected && actual.lethal == lethal &&
                              actual.sfc_reference_flags == flags &&
                              actual.hit_stages_present == hit,
                              "exhaustive final resolved result");
                        check(actual.damage_result <= hp, "read-only current HP cap");
                        check(hit || (!actual.lethal && actual.after_double == 0 &&
                                      actual.before_hp_cap == 0), "miss skips hit-only stages");
                    }
                }
            }
        }
    }
}
} // namespace

int main() {
    test_stored_goldens();
    test_rejections();
    test_synthetic_arithmetic();
    test_final_exhaustive_domain();
    std::cout << "PASS: " << checks << " checks; 21 core goldens (18 stored CPU + 3 documented), "
              << "74 stored resolved-final goldens, 20000 synthetic core cases, "
              << "652864 exhaustive resolved-final cases; no game integration.\n";
}

// SPDX-License-Identifier: MIT
// All growth streams in this file are self-authored synthetic arithmetic data.
// None is a reconstructed/extracted game stream or a named-pilot golden.
#include "sfc_growth_input.hpp"

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>

namespace growth = srw3::sfc_growth_input;
namespace prepared = srw3::sfc_prepared_input;
namespace core = srw3::sfc_reference;
using growth::GrownPilotValues;
using growth::GrowthError;
using growth::NeutralGrowthInput;
using growth::PackedGrowthSpan;

namespace {
std::uint64_t checks = 0;
constexpr auto profile = growth::Profile::observed_neutral_sfc_growth;
constexpr GrownPilotValues sentinel{{1001,1002,1003,1004,1005},1006};

void check(bool ok, const char* message) {
    ++checks;
    if (!ok) {
        std::cerr << "FAIL: " << message << '\n';
        std::exit(1);
    }
}

std::array<std::uint32_t, 6> values(const GrownPilotValues& p) {
    return {p.pilot.attack,p.pilot.piloting,p.pilot.accuracy,
        p.pilot.reaction,p.pilot.intuition,p.sp};
}

std::array<std::uint32_t*, 6> raw_fields(NeutralGrowthInput& i) {
    return {&i.raw_pilot.attack,&i.raw_pilot.piloting,&i.raw_pilot.accuracy,
        &i.raw_pilot.reaction,&i.raw_pilot.intuition,&i.raw_sp};
}

std::array<PackedGrowthSpan*, 5> streams(NeutralGrowthInput& i) {
    return {&i.growth.attack,&i.growth.piloting,&i.growth.accuracy,
        &i.growth.reaction,&i.growth.sp};
}

NeutralGrowthInput input_for(PackedGrowthSpan span, std::uint32_t level = 1) {
    return {profile,0,level,{10,20,30,40,50},60,
        {span,span,span,span,span}};
}

void reject(const NeutralGrowthInput& i, GrowthError error) {
    auto output = sentinel;
    check(growth::build_grown_pilot(i,output) == error, "exact rejection reason");
    check(values(output) == values(sentinel), "failed input leaves all output unchanged");
}

void test_rejections() {
    const std::array<std::uint8_t,50> packed{};
    constexpr auto huge = std::numeric_limits<std::uint32_t>::max();
    for (const auto tag : {0U,2U,huge}) {
        auto i = input_for({packed.data(),packed.size()});
        i.profile = static_cast<growth::Profile>(tag);
        reject(i,GrowthError::unknown_profile);
    }
    for (std::uint32_t bit = 0; bit < 32; ++bit) {
        auto i = input_for({packed.data(),packed.size()});
        i.unsupported_special_flags = 1U << bit;
        reject(i,GrowthError::unsupported_special_flags);
    }
    {
        auto i = input_for({packed.data(),packed.size()});
        i.unsupported_special_flags = huge;
        reject(i,GrowthError::unsupported_special_flags);
    }
    for (const auto level : {0U,100U,127U,128U,129U,255U,256U,huge}) {
        reject(input_for({packed.data(),packed.size()},level),
            GrowthError::outside_validated_level_domain);
    }
    for (std::size_t field = 0; field < 6; ++field) {
        for (const auto bad : {256U,huge}) {
            auto i = input_for({packed.data(),packed.size()});
            *raw_fields(i)[field] = bad;
            reject(i,GrowthError::invalid_raw_value);
        }
    }
    for (std::size_t field = 0; field < 5; ++field) {
        for (const auto level : {1U,2U,3U,98U,99U}) {
            const auto need = static_cast<std::size_t>((level + 1U) / 2U);
            auto i = input_for({packed.data(),packed.size()},level);
            // A saturated base does not excuse an absent or truncated stream.
            i.raw_pilot = {255,255,255,255,255}; i.raw_sp = 255;
            *streams(i)[field] = {nullptr,need};
            reject(i,GrowthError::null_growth_span);
            *streams(i)[field] = {packed.data(),need - 1U};
            reject(i,GrowthError::insufficient_growth_span);
            *streams(i)[field] = {nullptr,0};
            reject(i,GrowthError::null_growth_span);
        }
    }
    // No invalid metadata is allowed to trigger byte reads or partial output.
    auto i = input_for({nullptr,0});
    i.profile = growth::Profile::unknown;
    reject(i,GrowthError::unknown_profile);
    i.profile = profile; i.displayed_level = huge;
    reject(i,GrowthError::outside_validated_level_domain);
    i.displayed_level = 1; i.raw_sp = huge;
    reject(i,GrowthError::invalid_raw_value);
}

void test_exhaustive_one_byte() {
    // Separate division/modulo oracle: every byte, base, and L1/L2 pair.
    // Shared spans also exercise read-only aliasing between the five abilities.
    for (std::uint32_t base = 0; base <= 255; ++base) {
        for (std::uint32_t packed = 0; packed <= 255; ++packed) {
            const std::array<std::uint8_t,1> bytes{{static_cast<std::uint8_t>(packed)}};
            for (std::uint32_t level = 1; level <= 2; ++level) {
                auto i = input_for({bytes.data(),bytes.size()},level);
                i.raw_pilot = {base,(base+17U)%256U,(base+31U)%256U,
                    (base+79U)%256U,(base+101U)%256U};
                i.raw_sp = (base+149U)%256U;
                const auto increment = packed / 16U + (level == 2 ? packed % 16U : 0U);
                const auto capped = [increment](std::uint32_t b) {
                    return std::min(255U,b + increment);
                };
                const GrownPilotValues expected{{capped(i.raw_pilot.attack),
                    capped(i.raw_pilot.piloting),capped(i.raw_pilot.accuracy),
                    capped(i.raw_pilot.reaction),i.raw_pilot.intuition},capped(i.raw_sp)};
                GrownPilotValues output{};
                check(growth::build_grown_pilot(i,output) == GrowthError::none,
                    "all byte/base L1/L2 combinations accepted");
                check(values(output) == values(expected), "one-byte independent arithmetic oracle");
                check(bytes[0] == packed, "input bytes unchanged");
            }
        }
    }
}

void test_all_levels() {
    // Construct independent term arrays first, then pack them for the API.
    // Five distinct streams verify field routing without using any game data.
    std::array<std::array<std::uint8_t,100>,5> terms{};
    std::array<std::array<std::uint8_t,50>,5> packed{};
    for (std::size_t field = 0; field < terms.size(); ++field) {
        for (std::size_t step = 0; step < 100; ++step) {
            terms[field][step] = static_cast<std::uint8_t>((field*3 + step*7 + step/5)%16);
        }
        for (std::size_t byte = 0; byte < 50; ++byte) {
            packed[field][byte] = static_cast<std::uint8_t>(
                16U * terms[field][byte*2] + terms[field][byte*2+1]);
        }
    }
    const auto before = packed;
    for (std::uint32_t base = 0; base <= 255; ++base) {
        std::array<std::uint32_t,5> sums{};
        for (std::uint32_t level = 1; level <= 99; ++level) {
            auto i = input_for({packed[0].data(),packed[0].size()},level);
            i.raw_pilot = {base,base,base,base,base}; i.raw_sp = base;
            for (std::size_t field = 0; field < 5; ++field) {
                *streams(i)[field] = {packed[field].data(),(level+1U)/2U};
                sums[field] += terms[field][level-1U];
            }
            const GrownPilotValues expected{{std::min(255U,base+sums[0]),
                std::min(255U,base+sums[1]),std::min(255U,base+sums[2]),
                std::min(255U,base+sums[3]),base},std::min(255U,base+sums[4])};
            GrownPilotValues output{};
            check(growth::build_grown_pilot(i,output) == GrowthError::none,
                "every validated level and base accepted with exact span lengths");
            check(values(output) == values(expected), "unpacked-terms oracle across all levels");
            check(i.displayed_level == level && i.raw_sp == base &&
                i.raw_pilot.attack == base && i.raw_pilot.piloting == base &&
                i.raw_pilot.accuracy == base && i.raw_pilot.reaction == base &&
                i.raw_pilot.intuition == base, "input values unchanged");
        }
    }
    check(packed == before, "all packed streams unchanged");
}

void test_exact_boundaries_and_unused_tail() {
    std::array<std::uint8_t,50> bytes{};
    // At odd L99 only the HIGH nibble of the 50th byte contributes.
    bytes[49] = 0x70;
    auto i = input_for({bytes.data(),bytes.size()},99);
    GrownPilotValues high{};
    check(growth::build_grown_pilot(i,high) == GrowthError::none, "L99 exact50 bytes");
    check(values(high) == values(GrownPilotValues{{17,27,37,47,50},67}),
        "L99 uses final high nibble");
    bytes[49] = 0x7F;
    GrownPilotValues low{};
    check(growth::build_grown_pilot(i,low) == GrowthError::none, "L99 accepts any unused low nibble");
    check(values(high) == values(low), "L99 ignores final low nibble");
    i.displayed_level = 98;
    GrownPilotValues preceding{};
    check(growth::build_grown_pilot(i,preceding) == GrowthError::none, "L98 ignores extra byte");
    check(values(preceding) == values(GrownPilotValues{{10,20,30,40,50},60}),
        "L98 excludes fiftieth byte");
    const std::array<std::uint8_t,1> max_increment{{0xFF}};
    i = input_for({max_increment.data(),max_increment.size()},2);
    i.raw_pilot = {224,225,226,255,255}; i.raw_sp = 0;
    GrownPilotValues cap{};
    check(growth::build_grown_pilot(i,cap) == GrowthError::none, "cap boundary accepted");
    check(values(cap) == values(GrownPilotValues{{254,255,255,255,255},30}),
        "below/exact/above255 and maximum raw intuition");
    bytes.fill(0xFF);
    i = input_for({bytes.data(),bytes.size()},99);
    i.raw_pilot = {255,255,255,255,255}; i.raw_sp = 255;
    check(growth::build_grown_pilot(i,cap) == GrowthError::none, "maximum intermediate1740 safe");
    check(values(cap) == values(GrownPilotValues{{255,255,255,255,255},255}),
        "all grown values saturate without wrapping");
}

void test_sparse_positions_without_saturation() {
    // Every ability, nibble position and supported level, without early cap255
    // hiding an indexing error. Position99 is the unused low nibble at L99.
    std::array<std::array<std::uint8_t,50>,5> packed{};
    for (std::size_t field = 0; field < packed.size(); ++field) {
        for (std::size_t position = 0; position < 100; ++position) {
            packed[field][position/2] = (position%2 == 0) ? 0x10 : 0x01;
            for (std::uint32_t level = 1; level <= 99; ++level) {
                auto i = input_for({packed[0].data(),packed[0].size()},level);
                i.raw_pilot = {0,0,0,0,0}; i.raw_sp = 0;
                for (std::size_t n = 0; n < packed.size(); ++n) {
                    *streams(i)[n] = {packed[n].data(),packed[n].size()};
                }
                GrownPilotValues output{};
                std::array<std::uint32_t,6> expected{};
                expected[field == 4 ? 5 : field] = position < level ? 1U : 0U;
                check(growth::build_grown_pilot(i,output) == GrowthError::none,
                    "sparse impulse input accepted");
                check(values(output) == expected, "every nibble position and field without saturation");
            }
            packed[field][position/2] = 0;
        }
    }
}

void test_synthetic_prepared_pipeline() {
    // Deliberately synthetic, distinct streams; NOT Amuro or a mapped pilot.
    const std::array<std::array<std::uint8_t,2>,5> bytes{{
        {{0x12,0x3F}},{{0x45,0x6F}},{{0x78,0x9F}},{{0xAB,0xCF}},{{0xDE,0xFF}},
    }};
    auto input = input_for({bytes[0].data(),bytes[0].size()},3);
    for (std::size_t n = 0; n < bytes.size(); ++n) {
        *streams(input)[n] = {bytes[n].data(),bytes[n].size()};
    }
    GrownPilotValues grown{};
    check(growth::build_grown_pilot(input,grown) == GrowthError::none,
        "synthetic sample growth accepted");
    check(values(grown) == values(GrownPilotValues{{16,35,54,73,50},102}),
        "distinct fields and unchanged intuition, SP retained separately");
    const prepared::NeutralSfcInput combat{
        prepared::Profile::observed_neutral_sfc_values,
        {grown.pilot,{8,60},100}, {grown.pilot,{10,60},100}, {42,120},
        {prepared::TerrainResolution::explicit_sfc_coefficients,100,100,100,100,100},100,
    };
    core::PreparedCoreInput p{};
    check(prepared::build_prepared_input(combat,p) == prepared::BuildError::none,
        "grown PilotValues links to existing prepared builder");
    const std::array<std::uint32_t,14> actual{{p.pilot_attack_scaled,p.weapon_base_power,
        p.weapon_terrain_percent,p.attack_terrain_percent,p.attack_morale,p.defense_value,
        p.defense_terrain_percent,p.defense_morale,p.tile_damage_percent,p.weapon_accuracy,
        p.attacker_accuracy,p.defender_evasion,p.size_percent,p.tile_hit_percent}};
    const std::array<std::uint32_t,14> expected{{
        160,420,100,100,100,195,100,100,100,120,104,145,100,100}};
    check(actual == expected, "synthetic pipeline all fourteen fields");
    core::CoreResult result{};
    check(core::evaluate_prepared_core(p,result) == core::Error::none,
        "synthetic pipeline links to existing core");
    check(result.damage_core == 385 && result.hit_core == 79,
        "synthetic arithmetic core385/79, not a game battle result");
    check(grown.sp == 102 && grown.pilot.intuition == 50,
        "downstream builders leave grown output intact");
}
} // namespace

int main() {
    test_rejections();
    test_exhaustive_one_byte();
    test_all_levels();
    test_exact_boundaries_and_unused_tail();
    test_sparse_positions_without_saturation();
    test_synthetic_prepared_pipeline();
    std::cout << "PASS: " << checks << " checks; synthetic arithmetic/domain tests\n"
        << "PASS: growth -> prepared fourteen inputs -> core (synthetic385/79)\n"
        << "Game growth-table golden vectors: 0; game executions/hooks: 0\n";
}

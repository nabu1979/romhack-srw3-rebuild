// SPDX-License-Identifier: MIT
#include "sfc_final_adapter.hpp"
#include "sfc_core.hpp"

#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <tuple>
#include <utility>

using namespace srw3::sfc_final_adapter;
namespace {
std::uint64_t checks = 0;
std::uint64_t exhaustive_final_cases = 0;
constexpr auto huge = std::numeric_limits<std::uint32_t>::max();

void check(bool ok, const char* message) {
    ++checks;
    if (!ok) {
        std::cerr << "FAIL: " << message << '\n';
        std::exit(1);
    }
}

auto fields(const Input& i) {
    return std::make_tuple(i.profile, i.neutral_evidence, i.spirit_projection,
        i.ps1_result_flags, i.ps1_action, i.ps1_linked_index,
        i.projected_spirit_bits, i.unsupported_effects, i.current_hp,
        i.core_damage);
}

auto fields(const Result& r) {
    return std::make_tuple(r.resolution_origin, r.hit, r.natural_critical,
        r.heat, r.core_trace, r.core_present, r.after_defend,
        r.hit_stages_present, r.after_double, r.before_hp_cap,
        r.damage_result, r.lethal, r.ps1_result_flags, r.ps1_action);
}

Input ordinary_input() {
    Input i{};
    i.profile = Profile::ps1_resolved_sfc_ordinary_v1;
    i.neutral_evidence = NeutralEvidence::declared_neutral_fixture;
    i.spirit_projection = SpiritProjection::ps1_unit_work_plus_8_heat_mercy_soul;
    i.ps1_result_flags = 2;
    i.ps1_action = 0;
    i.ps1_linked_index = 0xff;
    i.current_hp = 20000;
    i.core_damage = 651;
    return i;
}

Result sentinel() {
    Result r{};
    r.resolution_origin = static_cast<ResolutionOrigin>(0x91U);
    r.hit = true;
    r.natural_critical = true;
    r.heat = true;
    r.core_trace = static_cast<CoreTrace>(0x92U);
    r.core_present = true;
    r.after_defend = 9001;
    r.hit_stages_present = true;
    r.after_double = 9002;
    r.before_hp_cap = 9003;
    r.damage_result = 9004;
    r.lethal = true;
    r.ps1_result_flags = 9005;
    r.ps1_action = 9006;
    return r;
}

void reject(const Input& i, Error expected) {
    const auto before = fields(i);
    auto output = sentinel();
    const auto old_output = fields(output);
    check(evaluate(i, output) == expected, "specific error returned");
    check(fields(output) == old_output, "every rejected output field unchanged");
    check(fields(i) == before, "rejected input unchanged");
}

std::uint32_t action_for(std::uint32_t mode) {
    return mode == 0x20U ? 0xfcU : mode == 0x30U ? 0xfdU : 0U;
}

Result accept_and_compare(const Input& i, bool repeat = false) {
    const auto before = fields(i);
    auto output = sentinel();
    check(evaluate(i, output) == Error::none, "supported input accepted");
    check(fields(i) == before, "accepted input unchanged");
    const bool hit = (i.ps1_result_flags & 2U) != 0;
    const bool critical = (i.ps1_result_flags & 4U) != 0;
    const bool heat = i.projected_spirit_bits != 0;
    srw3::sfc_reference::OrdinaryResult expected{};
    const srw3::sfc_reference::ResolvedOrdinaryInput resolved{
        srw3::sfc_reference::FinalProfile::observed_sfc_neutral_ordinary,
        i.core_damage.value_or(0U), i.current_hp, hit,
        (i.ps1_result_flags & 0x30U) == 0x20U, critical || heat};
    check(srw3::sfc_reference::evaluate_resolved_ordinary(resolved, expected) ==
          srw3::sfc_reference::Error::none, "direct arithmetic dependency accepts");
    check(output.resolution_origin == ResolutionOrigin::ps1_resolved &&
          output.hit == hit && output.natural_critical == critical &&
          output.heat == heat, "origin and resolved outcome metadata preserved");
    check(output.core_present == i.core_damage.has_value() &&
          output.core_trace == (i.core_damage.has_value() ? CoreTrace::provided :
                               CoreTrace::omitted_on_miss), "core availability is explicit");
    check(output.after_defend == (i.core_damage.has_value() ?
          std::optional<std::uint32_t>{expected.after_defend} : std::nullopt),
          "after-defend missing and zero remain distinct");
    check(output.hit_stages_present == expected.hit_stages_present &&
          output.after_double == expected.after_double &&
          output.before_hp_cap == expected.before_hp_cap &&
          output.damage_result == expected.damage_result &&
          output.lethal == expected.lethal, "all arithmetic comes from reference finalizer");
    const auto expected_flags = (i.ps1_result_flags & ~8U) |
                                (expected.lethal ? 8U : 0U);
    check(output.ps1_result_flags == expected_flags,
          "only PS1 kill changes; natural crit, bit0 and action mode preserved");
    check(output.ps1_action == i.ps1_action, "defender action preserved exactly");
    check((output.ps1_result_flags & ~0x3fU) == 0 &&
          output.damage_result <= i.current_hp, "output width and HP bound");
    if (repeat) {
        Result repeated{};
        check(evaluate(i, repeated) == Error::none &&
              fields(repeated) == fields(output), "repeated evaluation is deterministic");
    }
    return output;
}

void test_named_differences() {
    struct Fixture {
        std::uint32_t core, flags, heat, hp, damage, result_flags;
        bool lethal;
    };
    // Synthetic scalar expectations, not newly observed game outcomes.
    const Fixture cases[] = {
        {651,0x26,0,20000,650,0x26,false}, // floor-half before doubling
        {651,0x06,0x20000,20000,1302,0x06,false}, // crit OR heat, once
        {651,0x02,0x20000,20000,1302,0x02,false}, // heat does not set crit4
        {3,0x26,0,20000,2,0x26,false},
        {1,0x26,0,20000,1,0x26,false},
        {0,0x02,0,20000,1,0x02,false},
        {10200,0x02,0,65535,10200,0x02,false},
        {10200,0x06,0,65535,9999,0x06,false},
        {10200,0x02,0x20000,65535,9999,0x02,false},
        {650,0x02,0,649,649,0x0a,true},
        {650,0x02,0,650,650,0x0a,true},
        {650,0x02,0,651,650,0x02,false},
        {0,0x02,0,0,0,0x0a,true}, // artificial hit/HP0 domain boundary
        {0,0x00,0,0,0,0x00,false}, // miss skips HP0 lethal stage
        {1,0x0a,0,100,1,0x02,false}, // stale PS1 kill8 is cleared
        {201,0x32,0,20000,201,0x32,false}, // evade mode is not defend
        {651,0x03,0,20000,651,0x03,false}, // opaque bit0 preserved
        {651,0x07,0,20000,1302,0x07,false},
        {651,0x0b,0,20000,651,0x03,false},
        {651,0x0f,0,1302,1302,0x0f,true},
        {651,0x21,0x20000,0,0,0x21,false}, // miss with supplied core and heat
    };
    for (const auto& f : cases) {
        auto i = ordinary_input();
        i.core_damage = f.core;
        i.ps1_result_flags = f.flags;
        i.ps1_action = action_for(f.flags & 0x30U);
        i.projected_spirit_bits = f.heat;
        i.current_hp = f.hp;
        const auto r = accept_and_compare(i, true);
        check(r.damage_result == f.damage && r.ps1_result_flags == f.result_flags &&
              r.lethal == f.lethal, "named independently pinned difference case");
    }
}

void test_missing_core() {
    for (const auto mode : {0U,0x20U,0x30U}) {
        for (const auto lower : {0U,1U,8U,9U}) {
            for (const auto hp : {0U,65535U}) {
                for (const auto heat : {0U,0x20000U}) {
                    auto i = ordinary_input();
                    i.ps1_result_flags = mode | lower;
                    i.ps1_action = action_for(mode);
                    i.projected_spirit_bits = heat;
                    i.current_hp = hp;
                    i.core_damage.reset();
                    const auto r = accept_and_compare(i, true);
                    check(!r.core_present && !r.after_defend.has_value() &&
                          r.core_trace == CoreTrace::omitted_on_miss &&
                          !r.hit_stages_present && r.after_double == 0 &&
                          r.before_hp_cap == 0 && r.damage_result == 0 && !r.lethal,
                          "missing miss core never fabricated as an evaluated zero");
                    i.ps1_result_flags |= 2U;
                    reject(i, Error::missing_hit_core);
                    i.core_damage = 0;
                    const auto zero = accept_and_compare(i);
                    check(zero.core_present && zero.after_defend.has_value() &&
                          *zero.after_defend == 0, "genuine zero hit core is present");
                }
            }
        }
    }
}

void test_rejections() {
    reject(Input{}, Error::unknown_profile);
    for (const auto tag : {0U,2U,huge}) {
        auto i = ordinary_input();
        i.profile = static_cast<Profile>(tag);
        reject(i, Error::unknown_profile);
        i = ordinary_input();
        i.neutral_evidence = static_cast<NeutralEvidence>(tag);
        reject(i, Error::undeclared_neutral_context);
        i = ordinary_input();
        i.spirit_projection = static_cast<SpiritProjection>(tag);
        reject(i, Error::unknown_spirit_projection);
    }
    for (const auto bad : {10201U,32767U,32768U,65535U,huge}) {
        for (const auto flags : {0U,2U}) {
            auto i = ordinary_input();
            i.ps1_result_flags = flags;
            i.core_damage = bad;
            reject(i, Error::outside_core_domain);
        }
    }
    for (const auto bad : {65536U,huge}) {
        auto i = ordinary_input();
        i.current_hp = bad;
        reject(i, Error::outside_field_width);
        i = ordinary_input();
        i.ps1_result_flags = bad;
        reject(i, Error::outside_field_width);
    }
    for (const auto bad : {256U,huge}) {
        auto i = ordinary_input();
        i.ps1_action = bad;
        reject(i, Error::outside_field_width);
        i = ordinary_input();
        i.ps1_linked_index = bad;
        reject(i, Error::outside_field_width);
    }
    for (std::uint32_t bit = 0; bit < 32; ++bit) {
        const auto flag = std::uint32_t{1} << bit;
        auto i = ordinary_input();
        i.projected_spirit_bits = flag;
        if (bit == 17) accept_and_compare(i);
        else reject(i, Error::unsupported_spirit_bits);
        i = ordinary_input();
        i.unsupported_effects = flag;
        reject(i, Error::unsupported_effects);
    }
    for (const auto bad : {0x08420000U, huge}) {
        auto i = ordinary_input();
        i.projected_spirit_bits = bad;
        reject(i, Error::unsupported_spirit_bits);
    }
    auto i = ordinary_input();
    i.unsupported_effects = huge;
    reject(i, Error::unsupported_effects);
    i = ordinary_input();
    i.ps1_result_flags = 4;
    reject(i, Error::critical_on_miss);
    i.core_damage.reset();
    reject(i, Error::critical_on_miss);
}

void test_all_flags_actions_and_links() {
    std::uint32_t accepted_flags = 0;
    for (std::uint32_t flags = 0; flags <= 65535; ++flags) {
        auto i = ordinary_input();
        i.ps1_result_flags = flags;
        i.ps1_action = action_for(flags & 0x30U);
        if ((flags & 0xffc0U) != 0) reject(i, Error::unsupported_result_flags);
        else if ((flags & 0x30U) == 0x10U) reject(i, Error::unsupported_action_mode);
        else if ((flags & 6U) == 4U) reject(i, Error::critical_on_miss);
        else { ++accepted_flags; accept_and_compare(i); }
    }
    check(accepted_flags == 36, "exactly 36 valid u16 flag combinations with matched actions");
    std::uint32_t accepted_actions = 0;
    for (std::uint32_t action = 0; action <= 255; ++action) {
        for (const auto mode : {0U,0x10U,0x20U,0x30U}) {
            auto i = ordinary_input();
            i.ps1_action = action;
            i.ps1_result_flags = mode | 2U;
            if (mode == 0x10U) reject(i, Error::unsupported_action_mode);
            else if (action > 17 && action != 0xfc && action != 0xfd)
                reject(i, Error::unsupported_action);
            else if (mode != (action == 0xfcU ? 0x20U : action == 0xfdU ? 0x30U : 0U))
                reject(i, Error::action_mode_mismatch);
            else { ++accepted_actions; accept_and_compare(i); }
        }
    }
    check(accepted_actions == 20, "18 weapon actions plus defend and evade modes");
    for (std::uint32_t linked = 0; linked <= 255; ++linked) {
        auto i = ordinary_input();
        i.ps1_linked_index = linked;
        if (linked == 255) accept_and_compare(i);
        else reject(i, Error::unsupported_linked_result);
    }
}

void test_all_cores_resolved_states_and_hp_boundaries() {
    for (std::uint32_t core = 0; core <= 10200; ++core) {
        for (const auto hp : {0U,1U,649U,650U,651U,9999U,10200U,65535U}) {
            for (const auto mode : {0U,0x20U,0x30U}) {
                for (const bool hit : {false,true}) {
                    for (const bool critical : {false,true}) {
                        if (!hit && critical) continue;
                        for (const bool heat : {false,true}) {
                            auto i = ordinary_input();
                            i.core_damage = core;
                            i.current_hp = hp;
                            // Exercise opaque bit0 and stale kill independently
                            // across neighboring core inputs.
                            i.ps1_result_flags = mode | (hit ? 2U : 0U) |
                                (critical ? 4U : 0U) | (core & 1U) |
                                ((core & 2U) != 0 ? 8U : 0U);
                            i.ps1_action = action_for(mode);
                            i.projected_spirit_bits = heat ? 0x20000U : 0U;
                            accept_and_compare(i);
                            ++exhaustive_final_cases;
                        }
                    }
                }
            }
        }
    }
    check(exhaustive_final_cases == 1468944, "complete declared core/state/HP cross product");
}
} // namespace

int main() {
    static_assert(noexcept(evaluate(std::declval<const Input&>(),
                                    std::declval<Result&>())));
    test_named_differences();
    test_missing_core();
    test_rejections();
    test_all_flags_actions_and_links();
    test_all_cores_resolved_states_and_hp_boundaries();
    std::cout << "PASS: " << checks << " checks; 21 synthetic named differences; "
              << "48 missing-core combinations; 65536 flag words; 1024 action/mode pairs; "
              << "256 linked bytes; " << exhaustive_final_cases
              << " synthetic core/state/HP cases; no game execution.\n";
}

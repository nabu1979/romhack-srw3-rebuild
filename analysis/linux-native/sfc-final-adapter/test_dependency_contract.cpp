// SPDX-License-Identifier: MIT
// This separate executable intentionally substitutes a recording test double
// for the finalizer. It verifies delegation, not the SFC arithmetic itself.
#include "sfc_final_adapter.hpp"
#include "sfc_core.hpp"

#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <tuple>

namespace recorder {
std::uint32_t calls = 0;
srw3::sfc_reference::ResolvedOrdinaryInput last{};
srw3::sfc_reference::OrdinaryResult result{};
auto error = srw3::sfc_reference::Error::none;
}

namespace srw3::sfc_reference {
Error evaluate_resolved_ordinary(const ResolvedOrdinaryInput& i,
                                 OrdinaryResult& output) noexcept {
    ++recorder::calls;
    recorder::last = i;
    // Deliberately assign even on failure. The adapter must never publish
    // scratch results from a failed dependency call.
    output = recorder::result;
    return recorder::error;
}
} // namespace srw3::sfc_reference

using namespace srw3::sfc_final_adapter;
namespace {
std::uint32_t checks = 0;
void check(bool ok, const char* message) {
    ++checks;
    if (!ok) {
        std::cerr << "FAIL: " << message << '\n';
        std::exit(1);
    }
}
auto fields(const Result& r) {
    return std::make_tuple(r.resolution_origin, r.hit, r.natural_critical,
        r.heat, r.core_trace, r.core_present, r.after_defend,
        r.hit_stages_present, r.after_double, r.before_hp_cap,
        r.damage_result, r.lethal, r.ps1_result_flags, r.ps1_action);
}
Input valid() {
    Input i{};
    i.profile = Profile::ps1_resolved_sfc_ordinary_v1;
    i.neutral_evidence = NeutralEvidence::declared_neutral_fixture;
    i.spirit_projection = SpiritProjection::ps1_unit_work_plus_8_heat_mercy_soul;
    i.ps1_result_flags = 0x2b;
    i.ps1_action = 0xfc;
    i.ps1_linked_index = 0xff;
    i.projected_spirit_bits = 0x20000;
    i.current_hp = 20000;
    i.core_damage = 651;
    return i;
}
void test_exact_delegation() {
    auto i = valid();
    recorder::calls = 0;
    recorder::error = srw3::sfc_reference::Error::none;
    recorder::result = {7,true,11,12,13,false,0xffff};
    Result r{};
    check(evaluate(i,r) == Error::none && recorder::calls == 1,
          "one existing-finalizer call per accepted input");
    const auto& c = recorder::last;
    check(c.profile == srw3::sfc_reference::FinalProfile::observed_sfc_neutral_ordinary &&
          c.core_damage == 651 && c.current_hp == 20000 && c.hit && c.defend && c.doubled,
          "exact scalar projection passed to finalizer");
    check(r.after_defend == 7 && r.after_double == 11 && r.before_hp_cap == 12 &&
          r.damage_result == 13 && !r.lethal, "arithmetic stages delegated, not reimplemented");
    check(r.ps1_result_flags == 0x23 && !r.natural_critical && r.heat,
          "poison SFC flags never copied, heat does not synthesize critical4");
    i.ps1_result_flags |= 4U;
    recorder::calls = 0;
    check(evaluate(i,r) == Error::none && recorder::calls == 1 &&
          recorder::last.doubled && r.natural_critical && r.heat &&
          r.ps1_result_flags == 0x27, "critical OR heat is one boolean and one call");
    i = valid();
    i.ps1_result_flags = 9;
    i.ps1_action = 0;
    i.current_hp = 0;
    i.core_damage.reset();
    recorder::result = {0,false,0,0,0,false,0x8120};
    recorder::calls = 0;
    check(evaluate(i,r) == Error::none && recorder::calls == 1 &&
          !recorder::last.hit && recorder::last.core_damage == 0,
          "missing-core miss delegates a placeholder once");
    check(!r.core_present && !r.after_defend.has_value() &&
          r.core_trace == CoreTrace::omitted_on_miss &&
          r.ps1_result_flags == 1 && !r.lethal,
          "placeholder and SFC miss flags never published as PS1 values");
}
void test_dependency_failure_is_atomic() {
    const auto i = valid();
    Result r{};
    r.resolution_origin = static_cast<ResolutionOrigin>(98);
    r.hit = r.natural_critical = r.heat = r.core_present = true;
    r.core_trace = static_cast<CoreTrace>(99);
    r.after_defend = 123;
    r.hit_stages_present = r.lethal = true;
    r.after_double = 234;
    r.before_hp_cap = 345;
    r.damage_result = 456;
    r.ps1_result_flags = 567;
    r.ps1_action = 678;
    const auto before = fields(r);
    for (const auto error : {srw3::sfc_reference::Error::outside_prepared_domain,
                            srw3::sfc_reference::Error::unknown_final_profile,
                            srw3::sfc_reference::Error::outside_final_domain}) {
        recorder::calls = 0;
        recorder::error = error;
        check(evaluate(i,r) == Error::reference_core_rejected && recorder::calls == 1,
              "unexpected dependency error mapped without retry");
        check(fields(r) == before, "dependency failure leaves all output fields unchanged");
    }
}
void test_rejection_precedes_dependency() {
    std::array<Input,15> bad{};
    for (auto& i : bad) i = valid();
    bad[0].profile = Profile::unknown;
    bad[1].neutral_evidence = NeutralEvidence::unknown;
    bad[2].spirit_projection = SpiritProjection::unknown;
    bad[3].ps1_result_flags = 65536;
    bad[4].current_hp = 65536;
    bad[5].ps1_result_flags |= 0x40;
    bad[6].ps1_result_flags = 0x12;
    bad[7].ps1_action = 0xfb;
    bad[8].ps1_action = 0xfd;
    bad[9].ps1_linked_index = 0;
    bad[10].projected_spirit_bits = 0x08000000;
    bad[11].unsupported_effects = 1;
    bad[12].ps1_result_flags = 0x24;
    bad[13].core_damage.reset();
    bad[14].core_damage = 10201;
    for (const auto& i : bad) {
        recorder::calls = 0;
        recorder::error = srw3::sfc_reference::Error::none;
        Result r{};
        const auto before = fields(r);
        check(evaluate(i,r) != Error::none && recorder::calls == 0,
              "invalid input rejected before any dependency call");
        check(fields(r) == before, "early rejection has no output side effects");
    }
}
} // namespace

int main() {
    test_exact_delegation();
    test_dependency_failure_is_atomic();
    test_rejection_precedes_dependency();
    std::cout << "PASS dependency contract: " << checks
              << " checks; one-call delegation, pre-call rejection, poisoned SFC flags, "
              << "dependency failure atomicity; test double only.\n";
}

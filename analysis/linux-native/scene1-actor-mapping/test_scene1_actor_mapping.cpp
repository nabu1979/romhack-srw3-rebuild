#include "scene1_actor_mapping.hpp"

#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <type_traits>
#include <utility>

using namespace srw3::scene1_actor_mapping;
namespace {

std::uint64_t checks = 0;
std::uint64_t lookups = 0;
std::uint64_t numeric_substitutions = 0;
std::uint64_t revision_substitutions = 0;
std::uint64_t cross_products = 0;
std::uint64_t synthetic_tuples = 0;

template<class... Types> struct DistinctFields;
template<> struct DistinctFields<> : std::true_type {};
template<class First, class... Rest>
struct DistinctFields<First, Rest...> : std::bool_constant<
    (!std::is_same_v<First, Rest> && ...) &&
    (!std::is_constructible_v<First, Rest> && ...) &&
    (!std::is_constructible_v<Rest, First> && ...) &&
    DistinctFields<Rest...>::value> {};

template<class T> constexpr bool checked_numeric_boundary =
    std::is_constructible_v<T, std::uint32_t> &&
    std::is_trivially_copyable_v<T> &&
    !std::is_convertible_v<std::uint32_t, T> &&
    !std::is_convertible_v<T, std::uint32_t> &&
    !std::is_constructible_v<T, std::uint64_t> &&
    !std::is_constructible_v<T, std::int64_t> &&
    !std::is_constructible_v<T, std::int32_t> &&
    !std::is_constructible_v<T, std::uint16_t> &&
    !std::is_constructible_v<T, bool> &&
    !std::is_constructible_v<T, float> &&
    !std::is_constructible_v<T, double> &&
    sizeof(T) == sizeof(std::uint32_t);

static_assert(DistinctFields<Ps1SceneSelector, Ps1RobotStatId, Ps1PilotStatId,
    Ps1WeaponStatId, Ps1MountSlot, SfcScenarioIndex, SfcUnitStatId,
    SfcPilotStatId, SfcWeaponStatId, SfcMountSlot>::value);
static_assert(checked_numeric_boundary<Ps1SceneSelector>);
static_assert(checked_numeric_boundary<Ps1RobotStatId>);
static_assert(checked_numeric_boundary<Ps1PilotStatId>);
static_assert(checked_numeric_boundary<Ps1WeaponStatId>);
static_assert(checked_numeric_boundary<Ps1MountSlot>);
static_assert(checked_numeric_boundary<SfcScenarioIndex>);
static_assert(checked_numeric_boundary<SfcUnitStatId>);
static_assert(checked_numeric_boundary<SfcPilotStatId>);
static_assert(checked_numeric_boundary<SfcWeaponStatId>);
static_assert(checked_numeric_boundary<SfcMountSlot>);
static_assert(!std::is_convertible_v<Ps1SourceRevision, SfcSourceRevision>);
static_assert(!std::is_convertible_v<std::uint32_t, Ps1SourceRevision>);
static_assert(!std::is_convertible_v<std::uint32_t, SfcSourceRevision>);
static_assert(!std::is_convertible_v<SfcCombatSource, Ps1ActorKey>);
static_assert(noexcept(lookup_scene1_actor(
    std::declval<const Scene1LookupRequest&>(), std::declval<SfcCombatSource&>())));

constexpr std::array<Ps1SourceRevision, 2> ps1_sources{{
    Ps1SourceRevision::original_slps02530_c15799c0,
    Ps1SourceRevision::ui_integrated_2c8fb04e}};
constexpr std::array<Ps1ActorKey, 3> known{{
    {Ps1SceneSelector{1U}, Ps1RobotStatId{1U}, Ps1PilotStatId{181U},
     Ps1WeaponStatId{1U}, Ps1MountSlot{0U}},
    {Ps1SceneSelector{1U}, Ps1RobotStatId{1U}, Ps1PilotStatId{181U},
     Ps1WeaponStatId{2U}, Ps1MountSlot{1U}},
    {Ps1SceneSelector{1U}, Ps1RobotStatId{1U}, Ps1PilotStatId{181U},
     Ps1WeaponStatId{3U}, Ps1MountSlot{2U}},
}};
constexpr SfcCombatSource sentinel{
    static_cast<SfcSourceRevision>(4000000001U), SfcScenarioIndex{4000000002U},
    SfcUnitStatId{4000000003U}, SfcPilotStatId{4000000004U},
    SfcWeaponStatId{4000000005U}, SfcMountSlot{4000000006U},
    static_cast<DocumentedCorrespondence>(4000000007U)};

void check(bool ok, const char* message) {
    ++checks;
    if (!ok) {
        std::cerr << "FAIL: " << message << "; lookup=" << lookups << '\n';
        std::exit(1);
    }
}

std::array<std::uint32_t, 7> values(const Scene1LookupRequest& request) {
    return {static_cast<std::uint32_t>(request.sources.ps1),
            static_cast<std::uint32_t>(request.sources.sfc),
            request.actor.scene.value(), request.actor.robot.value(),
            request.actor.pilot.value(), request.actor.weapon.value(),
            request.actor.mount_slot.value()};
}
std::array<std::uint32_t, 7> values(const SfcCombatSource& out) {
    return {static_cast<std::uint32_t>(out.revision), out.scenario.value(),
            out.unit.value(), out.pilot.value(), out.weapon.value(),
            out.mount_slot.value(), static_cast<std::uint32_t>(out.evidence)};
}

Scene1LookupRequest request_for(const Ps1ActorKey& actor, Ps1SourceRevision ps1) {
    return {{ps1, SfcSourceRevision::original_1edfef0c}, actor};
}

// Independently enumerated expected full tuples, not implementation helpers.
// Positions: PS1 source, SFC source, PS1 scene, robot, pilot, weapon, slot.
const std::array<std::array<std::uint32_t, 7>, 6> admitted{{
    {{1, 1, 1, 1, 181, 1, 0}}, {{1, 1, 1, 1, 181, 2, 1}},
    {{1, 1, 1, 1, 181, 3, 2}}, {{2, 1, 1, 1, 181, 1, 0}},
    {{2, 1, 1, 1, 181, 2, 1}}, {{2, 1, 1, 1, 181, 3, 2}},
}};
const std::array<std::array<std::uint32_t, 7>, 3> expected_output{{
    {{1, 0, 39, 3, 52, 0, 1}},
    {{1, 0, 39, 3, 56, 1, 2}},
    {{1, 0, 39, 3, 362, 2, 3}},
}};

LookupError expected_error(const Scene1LookupRequest& request) {
    const auto raw = values(request);
    if ((raw[0] != 1U && raw[0] != 2U) || raw[1] != 1U)
        return LookupError::unsupported_source_revision;
    for (std::size_t field = 2; field < raw.size(); ++field)
        if (raw[field] > 65535U) return LookupError::numeric_field_out_of_range;
    for (const auto& complete_tuple : admitted)
        if (raw == complete_tuple) return LookupError::none;
    return LookupError::undocumented_tuple;
}

void check_lookup(const Scene1LookupRequest& request,
                  SfcCombatSource initial_output = sentinel) {
    ++lookups;
    const auto before_input = values(request);
    const auto before_output = values(initial_output);
    const auto result = lookup_scene1_actor(request, initial_output);
    check(values(request) == before_input, "both source tags and PS1 IDs preserved");
    check(result == expected_error(request), "exact expected result/error precedence");
    if (result == LookupError::none) {
        const auto slot = static_cast<std::size_t>(request.actor.mount_slot.value());
        check(slot < expected_output.size(), "no unexpected successful mount slot");
        check(values(initial_output) == expected_output[slot],
              "only exact SFC combat-source metadata returned");
    } else {
        check(values(initial_output) == before_output,
              "every failed lookup preserves complete output");
    }
}

void replace_field(Ps1ActorKey& actor, unsigned field, std::uint32_t value) {
    switch (field) {
    case 0: actor.scene = Ps1SceneSelector{value}; break;
    case 1: actor.robot = Ps1RobotStatId{value}; break;
    case 2: actor.pilot = Ps1PilotStatId{value}; break;
    case 3: actor.weapon = Ps1WeaponStatId{value}; break;
    case 4: actor.mount_slot = Ps1MountSlot{value}; break;
    default: std::abort();
    }
}

void test_known_and_reuse() {
    check(sizeof(original_ps1_sha256) == 65 && sizeof(current_ui_ps1_sha256) == 65 &&
          sizeof(original_sfc_sha256) == 65, "full SHA-256 metadata retained");
    check_lookup({});
    for (const auto ps1 : ps1_sources) {
        auto reused = sentinel;
        for (const auto& actor : known) {
            const auto request = request_for(actor, ps1);
            check_lookup(request);
            check(lookup_scene1_actor(request, reused) == LookupError::none,
                  "repeated output may be replaced on success");
            check_lookup(request, reused);
            auto rejected = request;
            rejected.actor.pilot = Ps1PilotStatId{151U};
            check_lookup(rejected, reused);
            rejected.actor.pilot = Ps1PilotStatId{10U};
            check_lookup(rejected, reused);
            rejected.sources.ps1 = static_cast<Ps1SourceRevision>(0xffffffffU);
            check_lookup(rejected, reused);
        }
    }
}

void test_source_revisions() {
    for (const auto ps1 : {0U, 1U, 2U, 3U, 255U, 65535U, 65536U, 0xffffffffU}) {
        for (const auto sfc : {0U, 1U, 2U, 255U, 65535U, 65536U, 0xffffffffU}) {
            for (const auto& actor : known)
                check_lookup({{static_cast<Ps1SourceRevision>(ps1),
                               static_cast<SfcSourceRevision>(sfc)}, actor});
        }
    }
    // Enumerate every uint16 tag value in each revision coordinate. Revision
    // enums store uint32, so the wider boundary values above are tested too.
    for (const auto& actor : known) {
        for (std::uint32_t value = 0; value <= 65535U; ++value) {
            ++revision_substitutions;
            check_lookup(request_for(actor, static_cast<Ps1SourceRevision>(value)));
            for (const auto ps1 : ps1_sources) {
                ++revision_substitutions;
                check_lookup({{ps1, static_cast<SfcSourceRevision>(value)}, actor});
            }
        }
    }
    for (const auto ps1 : ps1_sources)
        for (const auto& actor : known)
            for (unsigned bit = 16; bit < 32; ++bit) {
                auto request = request_for(actor, ps1);
                request.sources.ps1 = static_cast<Ps1SourceRevision>(
                    static_cast<std::uint32_t>(ps1) | (1U << bit));
                check_lookup(request);
                request = request_for(actor, ps1);
                request.sources.sfc = static_cast<SfcSourceRevision>(1U | (1U << bit));
                check_lookup(request);
            }
}

void test_complete_cross_products() {
    // All recombinations of these candidates, including same-name pilots,
    // historical GM/enemy mappings, SFC IDs, Mazinger variants, and bad slots.
    for (const auto ps1 : ps1_sources)
        for (const auto scene : {0U, 1U, 2U, 65535U})
            for (const auto robot : {0U, 1U, 30U, 36U, 37U, 39U, 211U, 224U, 65535U})
                for (const auto pilot : {0U, 3U, 10U, 45U, 85U, 151U, 170U, 181U, 322U, 65535U})
                    for (const auto weapon : {0U, 1U, 2U, 3U, 34U, 51U, 52U,
                                              56U, 120U, 362U, 784U, 825U, 65535U})
                        for (const auto slot : {0U, 1U, 2U, 3U, 4U, 65535U}) {
                            ++cross_products;
                            check_lookup(request_for(
                                {Ps1SceneSelector{scene}, Ps1RobotStatId{robot},
                                 Ps1PilotStatId{pilot}, Ps1WeaponStatId{weapon},
                                 Ps1MountSlot{slot}}, ps1));
                        }
}

void test_exhaustive_single_field_substitutions() {
    // Exhaustive per coordinate around each admitted tuple and supported
    // source pair; not an exhaustive Cartesian search of the entire space.
    for (const auto ps1 : ps1_sources)
        for (const auto& seed : known)
            for (unsigned field = 0; field < 5; ++field)
                for (std::uint32_t value = 0; value <= 65535U; ++value) {
                    auto actor = seed;
                    replace_field(actor, field, value);
                    ++numeric_substitutions;
                    check_lookup(request_for(actor, ps1));
                }
}

void test_wide_values_and_precedence() {
    for (const auto ps1 : ps1_sources)
        for (const auto& seed : known)
            for (unsigned field = 0; field < 5; ++field)
                for (const auto value : {65536U, 65537U, 65538U, 65539U, 65717U,
                                          0x80000000U, 0xffff0000U, 0xffff0001U,
                                          0xffff00b5U, 0xffffffffU}) {
                    auto actor = seed;
                    replace_field(actor, field, value);
                    auto request = request_for(actor, ps1);
                    check_lookup(request);
                    request.actor.pilot = Ps1PilotStatId{0xffffffffU};
                    check_lookup(request);
                    request.sources.sfc = SfcSourceRevision::unknown;
                    check_lookup(request);
                }
    // Each supported value with all possible nonzero bits 16..31 is checked
    // individually: high bits must never be discarded before matching.
    for (const auto ps1 : ps1_sources)
        for (const auto& seed : known)
            for (unsigned field = 0; field < 5; ++field)
                for (unsigned bit = 16; bit < 32; ++bit) {
                    auto actor = seed;
                    const auto raw = values(request_for(actor, ps1));
                    replace_field(actor, field, raw[field + 2U] | (1U << bit));
                    check_lookup(request_for(actor, ps1));
                }
}

void test_synthetic_requests() {
    // Test-only deterministic generator, never used by the lookup object.
    std::uint32_t state = 0x78c14d39U;
    auto next = [&]() {
        state = state * 1664525U + 1013904223U;
        return state;
    };
    for (unsigned n = 0; n < 10000; ++n) {
        const std::uint32_t mask = n % 2U == 0 ? 65535U : 0xffffffffU;
        const auto scene = next() & mask;
        const auto robot = next() & mask;
        const auto pilot = next() & mask;
        const auto weapon = next() & mask;
        const auto slot = next() & mask;
        const auto ps1 = ps1_sources[n % 2U];
        const SfcCombatSource initial{
            static_cast<SfcSourceRevision>(next()), SfcScenarioIndex{next()},
            SfcUnitStatId{next()}, SfcPilotStatId{next()}, SfcWeaponStatId{next()},
            SfcMountSlot{next()}, static_cast<DocumentedCorrespondence>(next())};
        ++synthetic_tuples;
        check_lookup(request_for({Ps1SceneSelector{scene}, Ps1RobotStatId{robot},
                                  Ps1PilotStatId{pilot}, Ps1WeaponStatId{weapon},
                                  Ps1MountSlot{slot}}, ps1), initial);
    }
}

} // namespace

int main() {
    test_known_and_reuse();
    test_source_revisions();
    test_complete_cross_products();
    test_exhaustive_single_field_substitutions();
    test_wide_values_and_precedence();
    test_synthetic_requests();
    std::cout << "PASS {\"checks\":" << checks << ",\"lookups\":" << lookups
              << ",\"numeric_single_field_substitutions\":" << numeric_substitutions
              << ",\"revision_single_field_substitutions\":" << revision_substitutions
              << ",\"candidate_cross_products\":" << cross_products
              << ",\"synthetic_tuples\":" << synthetic_tuples << "}\n";
}

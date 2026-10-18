// SPDX-License-Identifier: MIT
#include "sfc_id_mapping.hpp"

#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <type_traits>
#include <utility>

using namespace srw3::sfc_id_mapping_proposal;
namespace {
std::uint64_t checks = 0;
constexpr EvidenceSourcePair source{
    Ps1EvidenceRevision::original_slps02530_c15799c0,
    SfcEvidenceRevision::original_1edfef0c};
constexpr Ps1ActorKey gm{Ps1UnitId{211U}, Ps1PilotId{170U}, Ps1WeaponId{784U}};
constexpr Ps1ActorKey enemy{Ps1UnitId{224U}, Ps1PilotId{322U}, Ps1WeaponId{825U}};
constexpr std::array<Ps1ActorKey, 2> known{{gm, enemy}};
constexpr DocumentedActorMapping sentinel{
    EvidenceRow::unknown, SfcUnitId{60001U},
    {{{SfcPilotId{60002U}, SfcPilotId{60003U}}}, 60004,
     PilotAbilityIdentity::unknown}, SfcWeaponId{60005U}};

static_assert(!std::is_convertible_v<std::uint32_t, Ps1UnitId>);
static_assert(!std::is_constructible_v<Ps1UnitId, std::uint64_t>);
static_assert(!std::is_constructible_v<Ps1UnitId, std::int64_t>);
static_assert(!std::is_constructible_v<Ps1UnitId, int>);
static_assert(!std::is_constructible_v<Ps1UnitId, double>);
static_assert(!std::is_constructible_v<Ps1UnitId, bool>);
static_assert(!std::is_constructible_v<Ps1UnitId, Ps1PilotId>);
static_assert(!std::is_constructible_v<Ps1PilotId, SfcPilotId>);
static_assert(!std::is_constructible_v<Ps1WeaponId, SfcWeaponId>);
static_assert(!std::is_constructible_v<SfcUnitId, Ps1UnitId>);
static_assert(!std::is_convertible_v<SfcPilotAbilityCandidates, SfcPilotId>);
static_assert(noexcept(lookup_documented_actor(source, gm,
    std::declval<DocumentedActorMapping&>())));

void check(bool ok, const char* message) {
    ++checks;
    if (!ok) {
        std::cerr << "FAIL: " << message << '\n';
        std::exit(1);
    }
}
std::array<std::uint32_t, 3> values(const Ps1ActorKey& key) {
    return {key.unit.value, key.pilot.value, key.weapon.value};
}
std::array<std::uint32_t, 7> values(const DocumentedActorMapping& m) {
    return {static_cast<std::uint32_t>(m.evidence), m.unit.value,
        m.pilots.ids[0].value, m.pilots.ids[1].value, m.pilots.count,
        static_cast<std::uint32_t>(m.pilots.identity), m.weapon.value};
}
bool documented(const Ps1ActorKey& key) {
    // Independent expected membership: no call into the implementation.
    return values(key) == std::array<std::uint32_t, 3>{211,170,784} ||
           values(key) == std::array<std::uint32_t, 3>{224,322,825};
}
void check_result(const Ps1ActorKey& key, const DocumentedActorMapping& out) {
    if (key.unit.value == 211) {
        check(values(out) == std::array<std::uint32_t, 7>{1,115,20,0,1,1,178},
              "GM exact correspondence and evidence identity");
    } else {
        check(values(out) == std::array<std::uint32_t, 7>{2,135,161,169,2,2,51},
              "enemy retains both pilot aliases");
    }
}
void check_lookup(const Ps1ActorKey& key) {
    auto output = sentinel;
    const auto before = values(key);
    const auto result = lookup_documented_actor(source,key,output);
    check(values(key) == before, "input remains unchanged");
    if (documented(key)) {
        check(result == LookupError::none, "documented tuple accepted");
        check_result(key,output);
    } else {
        check(result == LookupError::undocumented_association, "unknown tuple rejected");
        check(values(output) == values(sentinel), "failed lookup output unchanged");
    }
}
void test_source_revisions() {
    for (const auto ps1 : {0U,1U,2U,3U,65535U,0xffffffffU}) {
        for (const auto sfc : {0U,1U,2U,65535U,0xffffffffU}) {
            if (ps1 == 1 && sfc == 1) continue;
            for (const auto& key : known) {
                auto output = sentinel;
                const EvidenceSourcePair bad{static_cast<Ps1EvidenceRevision>(ps1),
                                            static_cast<SfcEvidenceRevision>(sfc)};
                check(lookup_documented_actor(bad,key,output) ==
                      LookupError::unsupported_source_revision,
                      "unknown and current UI source rejected");
                check(values(output) == values(sentinel), "source rejection unchanged");
            }
        }
    }
    check(sizeof(original_ps1_sha256) == 65 && sizeof(original_sfc_sha256) == 65 &&
          sizeof(unsupported_ui_ps1_sha256) == 65, "full hash identifiers retained");
}
void test_out_of_range() {
    for (const auto bad : {65536U,65536U + 211U,65536U + 170U,
                          65536U + 784U,std::numeric_limits<std::uint32_t>::max()}) {
        for (const auto& seed : known) {
            for (unsigned field = 0; field < 3; ++field) {
                auto key = seed;
                std::array<std::uint32_t*,3> fields{
                    &key.unit.value,&key.pilot.value,&key.weapon.value};
                *fields[field] = bad;
                auto output = sentinel;
                check(lookup_documented_actor(source,key,output) == LookupError::id_out_of_range,
                      "wide input rejected without uint16 truncation");
                check(values(output) == values(sentinel), "wide rejection unchanged");
            }
        }
    }
}
void test_exact_associations() {
    check_lookup(gm);
    check_lookup(enemy);
    // Every independently recombined known unit/pilot/weapon tuple.
    for (const auto& unit : known)
        for (const auto& pilot : known)
            for (const auto& weapon : known)
                check_lookup({unit.unit,pilot.pilot,weapon.weapon});

    // Same-name Amuro candidates do not establish accepted actor mappings.
    for (const auto pilot : {10U,151U,181U})
        for (const auto weapon : {1U,2U,3U})
            check_lookup({Ps1UnitId{1U},Ps1PilotId{pilot},Ps1WeaponId{weapon}});
    // SFC IDs, work/map slots, same-name weapons, and Mazinger variants must
    // not be treated as PS1 stat association aliases.
    for (const auto& key : std::array<Ps1ActorKey,7>{{
        {Ps1UnitId{115U},Ps1PilotId{20U},Ps1WeaponId{178U}},
        {Ps1UnitId{135U},Ps1PilotId{161U},Ps1WeaponId{51U}},
        {Ps1UnitId{135U},Ps1PilotId{169U},Ps1WeaponId{51U}},
        {Ps1UnitId{7U},Ps1PilotId{9U},Ps1WeaponId{2U}},
        {Ps1UnitId{62U},Ps1PilotId{22U},Ps1WeaponId{1U}},
        {Ps1UnitId{224U},Ps1PilotId{322U},Ps1WeaponId{52U}},
        {Ps1UnitId{30U},Ps1PilotId{0U},Ps1WeaponId{120U}},
    }}) check_lookup(key);
}
void test_all_single_field_substitutions() {
    // Exhaust all uint16 values in each coordinate, around each admitted tuple.
    // This is not an exhaustive 2^48 tuple-space claim.
    for (const auto& seed : known) {
        for (unsigned field = 0; field < 3; ++field) {
            for (std::uint32_t id = 0; id <= 65535; ++id) {
                auto key = seed;
                std::array<std::uint32_t*,3> fields{
                    &key.unit.value,&key.pilot.value,&key.weapon.value};
                *fields[field] = id;
                check_lookup(key);
            }
        }
    }
}
void test_synthetic_unknowns() {
    std::uint32_t state = 0x125e3a91U;
    auto next = [&]() {
        state = state * 1664525U + 1013904223U;
        return state >> 16;
    };
    for (unsigned n = 0; n < 10000; ++n) {
        check_lookup({Ps1UnitId{next()},Ps1PilotId{next()},Ps1WeaponId{next()}});
    }
}
} // namespace

int main() {
    test_source_revisions();
    test_out_of_range();
    test_exact_associations();
    test_all_single_field_substitutions();
    test_synthetic_unknowns();
    std::cout << "PASS: " << checks << " checks; 2 documented exact tuples, "
                 "393216 uint16 single-field substitutions, 10000 synthetic tuples; "
                 "aliases preserved, current UI/unknown source and IDs rejected; "
                 "no game integration.\n";
}

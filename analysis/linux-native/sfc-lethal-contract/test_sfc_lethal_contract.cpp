// Synthetic numeric fixtures only. No ROM, generated game code or runtime.
#include "sfc_lethal_contract.hpp"
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>

namespace l = srw3::sfc_lethal_contract;
namespace p = srw3::sfc_owned_packet;
namespace r = srw3::sfc_resolution;
static unsigned checks = 0;
#define CHECK(x) do { ++checks; if (!(x)) { std::fprintf(stderr, "FAIL %d: %s\n", __LINE__, #x); std::exit(1); } } while (0)

template<class T> static std::array<unsigned char, sizeof(T)> representation(const T& x) {
    std::array<unsigned char, sizeof(T)> bytes{};
    std::memcpy(bytes.data(), &x, sizeof(T));
    return bytes;
}
static bool same_rng(const r::RngState& a, const r::RngState& b) {
    return a.byte_pointer == b.byte_pointer && a.words == b.words;
}
static l::Input input(unsigned hp0 = 100, unsigned hp1 = 100) {
    l::Input in{};
    in.profile = l::Profile::fixed_pair_two_normal_unlinked_current_hp_v1;
    in.pair_evidence = l::PairEvidence::caller_verified_fixed_pair;
    in.current_hp = {hp0, hp1};
    in.maximum_hp = {1000, 1000};
    in.map_flags = {0, 0};
    in.linked_target = {255, 255};
    for (unsigned i = 0; i < 2; ++i) {
        auto& a = in.attacks[i];
        a.profile = p::Profile::explicit_neutral_normal_attack;
        a.current_hp = in.current_hp[1-i];
        a.core_damage = i == 0 ? 10u : 20u;
        a.ps1_context_bit = i == 0 ? 1u : 0u;
        a.resolution = {r::Profile::sfc_ordinary_explicit_state_v1,
            r::NeutralEvidence::declared_neutral_fixture,
            r::StatusEncoding::sfc_raw_status_and_flag_words,
            100, 10, 20, 10, 20, 0, 0, i == 0 ? 0x100u : 0u, 0, 0};
    }
    return in;
}
static void set_hp(l::Input& in, unsigned side, unsigned hp) {
    in.current_hp[side] = hp;
    in.attacks[1-side].current_hp = hp;
}
static r::RngState taps(unsigned pointer, const std::array<unsigned, 4>& draws) {
    r::RngState rng{};
    rng.byte_pointer = pointer;
    for (unsigned i = 0; i < 4; ++i) {
        const auto at = (pointer + 2*i) & 126u;
        rng.words[((at + 128u - 0x6eu) & 126u)/2] = static_cast<std::uint16_t>(draws[i]);
    }
    return rng;
}
static l::Contract prepared(const l::Input& in, const r::RngState& rng) {
    l::Contract out{};
    const auto saved_input = representation(in);
    const auto saved_rng = representation(rng);
    CHECK(l::prepare(in, rng, out) == l::Error::none);
    CHECK(representation(in) == saved_input && representation(rng) == saved_rng);
    CHECK(l::validate(out) == l::Error::none);
    CHECK(l::validate_against(out, in, rng) == l::Error::none);
    return out;
}
static l::ResultRecords records(const l::Contract& c) {
    return {c.commit_flags, {c.generated[0].arithmetic.damage_result,
                            c.generated[1].arithmetic.damage_result}};
}
static void boundaries() {
    for (unsigned pointer = 0; pointer < 128; pointer += 2) {
        for (bool hit0 : {false, true}) for (bool hit1 : {false, true})
        for (bool crit0 : {false, true}) for (bool crit1 : {false, true}) {
            std::array<unsigned, 4> draws{};
            unsigned count = 0;
            draws[count++] = hit0 ? 0u : 99u;
            if (hit0) draws[count++] = crit0 ? 0u : 255u;
            draws[count++] = hit1 ? 0u : 99u;
            if (hit1) draws[count++] = crit1 ? 0u : 255u;
            const auto rng = taps(pointer, draws);
            auto in = input();
            in.attacks[0].resolution.adjusted_hit = hit0 ? 100u : 0u;
            in.attacks[1].resolution.adjusted_hit = hit1 ? 100u : 0u;
            const auto baseline = prepared(in, rng);
            const unsigned damage0 = hit0 ? (crit0 ? 20u : 10u) : 0u;
            const unsigned damage1 = hit1 ? (crit1 ? 40u : 20u) : 0u;
            CHECK(baseline.generated[0].arithmetic.damage_result == damage0);
            CHECK(baseline.generated[1].arithmetic.damage_result == damage1);
            const unsigned edge0 = std::max(2u, damage1), edge1 = std::max(2u, damage0);
            for (unsigned hp0 : {edge0-1, edge0, edge0+1})
            for (unsigned hp1 : {edge1-1, edge1, edge1+1}) {
                set_hp(in, 0, hp0); set_hp(in, 1, hp1);
                const auto c = prepared(in, rng);
                const bool kill0 = hit0 && hp1 <= damage0;
                const bool kill1 = hit1 && hp0 <= damage1;
                CHECK(same_rng(c.after, baseline.after));
                CHECK(c.after.byte_pointer == ((pointer + 2*count) & 126u));
                CHECK(c.generated[0].resolution.draw_count == (hit0 ? 2u : 1u));
                CHECK(c.generated[1].resolution.draw_count == (hit1 ? 2u : 1u));
                CHECK(c.generated[1].resolution.pointer_before == c.generated[0].resolution.pointer_after);
                CHECK(c.generated[1].resolution.pointer_after == c.after.byte_pointer);
                CHECK(c.generated[0].resolution.hit == hit0);
                CHECK(c.generated[1].resolution.hit == hit1);
                CHECK(c.generated[0].resolution.natural_critical == (hit0 && crit0));
                CHECK(c.generated[1].resolution.natural_critical == (hit1 && crit1));
                CHECK(c.generated[0].arithmetic.lethal == kill0);
                CHECK(c.generated[1].arithmetic.lethal == kill1);
                CHECK(c.generated[0].arithmetic.damage_result == std::min(hp1, damage0));
                CHECK(c.generated[1].arithmetic.damage_result == std::min(hp0, damage1));
                CHECK(c.generated[0].ps1_flags == (1u | (hit0 ? 2u : 0u) | (hit0 && crit0 ? 4u : 0u) | (kill0 ? 8u : 0u)));
                CHECK(c.generated[1].ps1_flags == ((hit1 ? 2u : 0u) | (hit1 && crit1 ? 4u : 0u) | (kill1 ? 8u : 0u)));
                CHECK(c.commit_flags[0] == c.generated[0].ps1_flags);
                CHECK(c.commit_flags[1] == (c.generated[1].ps1_flags & (kill0 ? ~8u : ~0u)));
                CHECK(c.applied_damage[0] == std::min(hp1, damage0));
                CHECK(c.applied_damage[1] == (kill0 ? 0u : std::min(hp0, damage1)));
                CHECK(c.final_hp[0] == (kill0 ? hp0 : hp0-std::min(hp0, damage1)));
                CHECK(c.final_hp[1] == hp1-std::min(hp1, damage0));
                CHECK(c.outgoing_attack_mask == (kill0 ? 1u : 3u));
                CHECK(c.outcome == (kill0 ? l::Outcome::first_kill : kill1 ? l::Outcome::counter_kill : l::Outcome::no_kill));
                CHECK(l::check_result_records(c, records(c)) == l::Error::none);
                CHECK(l::check_actor_hp(c, l::HpBoundary::admitted_current, in.current_hp) == l::Error::none);
                CHECK(l::check_actor_hp(c, l::HpBoundary::committed_current, c.final_hp) == l::Error::none);
                CHECK(l::check_initial_descriptor_hp(c, in.current_hp, in.maximum_hp) == l::Error::none);
            }
        }
    }
}
static void rejected(const l::Input& in, const r::RngState& rng, l::Error expected) {
    auto out = prepared(input(20, 10), taps(126, {0, 0, 0, 0}));
    const auto saved_out = representation(out);
    const auto saved_in = representation(in);
    const auto saved_rng = representation(rng);
    CHECK(l::prepare(in, rng, out) == expected);
    CHECK(representation(out) == saved_out);
    CHECK(representation(in) == saved_in && representation(rng) == saved_rng);
}
static void rejection_tests() {
    const auto good = input(); const auto rng = taps(0, {0, 255, 0, 255});
    auto in = good;
    in.profile = l::Profile::unknown; rejected(in, rng, l::Error::unknown_profile);
    in = good; in.profile = static_cast<l::Profile>(999); rejected(in, rng, l::Error::unknown_profile);
    in = good; in.pair_evidence = l::PairEvidence::unknown; rejected(in, rng, l::Error::undeclared_pair);
    in = good; in.pair_evidence = static_cast<l::PairEvidence>(999); rejected(in, rng, l::Error::undeclared_pair);
    for (unsigned i = 0; i < 2; ++i) {
        for (unsigned bad : {0u, 1001u, 65536u, std::numeric_limits<unsigned>::max()}) {
            in = good; set_hp(in, i, bad); rejected(in, rng, l::Error::outside_hp_domain);
        }
        for (unsigned bad : {0u, 99u, 65536u, std::numeric_limits<unsigned>::max()}) {
            in = good; in.maximum_hp[i] = bad; rejected(in, rng, l::Error::outside_hp_domain);
        }
        in = good; in.attacks[i].current_hp++; rejected(in, rng, l::Error::inconsistent_pair);
        for (unsigned bad : {256u, std::numeric_limits<unsigned>::max()}) {
            in = good; in.map_flags[i] = bad; rejected(in, rng, l::Error::outside_map_field_width);
            in = good; in.linked_target[i] = bad; rejected(in, rng, l::Error::outside_map_field_width);
        }
        for (unsigned bad : {4u, 5u, 255u}) {
            in = good; in.map_flags[i] = bad; rejected(in, rng, l::Error::target_substitution);
        }
        for (unsigned bad : {0u, 254u}) {
            in = good; in.linked_target[i] = bad; rejected(in, rng, l::Error::linked_target);
        }
        for (unsigned bad : {i == 0 ? 0u : 1u, 2u, 65536u}) {
            in = good; in.attacks[i].ps1_context_bit = bad; rejected(in, rng, l::Error::wrong_direction_context);
        }
        in = good; in.attacks[i].profile = p::Profile::unknown; rejected(in, rng, l::Error::packet_rejected);
        in = good; in.attacks[i].core_damage = 10201; rejected(in, rng, l::Error::packet_rejected);
        in = good; in.attacks[i].resolution.profile = r::Profile::unknown; rejected(in, rng, l::Error::packet_rejected);
        in = good; in.attacks[i].resolution.neutral_evidence = r::NeutralEvidence::unknown; rejected(in, rng, l::Error::packet_rejected);
        in = good; in.attacks[i].resolution.status_encoding = r::StatusEncoding::unknown; rejected(in, rng, l::Error::packet_rejected);
        in = good; in.attacks[i].resolution.adjusted_hit = 256; rejected(in, rng, l::Error::packet_rejected);
        in = good; in.attacks[i].resolution.attacker_reaction++; rejected(in, rng, l::Error::inconsistent_pair);
        in = good; in.attacks[i].resolution.attacker_limit++; rejected(in, rng, l::Error::inconsistent_pair);
        in = good; in.attacks[i].resolution.defender_reaction++; rejected(in, rng, l::Error::inconsistent_pair);
        in = good; in.attacks[i].resolution.defender_limit++; rejected(in, rng, l::Error::inconsistent_pair);
        for (unsigned bad : {1u, 0x4000u, 65536u}) {
            in = good; in.attacks[i].resolution.attacker_status_word = bad; rejected(in, rng, l::Error::non_neutral_context);
            in = good; in.attacks[i].resolution.defender_status_word = bad; rejected(in, rng, l::Error::non_neutral_context);
            in = good; in.attacks[i].resolution.defender_raw_flags = bad; rejected(in, rng, l::Error::non_neutral_context);
            in = good; in.attacks[i].resolution.unsupported_effects = bad; rejected(in, rng, l::Error::non_neutral_context);
        }
        for (unsigned bad : {i == 0 ? 0u : 0x100u, 1u, 65536u}) {
            in = good; in.attacks[i].resolution.attacker_raw_flags = bad; rejected(in, rng, l::Error::non_neutral_context);
        }
        // Both directions remain field-width-checked even if both are misses.
        in = good; in.attacks[0].resolution.adjusted_hit = in.attacks[1].resolution.adjusted_hit = 0;
        in.attacks[i].resolution.attacker_reaction = in.attacks[1-i].resolution.defender_reaction = 256;
        rejected(in, rng, l::Error::packet_rejected);
        in = good; in.attacks[i].resolution.attacker_limit = in.attacks[1-i].resolution.defender_limit = 256;
        rejected(in, rng, l::Error::packet_rejected);
    }
    // Reverse threshold256 is rejected even on miss, before calculation.
    for (bool hit : {false, true}) {
        in = good;
        in.attacks[1].resolution.attacker_reaction = in.attacks[1].resolution.attacker_limit = 255;
        in.attacks[0].resolution.defender_reaction = in.attacks[0].resolution.defender_limit = 255;
        in.attacks[1].resolution.defender_reaction = in.attacks[1].resolution.defender_limit = 0;
        in.attacks[0].resolution.attacker_reaction = in.attacks[0].resolution.attacker_limit = 0;
        in.attacks[1].resolution.adjusted_hit = hit ? 100u : 0u;
        rejected(in, rng, l::Error::unsupported_critical_profile);
    }
    for (unsigned bad : {1u, 127u, 128u, std::numeric_limits<unsigned>::max()}) {
        auto invalid_rng = rng; invalid_rng.byte_pointer = bad;
        rejected(good, invalid_rng, l::Error::packet_rejected);
    }
}
template<class Change> static void rejects_mutation(const l::Contract& original, Change change) {
    auto modified = original; change(modified);
    CHECK(!l::equal(original, modified));
    CHECK(l::validate(modified) != l::Error::none);
    CHECK(l::validate_against(modified, original.input, original.before) != l::Error::none);
    CHECK(l::check_result_records(modified, records(modified)) != l::Error::none);
    CHECK(l::check_actor_hp(modified, l::HpBoundary::admitted_current, modified.input.current_hp) != l::Error::none);
    CHECK(l::check_initial_descriptor_hp(modified, modified.input.current_hp, modified.input.maximum_hp) != l::Error::none);
}
static void replay_tests() {
    const auto c = prepared(input(40, 20), taps(126, {0, 0, 0, 0}));
    CHECK(c.generated[0].arithmetic.lethal && c.generated[1].arithmetic.lethal);
    for (unsigned i = 0; i < 2; ++i) {
        rejects_mutation(c, [i](auto& x){x.generated[i].ps1_flags ^= 8u;});
#define MUT_R(field, value) rejects_mutation(c, [i](auto& x){x.generated[i].resolution.field = value;})
        MUT_R(resolution_origin, r::ResolutionOrigin::unknown);
        MUT_R(critical_origin, r::CriticalOrigin::unknown);
        MUT_R(hit, false); MUT_R(natural_critical, false); MUT_R(heat, true);
        MUT_R(heat_applied, true); MUT_R(doubled, false);
        MUT_R(draw_count, 0u); MUT_R(pointer_before, 17u); MUT_R(pointer_after, 19u);
        MUT_R(hit_raw_word, 1u); MUT_R(hit_remainder, 1u);
        MUT_R(delta_before_half, 7u); MUT_R(effective_delta, 7u); MUT_R(critical_threshold, 7u);
        MUT_R(critical_raw_word, 7u); MUT_R(critical_low_byte, 7u);
        MUT_R(delta_before_half, std::nullopt); MUT_R(effective_delta, std::nullopt);
        MUT_R(critical_threshold, std::nullopt); MUT_R(critical_raw_word, std::nullopt);
        MUT_R(critical_low_byte, std::nullopt);
#undef MUT_R
#define MUT_A(field, value) rejects_mutation(c, [i](auto& x){x.generated[i].arithmetic.field = value;})
        MUT_A(after_defend, 1u); MUT_A(hit_stages_present, false); MUT_A(after_double, 1u);
        MUT_A(before_hp_cap, 1u); MUT_A(damage_result, 1u); MUT_A(lethal, false);
        MUT_A(sfc_reference_flags, 0u);
#undef MUT_A
        rejects_mutation(c, [i](auto& x){x.commit_flags[i] ^= 8u;});
        rejects_mutation(c, [i](auto& x){x.applied_damage[i]++;});
        rejects_mutation(c, [i](auto& x){x.final_hp[i]++;});
    }
    rejects_mutation(c, [](auto& x){x.outgoing_attack_mask = 3u;});
    rejects_mutation(c, [](auto& x){x.outcome = l::Outcome::counter_kill;});
    rejects_mutation(c, [](auto& x){x.generated[1] = {};});
    rejects_mutation(c, [](auto& x){x.after.byte_pointer ^= 2u;});
    rejects_mutation(c, [](auto& x){x.before.byte_pointer ^= 2u;});
    for (unsigned i = 0; i < 64; ++i) {
        rejects_mutation(c, [i](auto& x){x.after.words[i] ^= 1u;});
        // Some old words are overwritten without being read by this exchange.
        // Replay may legitimately accept those changed inputs; binding may not.
        auto altered_before = c; altered_before.before.words[i] ^= 1u;
        CHECK(!l::equal(c, altered_before));
        CHECK(l::validate_against(altered_before, c.input, c.before) == l::Error::admission_mismatch);
    }
    // Optional presence is significant, even where no critical draw occurred.
    auto miss_input = input();
    miss_input.attacks[0].resolution.adjusted_hit = miss_input.attacks[1].resolution.adjusted_hit = 0;
    const auto misses = prepared(miss_input, taps(0, {99, 99, 0, 0}));
    for (unsigned i = 0; i < 2; ++i) {
        rejects_mutation(misses, [i](auto& x){x.generated[i].resolution.delta_before_half = 0u;});
        rejects_mutation(misses, [i](auto& x){x.generated[i].resolution.effective_delta = 0u;});
        rejects_mutation(misses, [i](auto& x){x.generated[i].resolution.critical_threshold = 1u;});
        rejects_mutation(misses, [i](auto& x){x.generated[i].resolution.critical_raw_word = 0u;});
        rejects_mutation(misses, [i](auto& x){x.generated[i].resolution.critical_low_byte = 0u;});
    }
    // Self-replay is consistency, not admission identity. An irrelevant maximum
    // edit can still replay; independently retained admission must reject it.
    auto replaced = c; replaced.input.maximum_hp[0]++;
    CHECK(l::validate(replaced) == l::Error::none);
    CHECK(!l::equal(c, replaced));
    CHECK(l::validate_against(replaced, c.input, c.before) == l::Error::admission_mismatch);
    auto replacement_input = c.input; replacement_input.attacks[1].core_damage--;
    replaced = prepared(replacement_input, c.before);
    CHECK(l::validate_against(replaced, c.input, c.before) == l::Error::admission_mismatch);
    auto replacement_rng = c.before; replacement_rng.words[40] ^= 1u;
    replaced = prepared(c.input, replacement_rng);
    CHECK(l::validate_against(replaced, c.input, c.before) == l::Error::admission_mismatch);
}
static void guard_tests() {
    const auto c = prepared(input(40, 20), taps(0, {0, 0, 0, 0}));
    for (unsigned i = 0; i < 2; ++i) {
        auto actual = records(c); actual.flags[i] ^= 8u;
        CHECK(l::check_result_records(c, actual) == l::Error::result_mismatch);
        for (unsigned bit : {0x10u, 0x8000u, 0x10000u}) {
            actual = records(c); actual.flags[i] |= bit;
            CHECK(l::check_result_records(c, actual) == l::Error::result_mismatch);
        }
        actual = records(c); actual.damage[i] = 0;
        CHECK(l::check_result_records(c, actual) == l::Error::result_mismatch);
        auto hp = c.input.current_hp; hp[i]--;
        CHECK(l::check_actor_hp(c, l::HpBoundary::admitted_current, hp) == l::Error::hp_mismatch);
        hp = c.final_hp; hp[i]++;
        CHECK(l::check_actor_hp(c, l::HpBoundary::committed_current, hp) == l::Error::hp_mismatch);
        hp = c.input.current_hp; hp[i] = 0;
        CHECK(l::check_initial_descriptor_hp(c, hp, c.input.maximum_hp) == l::Error::hp_mismatch);
        hp = c.input.maximum_hp; hp[i] = c.input.current_hp[i];
        CHECK(l::check_initial_descriptor_hp(c, c.input.current_hp, hp) == l::Error::hp_mismatch);
    }
    CHECK(l::check_actor_hp(c, l::HpBoundary::unknown, c.final_hp) == l::Error::unknown_hp_boundary);
    CHECK(l::check_actor_hp(c, static_cast<l::HpBoundary>(999), c.final_hp) == l::Error::unknown_hp_boundary);
    CHECK(l::check_actor_hp(c, l::HpBoundary::committed_current, {0,0}) == l::Error::hp_mismatch);
    auto generated_records = records(c); generated_records.flags[1] = c.generated[1].ps1_flags;
    CHECK(l::check_result_records(c, generated_records) == l::Error::result_mismatch);
}
static void arithmetic_delegation() {
    auto in = input(1, 1);
    in.attacks[0].core_damage = in.attacks[1].core_damage = 0;
    auto c = prepared(in, taps(0, {0,255,0,255}));
    CHECK(c.generated[0].arithmetic.before_hp_cap == 1);
    CHECK(c.generated[1].arithmetic.before_hp_cap == 1);
    CHECK(c.generated[0].arithmetic.lethal && c.generated[1].arithmetic.lethal);
    CHECK((c.final_hp == std::array<std::uint32_t,2>{1,0}));
    in.attacks[0].resolution.adjusted_hit = in.attacks[1].resolution.adjusted_hit = 0;
    c = prepared(in, taps(0, {99,99,0,0}));
    CHECK(c.generated[0].arithmetic.damage_result == 0 && c.generated[1].arithmetic.damage_result == 0);
    CHECK(c.final_hp == in.current_hp);
    in = input(65535,65535); in.maximum_hp = in.current_hp;
    in.attacks[0].core_damage = in.attacks[1].core_damage = 10200;
    c = prepared(in, taps(0, {0,0,0,0}));
    CHECK(c.generated[0].arithmetic.before_hp_cap == 9999);
    CHECK(c.generated[1].arithmetic.before_hp_cap == 9999);
    // Preserve the existing fixed-pair role flag's halving, rather than
    // mistaking it for an unsupported special effect.
    in = input();
    in.attacks[0].resolution.attacker_reaction = in.attacks[1].resolution.defender_reaction = 14;
    c = prepared(in, taps(0, {0,2,0,255}));
    CHECK(c.generated[0].resolution.delta_before_half == 4u);
    CHECK(c.generated[0].resolution.effective_delta == 2u);
    CHECK(c.generated[0].resolution.critical_threshold == 3u);
    CHECK(c.generated[0].resolution.natural_critical);
    c = prepared(in, taps(0, {0,3,0,255}));
    CHECK(!c.generated[0].resolution.natural_critical);
    in.attacks[0].resolution.attacker_reaction = in.attacks[0].resolution.attacker_limit = 255;
    in.attacks[1].resolution.defender_reaction = in.attacks[1].resolution.defender_limit = 255;
    in.attacks[0].resolution.defender_reaction = in.attacks[0].resolution.defender_limit = 0;
    in.attacks[1].resolution.attacker_reaction = in.attacks[1].resolution.attacker_limit = 0;
    c = prepared(in, taps(0, {0,127,0,255}));
    CHECK(c.generated[0].resolution.delta_before_half == 255u);
    CHECK(c.generated[0].resolution.critical_threshold == 128u);
    CHECK(c.generated[0].resolution.draw_count == 2u);
    // Other map bits are captured for caller binding, not newly interpreted.
    in.map_flags = {0x80, 0x20}; c = prepared(in, taps(0, {0,255,0,255}));
    CHECK(c.input.map_flags == in.map_flags);
}
int main() {
    boundaries(); rejection_tests(); replay_tests(); guard_tests(); arithmetic_delegation();
    std::printf("PASS %u lethal-contract checks; no game execution\n", checks);
}

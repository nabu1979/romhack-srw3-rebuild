// Synthetic numeric fixtures only. No ROM, generated game code or runtime.
#include "saber_packet_contract.hpp"
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>

namespace l = srw3::saber_contract;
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
static l::Input input() {
    l::Input in{};
    in.profile = l::Profile::fixed_pair_gm_saber_first_nonlethal_v1;
    in.pair_evidence = l::PairEvidence::caller_verified_fixed_pair;
    in.current_hp = {800, 900};
    in.maximum_hp = in.current_hp;
    in.map_flags = {0, 0};
    in.linked_target = {255, 255};
    for (unsigned i = 0; i < 2; ++i) {
        auto& a = in.attacks[i];
        a.profile = p::Profile::explicit_neutral_normal_attack;
        a.current_hp = in.current_hp[1-i];
        a.core_damage = i == 0 ? 10u : 20u;
        a.ps1_context_bit = 1u;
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
    // Every legal ring cursor, each hit/miss combination and each critical
    // combination; raw high bytes ensure critical compares only its low byte.
    for (unsigned pointer = 0; pointer < 128; pointer += 2) {
        for (bool hit0 : {false, true}) for (bool hit1 : {false, true})
        for (bool crit0 : {false, true}) for (bool crit1 : {false, true}) {
            std::array<unsigned, 4> draws{};
            unsigned count = 0;
            draws[count++] = hit0 ? 0u : 99u;
            if (hit0) draws[count++] = crit0 ? 0xab00u : 0xabffu;
            draws[count++] = hit1 ? 0u : 99u;
            if (hit1) draws[count++] = crit1 ? 0xcd00u : 0xcdffu;
            const auto rng = taps(pointer, draws);
            auto in = input();
            in.attacks[0].resolution.adjusted_hit = hit0 ? 100u : 0u;
            in.attacks[1].resolution.adjusted_hit = hit1 ? 100u : 0u;
            const auto c = prepared(in, rng);
            const unsigned damage0 = hit0 ? (crit0 ? 20u : 10u) : 0u;
            const unsigned damage1 = hit1 ? (crit1 ? 40u : 20u) : 0u;
            CHECK(c.after.byte_pointer == ((pointer + 2*count) & 126u));
            CHECK(c.generated[0].resolution.draw_count == (hit0 ? 2u : 1u));
            CHECK(c.generated[1].resolution.draw_count == (hit1 ? 2u : 1u));
            CHECK(c.generated[1].resolution.pointer_before == c.generated[0].resolution.pointer_after);
            CHECK(c.generated[1].resolution.pointer_after == c.after.byte_pointer);
            CHECK(c.generated[0].resolution.hit == hit0);
            CHECK(c.generated[1].resolution.hit == hit1);
            CHECK(c.generated[0].resolution.natural_critical == (hit0 && crit0));
            CHECK(c.generated[1].resolution.natural_critical == (hit1 && crit1));
            CHECK(!c.generated[0].arithmetic.lethal && !c.generated[1].arithmetic.lethal);
            CHECK(c.generated[0].arithmetic.damage_result == damage0);
            CHECK(c.generated[1].arithmetic.damage_result == damage1);
            // PS1 context 1/1 is independent of the neutral SFC role flags 0100/0.
            CHECK(c.generated[0].ps1_flags == (1u | (hit0 ? 2u : 0u) | (hit0 && crit0 ? 4u : 0u)));
            CHECK(c.generated[1].ps1_flags == (1u | (hit1 ? 2u : 0u) | (hit1 && crit1 ? 4u : 0u)));
            CHECK(c.commit_flags[0] == c.generated[0].ps1_flags);
            CHECK(c.commit_flags[1] == c.generated[1].ps1_flags);
            CHECK(c.applied_damage[0] == damage0 && c.applied_damage[1] == damage1);
            CHECK(c.final_hp[0] == 800u-damage1 && c.final_hp[1] == 900u-damage0);
            CHECK(c.outgoing_attack_mask == 3u);
            CHECK(c.outcome == l::Outcome::no_kill);
            CHECK(l::check_result_records(c, records(c)) == l::Error::none);
            CHECK(l::check_actor_hp(c, l::HpBoundary::admitted_current, in.current_hp) == l::Error::none);
            CHECK(l::check_actor_hp(c, l::HpBoundary::committed_current, c.final_hp) == l::Error::none);
            CHECK(l::check_initial_descriptor_hp(c, in.current_hp, in.maximum_hp) == l::Error::none);
            // A separate shared-packet replay establishes exact packet/RNG
            // delegation, including ring words, rather than only a final cursor.
            auto replay = rng;
            for (unsigned i = 0; i < 2; ++i) {
                p::Packet packet{};
                CHECK(p::evaluate(in.attacks[i], replay, packet) == p::Error::none);
                auto replaced = c; replaced.generated[i] = packet;
                CHECK(l::equal(c, replaced));
            }
            CHECK(same_rng(c.after, replay));
        }
    }
}
static void rejected(const l::Input& in, const r::RngState& rng, l::Error expected) {
    auto out = prepared(input(), taps(126, {0, 0, 0, 0}));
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
        for (unsigned bad : {0u, 799u, 801u, 899u, 901u, 65535u, 65536u, std::numeric_limits<unsigned>::max()}) {
            in = good; set_hp(in, i, bad); rejected(in, rng, l::Error::outside_hp_domain);
        }
        for (unsigned bad : {0u, 799u, 801u, 899u, 901u, 65535u, 65536u, std::numeric_limits<unsigned>::max()}) {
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
        for (unsigned bad : {2u, 3u, 0x82u}) {
            in = good; in.map_flags[i] = bad; rejected(in, rng, l::Error::carrier_target);
        }
        for (unsigned bad : {0u, 254u}) {
            in = good; in.linked_target[i] = bad; rejected(in, rng, l::Error::linked_target);
        }
        for (unsigned bad : {0u, 2u, 65536u, std::numeric_limits<unsigned>::max()}) {
            in = good; in.attacks[i].ps1_context_bit = bad; rejected(in, rng, l::Error::wrong_direction_context);
        }
        in = good; in.attacks[i].profile = p::Profile::unknown; rejected(in, rng, l::Error::packet_rejected);
        in = good; in.attacks[i].core_damage = 10201; rejected(in, rng, l::Error::packet_rejected);
        in = good; in.attacks[i].core_damage = std::numeric_limits<unsigned>::max(); rejected(in, rng, l::Error::packet_rejected);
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
    const auto c = prepared(input(), taps(126, {0, 0, 0, 0}));
    CHECK(!c.generated[0].arithmetic.lethal && !c.generated[1].arithmetic.lethal);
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
        MUT_A(before_hp_cap, 1u); MUT_A(damage_result, 1u); MUT_A(lethal, true);
        MUT_A(sfc_reference_flags, 0u);
#undef MUT_A
        rejects_mutation(c, [i](auto& x){x.commit_flags[i] ^= 8u;});
        rejects_mutation(c, [i](auto& x){x.applied_damage[i]++;});
        rejects_mutation(c, [i](auto& x){x.final_hp[i]++;});
    }
    rejects_mutation(c, [](auto& x){x.outgoing_attack_mask = 1u;});
    rejects_mutation(c, [](auto& x){x.outcome = l::Outcome::counter_kill;});
    rejects_mutation(c, [](auto& x){x.outcome = l::Outcome::first_kill;});
    rejects_mutation(c, [](auto& x){x.outcome = static_cast<l::Outcome>(999);});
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
    // The full-HP restriction applies during replay too.
    auto replaced = c; replaced.input.maximum_hp[0]++;
    CHECK(l::validate(replaced) == l::Error::outside_hp_domain);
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
    const auto c = prepared(input(), taps(0, {0, 0, 0, 0}));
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
        hp = c.input.maximum_hp; hp[i]++;
        CHECK(l::check_initial_descriptor_hp(c, c.input.current_hp, hp) == l::Error::hp_mismatch);
    }
    CHECK(l::check_actor_hp(c, l::HpBoundary::unknown, c.final_hp) == l::Error::unknown_hp_boundary);
    CHECK(l::check_actor_hp(c, static_cast<l::HpBoundary>(999), c.final_hp) == l::Error::unknown_hp_boundary);
    CHECK(l::check_actor_hp(c, l::HpBoundary::committed_current, {0,0}) == l::Error::hp_mismatch);
    auto generated_records = records(c); generated_records.flags[1] &= ~1u;
    CHECK(l::check_result_records(c, generated_records) == l::Error::result_mismatch);
}
static void arithmetic_delegation() {
    auto in = input();
    in.attacks[0].core_damage = in.attacks[1].core_damage = 0;
    auto c = prepared(in, taps(0, {0,255,0,255}));
    CHECK(c.generated[0].arithmetic.before_hp_cap == 1);
    CHECK(c.generated[1].arithmetic.before_hp_cap == 1);
    CHECK(!c.generated[0].arithmetic.lethal && !c.generated[1].arithmetic.lethal);
    CHECK((c.final_hp == std::array<std::uint32_t,2>{799,899}));
    c = prepared(in, taps(0, {0,0,0,0}));
    CHECK(c.generated[0].arithmetic.damage_result == 1 && c.generated[1].arithmetic.damage_result == 1);
    in.attacks[0].resolution.adjusted_hit = in.attacks[1].resolution.adjusted_hit = 0;
    c = prepared(in, taps(0, {99,99,0,0}));
    CHECK(c.generated[0].arithmetic.damage_result == 0 && c.generated[1].arithmetic.damage_result == 0);
    CHECK(c.final_hp == in.current_hp);
    // Preserve the SFC role flag's halving independently of PS1 context 1/1.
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
    // Other map bits are retained for trusted caller binding, not interpreted.
    in.map_flags = {0x80, 0x20}; c = prepared(in, taps(0, {0,255,0,255}));
    CHECK(c.input.map_flags == in.map_flags);
}
static void potential_lethality() {
    // Exhaust the shared core-damage domain in each direction. The admission
    // answer is invariant under guaranteed misses and noncritical hits.
    for (unsigned side = 0; side < 2; ++side) {
        for (unsigned damage = 0; damage <= 10200; ++damage) {
            for (bool miss : {false, true}) {
                auto in = input();
                in.attacks[side].core_damage = damage;
                in.attacks[0].resolution.adjusted_hit = in.attacks[1].resolution.adjusted_hit = miss ? 0u : 100u;
                const auto rng = taps(126, miss ? std::array<unsigned,4>{99,99,0,0} :
                                                 std::array<unsigned,4>{0,255,0,255});
                const unsigned target_hp = side == 0 ? 900u : 800u;
                if (damage*2u >= target_hp) {
                    rejected(in, rng, l::Error::potential_lethality);
                } else {
                    const auto c = prepared(in, rng);
                    CHECK(c.outcome == l::Outcome::no_kill && c.outgoing_attack_mask == 3u);
                    CHECK(c.final_hp[0] > 0 && c.final_hp[1] > 0);
                }
            }
        }
    }
    auto in = input(); in.attacks[0].core_damage = 449; in.attacks[1].core_damage = 399;
    const auto edge = prepared(in, taps(0, {0,0,0,0}));
    CHECK((edge.final_hp == std::array<std::uint32_t,2>{2,2}));
    CHECK((edge.commit_flags == std::array<std::uint32_t,2>{7,7}));
    for (unsigned side = 0; side < 2; ++side) {
        auto exact = in; ++exact.attacks[side].core_damage;
        rejected(exact, taps(0, {0,0,0,0}), l::Error::potential_lethality);
        // Death handling cannot be recovered by submitting a wounded boundary.
        auto wounded = input(); set_hp(wounded, side, 1);
        rejected(wounded, taps(0, {0,0,0,0}), l::Error::outside_hp_domain);
    }
}
static void pinned_numeric_regressions() {
    // Authored numeric regression only. Source identity and live eligibility
    // remain caller responsibilities; this test does not read a game image.
    auto in = input();
    in.attacks[0].core_damage = 325; in.attacks[1].core_damage = 294;
    in.attacks[0].resolution.adjusted_hit = 99; in.attacks[1].resolution.adjusted_hit = 96;
    in.attacks[0].resolution.attacker_reaction = in.attacks[1].resolution.defender_reaction = 59;
    in.attacks[0].resolution.attacker_limit = in.attacks[1].resolution.defender_limit = 115;
    in.attacks[0].resolution.defender_reaction = in.attacks[1].resolution.attacker_reaction = 54;
    in.attacks[0].resolution.defender_limit = in.attacks[1].resolution.attacker_limit = 105;
    auto c = prepared(in, taps(0, {98,3,95,1}));
    CHECK((c.commit_flags == std::array<std::uint32_t,2>{3,3}));
    CHECK((c.applied_damage == std::array<std::uint32_t,2>{325,294}));
    CHECK((c.final_hp == std::array<std::uint32_t,2>{506,575}));
    CHECK(c.generated[0].resolution.critical_threshold == 3u);
    CHECK(c.generated[1].resolution.critical_threshold == 1u);
    c = prepared(in, taps(126, {98,2,95,0}));
    CHECK((c.commit_flags == std::array<std::uint32_t,2>{7,7}));
    CHECK((c.applied_damage == std::array<std::uint32_t,2>{650,588}));
    CHECK((c.final_hp == std::array<std::uint32_t,2>{212,250}));
    c = prepared(in, taps(126, {99,96,0,0}));
    CHECK((c.commit_flags == std::array<std::uint32_t,2>{1,1}));
    CHECK(c.final_hp == in.current_hp);
}
static void admission_binding() {
    const auto c = prepared(input(), taps(0, {0,255,0,255}));
    const auto check = [&](auto change) {
        auto altered = c; change(altered.input);
        CHECK(!l::equal(c, altered));
        CHECK(l::validate_against(altered, c.input, c.before) == l::Error::admission_mismatch);
    };
    check([](auto& x){x.profile = l::Profile::unknown;});
    check([](auto& x){x.pair_evidence = l::PairEvidence::unknown;});
    for (unsigned i = 0; i < 2; ++i) {
        check([i](auto& x){++x.current_hp[i];});
        check([i](auto& x){++x.maximum_hp[i];});
        check([i](auto& x){x.map_flags[i] ^= 0x80u;});
        check([i](auto& x){--x.linked_target[i];});
        check([i](auto& x){x.attacks[i].profile = p::Profile::unknown;});
        check([i](auto& x){++x.attacks[i].core_damage;});
        check([i](auto& x){++x.attacks[i].current_hp;});
        check([i](auto& x){x.attacks[i].ps1_context_bit = 0;});
#define BIND_R(field) check([i](auto& x){++x.attacks[i].resolution.field;})
        BIND_R(adjusted_hit); BIND_R(attacker_reaction); BIND_R(attacker_limit);
        BIND_R(defender_reaction); BIND_R(defender_limit); BIND_R(attacker_status_word);
        BIND_R(defender_status_word); BIND_R(attacker_raw_flags); BIND_R(defender_raw_flags);
        BIND_R(unsupported_effects);
#undef BIND_R
        check([i](auto& x){x.attacks[i].resolution.profile = r::Profile::unknown;});
        check([i](auto& x){x.attacks[i].resolution.neutral_evidence = r::NeutralEvidence::unknown;});
        check([i](auto& x){x.attacks[i].resolution.status_encoding = r::StatusEncoding::unknown;});
    }
    // Self-replay checks consistency, not authority: harmless retained map-bit
    // changes may self-replay but can never match independently trusted input.
    auto changed = c; changed.input.map_flags[0] ^= 0x80u;
    CHECK(l::validate(changed) == l::Error::none);
    CHECK(l::validate_against(changed, c.input, c.before) == l::Error::admission_mismatch);
}
int main() {
    boundaries(); rejection_tests(); replay_tests(); guard_tests(); arithmetic_delegation();
    potential_lethality(); pinned_numeric_regressions(); admission_binding();
    std::printf("PASS %u saber-packet-contract checks; no game execution\n", checks);
}

// Historical notice for pre-existing portions: SPDX-License-Identifier: MIT.
// That prior permission is retained, not revoked. The 2026-10-18 directional-v2
// additions are a private prototype and carry no new third-party permission.
// The historical notice does not grant MIT permission for those new additions.
#include "sfc_resolution_kernel.hpp"
#include "saved_vectors.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <limits>
#include <type_traits>
#include <tuple>

namespace r = srw3::sfc_resolution;
namespace {
std::uint64_t checks = 0;
std::uint64_t synthetic_resolutions = 0;
std::uint64_t rejected_calls = 0;

[[noreturn]] void fail(const char* expression, int line) {
    std::cerr << "FAIL line " << line << ": " << expression << '\n';
    std::exit(1);
}
#define CHECK(expression) do { ++checks; if (!(expression)) fail(#expression, __LINE__); } while (false)

static_assert(std::is_trivially_copyable<r::RngState>::value, "Plain explicit state");
static_assert(std::is_trivially_copyable<r::Result>::value, "No owning runtime resources");
static_assert(std::tuple_size<decltype(r::RngState::words)>::value == 64, "64 words");
static_assert(sizeof(r::RngState::words[0]) == 2, "u16 words");

template <typename T>
std::array<unsigned char, sizeof(T)> bytes(const T& value) {
    std::array<unsigned char, sizeof(T)> result{};
    std::memcpy(result.data(), &value, sizeof(T));
    return result;
}

r::Input neutral() {
    r::Input in{};
    in.profile = r::Profile::sfc_ordinary_explicit_state_v1;
    in.neutral_evidence = r::NeutralEvidence::declared_neutral_fixture;
    in.status_encoding = r::StatusEncoding::sfc_raw_status_and_flag_words;
    in.adjusted_hit = 100;
    in.attacker_reaction = 73;
    in.attacker_limit = 145;
    in.defender_reaction = 73;
    in.defender_limit = 145;
    return in;
}

r::Result sentinel() {
    r::Result out{};
    out.resolution_origin = static_cast<r::ResolutionOrigin>(77);
    out.critical_origin = static_cast<r::CriticalOrigin>(88);
    out.hit = out.natural_critical = out.heat = out.heat_applied = out.doubled = true;
    out.draw_count = 91;
    out.pointer_before = 93;
    out.pointer_after = 95;
    out.hit_raw_word = 49151;
    out.hit_remainder = 97;
    out.delta_before_half = 101;
    out.effective_delta = 103;
    out.critical_threshold = 105;
    out.critical_raw_word = 107;
    out.critical_low_byte = 109;
    return out;
}

r::RngState synthetic_state(std::uint32_t pointer) {
    r::RngState state{};
    state.byte_pointer = pointer;
    for (std::size_t i = 0; i < state.words.size(); ++i)
        state.words[i] = static_cast<std::uint16_t>((i * 251u + 19u) & 65535u);
    return state;
}

// Independent word-index oracle: 55 words back = 9 forward, 24 back = 40 forward.
std::uint16_t reference_step(r::RngState& state) {
    const auto index = state.byte_pointer / 2u;
    const auto raw = static_cast<std::uint16_t>(state.words[(index + 9u) % 64u] ^
                                               state.words[(index + 40u) % 64u]);
    state.words[index] = raw;
    state.byte_pointer = 2u * ((index + 1u) % 64u);
    return raw;
}

// Artificial two-draw fixture only. This is neither a seed nor an init policy.
r::RngState planned(std::uint32_t pointer, std::uint32_t first, std::uint32_t second) {
    auto state = synthetic_state(pointer);
    const auto i = pointer / 2u;
    for (const auto offset : {0u, 1u}) {
        const auto desired = offset == 0u ? first : second;
        state.words[(i + offset + 9u) % 64u] = static_cast<std::uint16_t>(desired ^ 0xa5a5u);
        state.words[(i + offset + 40u) % 64u] = 0xa5a5u;
    }
    return state;
}

void check_state(const r::RngState& actual, const r::RngState& expected) {
    CHECK(actual.byte_pointer == expected.byte_pointer);
    CHECK(actual.words == expected.words);
}

r::Result run(const r::Input& in, std::uint32_t first, std::uint32_t second,
              std::uint32_t pointer = 0u) {
    auto state = planned(pointer, first, second);
    auto expected = state;
    auto out = sentinel();
    CHECK(r::resolve_ordinary(in, state, out) == r::Error::none);
    ++synthetic_resolutions;
    CHECK(out.resolution_origin == r::ResolutionOrigin::sfc_explicit_rng_state);
    CHECK(out.hit_raw_word == first);
    CHECK(out.hit_remainder == first % 100u);
    CHECK(out.pointer_before == pointer);
    CHECK(out.draw_count == 1u || out.draw_count == 2u);
    CHECK(reference_step(expected) == first);
    if (out.draw_count == 2u) {
        CHECK(reference_step(expected) == second);
        CHECK(out.critical_raw_word == second);
        CHECK(out.critical_low_byte == (second & 255u));
    } else {
        CHECK(!out.critical_raw_word.has_value());
        CHECK(!out.critical_low_byte.has_value());
    }
    CHECK(out.pointer_after == expected.byte_pointer);
    CHECK(out.heat == (in.attacker_status_word == 0x4000u));
    CHECK(out.heat_applied == (out.heat && out.hit));
    CHECK(out.doubled == (out.hit && (out.natural_critical || out.heat_applied)));
    check_state(state, expected);
    return out;
}

void ring_tests() {
    for (std::uint32_t p = 0; p < 128u; p += 2u) {
        auto state = synthetic_state(p);
        auto expected = state;
        for (unsigned i = 0; i < 257u; ++i) {
            const auto previous = state.byte_pointer;
            const auto raw = reference_step(expected);
            r::RngDraw out{0xffffu, 999u, 999u};
            CHECK(r::step_rng(state, out) == r::Error::none);
            CHECK(out.raw_word == raw);
            CHECK(out.pointer_before == previous);
            CHECK(out.pointer_after == expected.byte_pointer);
            check_state(state, expected);
        }
    }
    // Zero is valid explicit synthetic state, never silently reseeded.
    r::RngState zero{};
    r::RngDraw draw{};
    CHECK(r::step_rng(zero, draw) == r::Error::none);
    CHECK(draw.raw_word == 0);
    CHECK(zero.byte_pointer == 2);
    for (auto word : zero.words) CHECK(word == 0);
}

void hit_domain_tests() {
    auto in = neutral();
    // Every possible u16 raw, representative strict edges and guaranteed values.
    // Heat makes the complete accepted resolution a one-draw operation on hits.
    in.attacker_status_word = 0x4000;
    for (const auto hit : {0u, 1u, 50u, 99u, 100u, 255u}) {
        in.adjusted_hit = hit;
        for (std::uint32_t raw = 0; raw <= 65535u; ++raw) {
            const auto out = run(in, raw, 0x1234u, (raw % 64u) * 2u);
            CHECK(out.hit == (raw % 100u < hit));
            CHECK(out.draw_count == 1u);
            CHECK(!out.natural_critical);
            CHECK(!out.delta_before_half.has_value());
            CHECK(!out.effective_delta.has_value());
            CHECK(!out.critical_threshold.has_value());
            CHECK(out.critical_origin == (out.hit ? r::CriticalOrigin::heat_without_critical_draw :
                                                   r::CriticalOrigin::skipped_on_miss));
        }
    }
    // Every u8 adjusted value at remainder98/99 strict boundaries.
    for (std::uint32_t hit = 0; hit <= 255u; ++hit) {
        in.adjusted_hit = hit;
        for (const auto raw : {98u, 99u, 65535u}) {
            CHECK(run(in, raw, 0).hit == (raw % 100u < hit));
        }
    }
    // Miss must suppress even guaranteed or heat critical selection.
    in = neutral(); in.adjusted_hit = 0; in.attacker_reaction = 255;
    in.attacker_limit = 255; in.defender_reaction = 0;
    for (const auto heat : {0u, 0x4000u}) {
        in.attacker_status_word = heat;
        const auto out = run(in, 0, 0, 126);
        CHECK(!out.hit && !out.natural_critical && !out.doubled);
        CHECK(out.draw_count == 1u && out.pointer_after == 0u);
        CHECK(out.critical_origin == r::CriticalOrigin::skipped_on_miss);
        CHECK(!out.critical_threshold.has_value());
    }
}

void critical_domain_tests() {
    auto in = neutral();
    in.attacker_limit = 255; in.defender_reaction = 0;
    for (std::uint32_t delta = 0; delta <= 255u; ++delta) {
        in.attacker_reaction = delta;
        for (const auto flag : {0u, 0x0100u}) {
            in.attacker_raw_flags = flag;
            const auto threshold = (flag ? delta / 2u : delta) + 1u;
            for (std::uint32_t low = 0; low <= 255u; ++low) {
                const auto out = run(in, 99, 0xab00u | low, 126);
                CHECK(out.hit && !out.heat && !out.heat_applied);
                CHECK(out.delta_before_half == delta);
                CHECK(out.effective_delta == threshold - 1u);
                CHECK(out.critical_threshold == threshold);
                CHECK(out.natural_critical == (low < threshold));
                CHECK(out.draw_count == (threshold == 256u ? 1u : 2u));
                CHECK(out.critical_origin == (threshold == 256u ?
                    r::CriticalOrigin::threshold_wrap_without_critical_draw :
                    r::CriticalOrigin::raw_low_byte_comparison));
            }
        }
    }
    // High-byte distinction: raw256 has low byte0 but mod100=56.
    in = neutral();
    CHECK(run(in, 99, 256).natural_critical);
    CHECK(!run(in, 99, 1).natural_critical);
    // Independent side limits: using either one for both sides gives a wrong delta.
    in.attacker_reaction = in.defender_reaction = 200;
    in.attacker_limit = 100; in.defender_limit = 50;
    CHECK(run(in, 99, 50).natural_critical);
    CHECK(!run(in, 99, 51).natural_critical);
    in.attacker_limit = 50; in.defender_limit = 100;
    const auto negative = run(in, 99, 1);
    CHECK(negative.delta_before_half == 0u && negative.critical_threshold == 1u);
    // Both modifiers present: heat takes precedence without calculating a threshold.
    in.attacker_status_word = 0x4000; in.attacker_raw_flags = 0x0100;
    const auto heat = run(in, 99, 0);
    CHECK(heat.draw_count == 1u && heat.doubled && !heat.natural_critical);
    CHECK(!heat.critical_threshold.has_value());
}

void limits_cross_product() {
    auto in = neutral();
    constexpr std::array<unsigned, 8> values{{0, 1, 49, 50, 100, 145, 200, 255}};
    for (const auto ar : values) for (const auto al : values)
    for (const auto dr : values) for (const auto dl : values) {
        in.attacker_reaction = ar; in.attacker_limit = al;
        in.defender_reaction = dr; in.defender_limit = dl;
        const int a = static_cast<int>(ar < al ? ar : al);
        const int d = static_cast<int>(dr < dl ? dr : dl);
        const unsigned delta = static_cast<unsigned>(a > d ? a - d : 0);
        for (const auto flag : {0u, 0x0100u}) {
            in.attacker_raw_flags = flag;
            const auto out = run(in, 0, 127);
            CHECK(out.delta_before_half == delta);
            CHECK(out.critical_threshold == (flag ? delta / 2u : delta) + 1u);
        }
    }
}

void expect_rejection(const r::Input& in, r::Error expected_error, std::uint32_t pointer = 0) {
    auto state = synthetic_state(pointer);
    auto out = sentinel();
    const auto before_state = bytes(state);
    const auto before_out = bytes(out);
    CHECK(r::resolve_ordinary(in, state, out) == expected_error);
    CHECK(bytes(state) == before_state);
    CHECK(bytes(out) == before_out);
    ++rejected_calls;
}

void failure_tests() {
    auto in = neutral();
    for (auto unknown : {0u, 2u, 0xffffffffu}) {
        in.profile = static_cast<r::Profile>(unknown==2u?3u:unknown);
        expect_rejection(in, r::Error::unknown_profile);
        in = neutral(); in.neutral_evidence = static_cast<r::NeutralEvidence>(unknown);
        expect_rejection(in, r::Error::undeclared_neutral_context);
        in = neutral(); in.status_encoding = static_cast<r::StatusEncoding>(unknown);
        expect_rejection(in, r::Error::unknown_status_encoding);
        in = neutral();
    }
    constexpr std::array<std::uint32_t r::Input::*, 5> byte_fields{{
        &r::Input::adjusted_hit, &r::Input::attacker_reaction, &r::Input::attacker_limit,
        &r::Input::defender_reaction, &r::Input::defender_limit}};
    constexpr std::array<std::uint32_t r::Input::*, 4> word_fields{{
        &r::Input::attacker_status_word, &r::Input::defender_status_word,
        &r::Input::attacker_raw_flags, &r::Input::defender_raw_flags}};
    for (auto field : byte_fields) for (auto invalid : {256u, 65536u, 0xffffffffu}) {
        in = neutral(); in.*field = invalid;
        expect_rejection(in, r::Error::outside_field_width);
    }
    for (auto field : word_fields) for (auto invalid : {65536u, 0xffffffffu}) {
        in = neutral(); in.*field = invalid;
        expect_rejection(in, r::Error::outside_field_width);
    }
    for (unsigned bit = 0; bit < 16u; ++bit) {
        in = neutral(); in.defender_status_word = 1u << bit;
        expect_rejection(in, r::Error::unsupported_status_bits);
        in = neutral(); in.defender_raw_flags = 1u << bit;
        expect_rejection(in, r::Error::unsupported_raw_flags);
        if (bit != 14u) {
            in = neutral(); in.attacker_status_word = (1u << bit) | 0x4000u;
            expect_rejection(in, r::Error::unsupported_status_bits);
        }
        if (bit != 8u) {
            in = neutral(); in.attacker_raw_flags = (1u << bit) | 0x0100u;
            expect_rejection(in, r::Error::unsupported_raw_flags);
        }
    }
    for (unsigned bit = 0; bit < 32u; ++bit) {
        in = neutral(); in.unsupported_effects = 1u << bit;
        expect_rejection(in, r::Error::unsupported_effects);
    }
    // All odd offsets plus representable out-of-ring values; neither function masks them.
    for (std::uint32_t p = 0; p <= 256u; ++p) if (p > 126u || (p % 2u) != 0u) {
        in = neutral(); expect_rejection(in, r::Error::invalid_rng_pointer, p);
        auto state = synthetic_state(p);
        r::RngDraw out{65535u, 999u, 999u};
        const auto before_state = bytes(state);
        const auto before_out = bytes(out);
        CHECK(r::step_rng(state, out) == r::Error::invalid_rng_pointer);
        CHECK(bytes(state) == before_state && bytes(out) == before_out);
        ++rejected_calls;
    }
    expect_rejection(neutral(), r::Error::invalid_rng_pointer, 0xffffffffu);
    // Every validation category must precede even a miss/heat early return.
    for (auto hit : {0u, 100u}) for (auto heat : {0u, 0x4000u}) {
        auto context = neutral(); context.adjusted_hit = hit;
        context.attacker_status_word = heat;
        for (auto field : byte_fields) {
            in = context; in.*field = 256;
            expect_rejection(in, r::Error::outside_field_width);
        }
        for (auto field : word_fields) {
            in = context; in.*field = 65536;
            expect_rejection(in, r::Error::outside_field_width);
        }
        in = context; in.attacker_status_word |= 1u;
        expect_rejection(in, r::Error::unsupported_status_bits);
        in = context; in.defender_status_word = 1;
        expect_rejection(in, r::Error::unsupported_status_bits);
        in = context; in.attacker_raw_flags = 1;
        expect_rejection(in, r::Error::unsupported_raw_flags);
        in = context; in.defender_raw_flags = 1;
        expect_rejection(in, r::Error::unsupported_raw_flags);
        in = context; in.unsupported_effects = 1;
        expect_rejection(in, r::Error::unsupported_effects);
        in = context; in.profile = r::Profile::unknown;
        expect_rejection(in, r::Error::unknown_profile);
        in = context; in.neutral_evidence = r::NeutralEvidence::unknown;
        expect_rejection(in, r::Error::undeclared_neutral_context);
        in = context; in.status_encoding = r::StatusEncoding::unknown;
        expect_rejection(in, r::Error::unknown_status_encoding);
    }
}

void replay_saved() {
    for (const auto& v : saved_hit_vectors) {
        auto state = planned(v.pointer, v.raw, 1);
        auto expected = state;
        const auto first = reference_step(expected);
        CHECK(first == v.observed_raw);
        CHECK(expected.byte_pointer == v.observed_next);
        if (v.direct) {
            r::RngDraw out{};
            CHECK(r::step_rng(state, out) == r::Error::none);
            CHECK(out.raw_word == v.observed_raw);
            CHECK(out.raw_word % 100u == v.observed_first);
            CHECK(out.pointer_after == v.observed_next);
        } else {
            auto in = neutral(); in.adjusted_hit = v.hit;
            r::Result out{};
            CHECK(r::resolve_ordinary(in, state, out) == r::Error::none);
            CHECK(out.hit_raw_word == v.observed_raw);
            CHECK(out.hit == ((v.observed_first & 0x20u) == 0u));
            CHECK(out.draw_count == (out.hit ? 2u : 1u));
            // Saved fixture stopped before critical; this second step is only
            // an independent synthetic oracle, not another saved observation.
            if (out.hit) CHECK(reference_step(expected) == 1u);
            CHECK(!out.natural_critical);
        }
        check_state(state, expected);
    }
    for (const auto& v : saved_critical_vectors) {
        auto in = neutral();
        in.attacker_reaction = v.ar; in.attacker_limit = v.al;
        in.defender_reaction = v.dr; in.defender_limit = v.dl;
        in.attacker_raw_flags = v.flags; in.attacker_status_word = v.status;
        auto state = planned(0, v.raw_hit, v.raw_critical);
        auto expected = state;
        r::Result out{};
        CHECK(r::resolve_ordinary(in, state, out) == r::Error::none);
        CHECK(out.hit == ((v.observed_flags & 0x20u) == 0u));
        CHECK(out.doubled == ((v.observed_flags & 0x10u) != 0u));
        CHECK(out.natural_critical == (out.doubled && v.status == 0u));
        CHECK(out.pointer_after == v.observed_next);
        CHECK(out.draw_count == v.observed_next / 2u);
        if (v.threshold < 0) CHECK(!out.critical_threshold.has_value());
        else CHECK(out.critical_threshold == static_cast<unsigned>(v.threshold));
        CHECK(reference_step(expected) == v.raw_hit);
        if (out.draw_count == 2u) CHECK(reference_step(expected) == v.raw_critical);
        check_state(state, expected);
    }
}

void continuation_test() {
    auto state = synthetic_state(126), expected = state;
    for (unsigned i = 0; i < 1024; ++i) {
        auto in = neutral();
        in.adjusted_hit = (i * 37u) % 256u;
        in.attacker_reaction = (i * 53u) % 256u; in.attacker_limit = 255;
        in.defender_reaction = (i * 17u) % 256u; in.defender_limit = 101;
        in.attacker_status_word = i % 3u == 0u ? 0x4000u : 0u;
        in.attacker_raw_flags = i % 5u == 0u ? 0x0100u : 0u;
        const auto hitraw = reference_step(expected);
        const bool hit = hitraw % 100u < in.adjusted_hit;
        const unsigned d = in.defender_reaction < 101u ? in.defender_reaction : 101u;
        const unsigned delta = in.attacker_reaction > d ? in.attacker_reaction - d : 0u;
        const auto threshold = (in.attacker_raw_flags ? delta / 2u : delta) + 1u;
        const bool heat = in.attacker_status_word != 0u;
        unsigned draws = 1;
        bool crit = false;
        if (hit && !heat) {
            if (threshold == 256u) crit = true;
            else { crit = (reference_step(expected) & 255u) < threshold; ++draws; }
        }
        auto out = sentinel();
        CHECK(r::resolve_ordinary(in, state, out) == r::Error::none);
        ++synthetic_resolutions;
        CHECK(out.hit_raw_word == hitraw && out.hit == hit);
        CHECK(out.natural_critical == crit && out.draw_count == draws);
        CHECK(out.doubled == (hit && (heat || crit)));
        check_state(state, expected);
    }
}

auto result_fields(const r::Result& v){return std::tie(v.resolution_origin,v.critical_origin,v.hit,v.natural_critical,v.heat,v.heat_applied,v.doubled,v.draw_count,v.pointer_before,v.pointer_after,v.hit_raw_word,v.hit_remainder,v.delta_before_half,v.effective_delta,v.critical_threshold,v.critical_raw_word,v.critical_low_byte);}
void directional_profile_tests(){
 {auto v=neutral();v.profile=r::Profile::sfc_ordinary_directional_flags_v2;expect_rejection(v,r::Error::unknown_status_encoding);}
 {auto v=neutral();v.profile=r::Profile::sfc_ordinary_directional_flags_v2;v.status_encoding=r::StatusEncoding::sfc_status_and_critical_bit_projection_v2;v.defender_raw_flags=0x140u;expect_rejection(v,r::Error::unsupported_raw_flags);}
 for(unsigned hit=0;hit<256;++hit)for(unsigned flag:{0u,0x100u})for(unsigned pointer=0;pointer<128;pointer+=2){
 auto legacy=neutral();legacy.adjusted_hit=hit;legacy.attacker_raw_flags=flag;auto a=synthetic_state(pointer),b=a;r::Result x{},y{};
 CHECK(r::resolve_ordinary(legacy,a,x)==r::Error::none);
 auto directional=legacy;directional.profile=r::Profile::sfc_ordinary_directional_flags_v2;directional.status_encoding=r::StatusEncoding::sfc_status_and_critical_bit_projection_v2;directional.defender_raw_flags=0x100;
 CHECK(r::resolve_ordinary(directional,b,y)==r::Error::none);check_state(a,b);CHECK(result_fields(x)==result_fields(y));
 }
 for(unsigned bit=0;bit<16;++bit)if(bit!=8){auto v=neutral();v.profile=r::Profile::sfc_ordinary_directional_flags_v2;v.status_encoding=r::StatusEncoding::sfc_status_and_critical_bit_projection_v2;v.defender_raw_flags=1u<<bit;expect_rejection(v,r::Error::unsupported_raw_flags);}
}
} // namespace

int main() {
    ring_tests();
    hit_domain_tests();
    critical_domain_tests();
    limits_cross_product();
    failure_tests();
    replay_saved();
    continuation_test();
    directional_profile_tests();
    std::cout << "PASS: " << synthetic_resolutions << " synthetic resolutions; "
              << rejected_calls << " failure-atomic rejections; 16449 ring steps; "
              << "240 saved hit/RNG projections + 10 saved critical cases; "
              << checks << " checks. No game/emulator execution.\n";
}

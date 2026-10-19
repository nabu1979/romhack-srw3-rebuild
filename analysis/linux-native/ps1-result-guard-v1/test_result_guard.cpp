#include "result_guard.h"
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <type_traits>
#include <vector>

using namespace srw3::ps1_result_guard;
namespace {
unsigned checks = 0;
void check(bool condition, const char* label) {
    ++checks;
    if (!condition) {
        std::fprintf(stderr, "FAIL: %s\n", label);
        std::exit(1);
    }
}

struct Fixture {
    Guard guard;
    Registers g{};
    std::vector<unsigned char> ram = std::vector<unsigned char>(0x200000u);
    Context context{1, 1, 1, 1};
    Prefix prefix{{0x80011001u, 0x80012002u, 0x80013003u,
                   0x80014004u, 0x80015005u, 0x800173b1u}};
    SourceProof source{true, true};
    std::uint32_t site = 0x80069aecu;
    std::uint64_t occurrence = 17;

    Fixture() {
        for (unsigned i = 1; i < g.size(); ++i) g[i] = 0x12340000u + i;
        g[28] = 0x8013bcf0u;
        g[29] = 0x801f0000u;
        g[31] = 0x80069af4u;
        g[2] = 0x800934f4u;
        put(0x8011de2cu, 0x800934f4u);
        put(0x80122770u, 0x8009426cu);
        put(0x8011ddc8u, 0x800d46d4u);
        put(0x80123194u, 0x800d5638u);
        put(0x8013bf78u, 0x80011e50u);
        put(0x8013bf7cu, 0x89u);
        put(0x80011e4fu, 0x89, 1);
        put(0x80011e50u, 4, 1);
        put(0x8001845eu, 0x70, 1);
        put(0x8001845fu, 5, 1);
        put(0x8013bf98u, 6);
        for (unsigned i = 0; i < prefix.size(); ++i) put(0x80150d08u + i * 4u, prefix[i]);
        results(3, 2, 47, 918);
    }
    void put(std::uint32_t address, std::uint32_t value, unsigned width = 4) {
        for (unsigned i = 0; i < width; ++i)
            ram.at(address - 0x80000000u + i) = static_cast<unsigned char>(value >> (8u * i));
    }
    void results(std::uint16_t primary, std::uint16_t secondary,
                 std::uint16_t primary_damage, std::uint16_t secondary_damage) {
        put(0x8013c110u, primary, 2);
        put(0x8013c108u, secondary, 2);
        put(0x8013c112u, primary_damage, 2);
        put(0x8013c114u, primary_damage, 2);
        put(0x8013c10au, secondary_damage, 2);
        put(0x8013c10cu, secondary_damage, 2);
        put(0x8013c116u, 0xa55au, 2);
        put(0x8013c10eu, 0x5aa5u, 2);
    }
    Observation observation() const {
        return {&g, {ram.data(), ram.size()}, context, source, site, occurrence};
    }
    template<class F> bool read_only(F f) {
        const auto old_g = g;
        const auto old_ram = ram;
        const bool result = f();
        check(g == old_g && ram == old_ram, "CPU/RAM unchanged by guard");
        return result;
    }
    void open() { check(guard.begin_battle(context, prefix, true), "open authenticated battle"); }
    bool dispatch() {
        return read_only([&] { return guard.calculation_dispatch(observation(), 0x800934f4u, true); });
    }
    void arm() { open(); check(dispatch(), "calculation dispatch"); }
    void returned_state() {
        site = 0x80069af4u; g[2] = normal_calculation_return;
        put(g[29] - 8u, 0x80069af4u); // Original wrapper's saved caller RA.
    }
    bool returned() {
        return read_only([&] { return guard.calculation_return(observation(), normal_calculation_return); });
    }
    void publish() { arm(); returned_state(); check(returned(), "normal result publication"); }
    void animation_dispatch_state() {
        site = 0x80069aecu;
        occurrence = 23;
        g[2] = 0x800d46d4u;
        put(0x8013bf78u, 0x8001845fu);
        put(0x8013bf7cu, 0x70u);
        put(0x8013bf98u, 7);
        put(0x80150d20u, 0x80011e61u);
    }
    bool animation_dispatch() {
        return read_only([&] { return guard.animation_dispatch(observation(), 0x800d46d4u); });
    }
    void to_animation() {
        publish(); animation_dispatch_state();
        check(animation_dispatch(), "authenticated animation dispatch");
    }
    void animation_entry_state() {
        site = 0x800d5660u;
        g[29] -= 24u;
        g[31] = 0x800d4708u;
        // Do not require V0 == the old result return at this later site.
        g[2] = 0x80156cb6u;
        put(g[29] + 16u, 0x80069af4u);
    }
    bool qualify() {
        return read_only([&] { return guard.qualify(observation(), true); });
    }
    void ready() { to_animation(); animation_entry_state(); }
    void rejected(bool value) {
        check(!value, "invalid observation rejected");
        check(guard.phase() == Phase::closed && !guard.has_publication() &&
              guard.publication() == nullptr, "failure destroys stale publication");
    }
};

void successful_and_exhaustive() {
    static_assert(std::is_trivially_destructible<Guard>::value, "no owned runtime resource");
    static_assert(!std::is_copy_constructible<Guard>::value && !std::is_move_constructible<Guard>::value,
                  "publication ownership cannot be copied or moved");
    static_assert(sizeof(Guard) < 256, "bounded host storage");
    for (unsigned flags = 0; flags < 65536; ++flags) {
        check(fixed_both_hit_nonlethal(static_cast<std::uint16_t>(flags), 2) == (flags == 3),
              "exhaustive primary profile");
        check(fixed_both_hit_nonlethal(3, static_cast<std::uint16_t>(flags)) == (flags == 2),
              "exhaustive secondary profile");
    }
    for (const auto damage : {0u, 1u, 123u, 32768u, 65535u}) {
        Fixture f;
        f.results(3, 2, static_cast<std::uint16_t>(damage), static_cast<std::uint16_t>(65535u - damage));
        f.ready();
        const auto publication = *f.guard.publication();
        check(f.qualify(), "arbitrary original damage preserved");
        check(f.guard.phase() == Phase::qualified, "qualified phase");
        check(f.guard.publication()->primary == publication.primary &&
              f.guard.publication()->secondary == publication.secondary, "exact host copy preserved");
        f.rejected(f.qualify());
    }
    Fixture f;
    f.arm();
    f.results(3, 2, 777, 888); // Original computation publishes after dispatch.
    f.returned_state(); check(f.returned(), "capture return-time bytes, not pre-call bytes");
    check(f.guard.publication()->primary[2] == (777u & 255u), "post-call publication retained");
    f.animation_dispatch_state(); check(f.animation_dispatch(), "post-call animation");
    f.animation_entry_state(); check(f.qualify(), "post-call result qualifies");
}

void invalid_calculation_dispatches() {
    for (unsigned failure = 0; failure < 33; ++failure) {
        Fixture f; f.open();
        switch (failure) {
        case 0: f.site ^= 4; break;
        case 1: f.occurrence = 0; break;
        case 2: f.g[0] = 1; break;
        case 3: f.g[28] ^= 4; break;
        case 4: f.g[29] |= 1; break;
        case 5: f.g[29] = 0x80000000u; break;
        case 6: f.g[29] = 0x801ffff0u; break;
        case 7: f.g[31] ^= 4; break;
        case 8: f.g[2] ^= 4; break;
        case 9: f.put(0x8013bf78u, 0x80011eefu); break;
        case 10: f.put(0x8013bf7cu, 0x70); break;
        case 11: f.put(0x80011e4fu, 0x70, 1); break;
        case 12: f.put(0x80011e50u, 5, 1); break;
        case 13: f.put(0x8013bf98u, 7); break;
        case 14: f.context.epoch++; break;
        case 15: f.context.battle++; break;
        case 16: f.context.request++; break;
        case 17: f.context.root_generation++; break;
        case 18: f.source.vm_and_animation_native = false; break;
        case 19: f.source.original_result_path = false; break;
        case 20: f.ram.resize(0x1fffffu); break;
        case 21: f.put(0x8011de2cu, 0); break;
        case 22: f.put(0x80122770u, 0x800957a8u); break;
        case 23: f.put(0x8011ddc8u, 0); break;
        case 24: f.put(0x80123194u, 0); break;
        case 25: f.g[29] = 0xfffffffcu; break;
        case 26: f.ram.resize(0x200001u); break;
        default: f.put(0x80150d08u + 4u * (failure - 27u), 0); break;
        }
        f.rejected(f.dispatch());
    }
    for (unsigned failure = 0; failure < 4; ++failure) {
        Fixture f; f.open(); auto o = f.observation();
        if (failure == 0) o.registers = nullptr;
        if (failure == 1) o.memory.bytes = nullptr;
        f.rejected(f.read_only([&] {
            return f.guard.calculation_dispatch(o, failure == 2 ? 0x800957a8u : 0x800934f4u,
                                                failure != 3);
        }));
    }
}

void invalid_returns() {
    for (unsigned failure = 0; failure < 28; ++failure) {
        Fixture f; f.arm(); f.returned_state();
        switch (failure) {
        case 0: f.site ^= 4; break;
        case 1: f.occurrence++; break;
        case 2: f.g[2] = 0x5001; break;
        case 3: f.g[29] += 4; break;
        case 4: f.g[31] ^= 4; break;
        case 5: f.context.epoch++; break;
        case 6: f.context.battle++; break;
        case 7: f.context.request++; break;
        case 8: f.context.root_generation++; break;
        case 9: f.source.original_result_path = false; break;
        case 10: f.source.vm_and_animation_native = false; break;
        case 11: f.g[30]++; break;
        case 12: f.put(0x8013bf78u, 0x80011eefu); break;
        case 13: f.put(0x8013bf98u, 7); break;
        case 14: f.put(0x80011e50u, 5, 1); break;
        case 15: f.put(0x8013c110u, 7, 2); break;
        case 16: f.put(0x8013c108u, 6, 2); break;
        case 17: f.put(0x8013c108u, 10, 2); break;
        case 18: f.put(0x8013c110u, 11, 2); break;
        case 19: f.put(0x80150d08u, 0); break;
        default: f.g[16 + failure - 20]++; break;
        }
        f.rejected(f.returned());
    }
    Fixture f; f.arm(); f.returned_state();
    f.rejected(f.read_only([&] { return f.guard.calculation_return(f.observation(), 0x5001u); }));
    Fixture stale_ra; stale_ra.arm(); stale_ra.returned_state();
    stale_ra.put(stale_ra.g[29] - 8u, 0x800d4708u);
    stale_ra.rejected(stale_ra.returned());
}

void mutation_and_animation() {
    // Change every publication byte, including opaque bytes, at both boundaries.
    for (unsigned when = 0; when < 2; ++when) {
        for (unsigned byte = 0; byte < 16; ++byte) {
            Fixture f; f.publish(); f.animation_dispatch_state();
            if (when) { check(f.animation_dispatch(), "pre-mutation animation dispatch"); f.animation_entry_state(); }
            f.ram[0x13c108u + byte] ^= 0x80u;
            f.rejected(when ? f.qualify() : f.animation_dispatch());
        }
    }
    for (unsigned failure = 0; failure < 18; ++failure) {
        Fixture f; f.publish(); f.animation_dispatch_state();
        switch (failure) {
        case 0: f.occurrence = 17; break;
        case 1: f.occurrence = 16; break;
        case 2: f.site ^= 4; break;
        case 3: f.g[29] += 4; break;
        case 4: f.g[31] ^= 4; break;
        case 5: f.g[2] ^= 4; break;
        case 6: f.put(0x80150d20u, 0x80011e8au); break;
        case 7: f.put(0x8013bf98u, 6); break;
        case 8: f.put(0x8013bf78u, 0x80018461u); break;
        case 9: f.put(0x8013bf7cu, 0x89u); break;
        case 10: f.put(0x8001845eu, 0x89u, 1); break;
        case 11: f.put(0x8001845fu, 0x0fu, 1); break;
        case 12: f.context.epoch++; break;
        case 13: f.context.battle++; break;
        case 14: f.context.request++; break;
        case 15: f.context.root_generation++; break;
        case 16: f.source.original_result_path = false; break;
        case 17: f.source.vm_and_animation_native = false; break;
        }
        f.rejected(f.animation_dispatch());
    }
    for (unsigned failure = 0; failure < 21; ++failure) {
        Fixture f; f.ready();
        switch (failure) {
        case 0: f.site ^= 4; break;
        case 1: f.occurrence++; break;
        case 2: f.g[29] += 4; break;
        case 3: f.g[31] ^= 4; break;
        case 4: f.put(f.g[29] + 16u, 0x80093528u); break;
        case 5: f.put(0x8013bf78u, 0x80018461u); break;
        case 6: f.put(0x8013bf7cu, 0x89); break;
        case 7: f.put(0x8001845eu, 0x89, 1); break;
        case 8: f.put(0x8001845fu, 0x0f, 1); break;
        case 9: f.put(0x80150d20u, 0x80011e8au); break;
        case 10: f.put(0x8013bf98u, 8); break;
        case 11: f.context.epoch++; break;
        case 12: f.context.battle++; break;
        case 13: f.context.request++; break;
        case 14: f.context.root_generation++; break;
        case 15: f.source.original_result_path = false; break;
        case 16: f.source.vm_and_animation_native = false; break;
        case 17: f.g[0] = 1; break;
        case 18: f.g[28] ^= 4; break;
        case 19: f.put(0x80150d18u, 0); break;
        case 20: f.ram.resize(0x1fffffu); break;
        }
        f.rejected(f.qualify());
    }
    Fixture f; f.ready();
    f.rejected(f.read_only([&] { return f.guard.qualify(f.observation(), false); }));
}

void sequences_and_restore() {
    { Fixture f; f.rejected(f.dispatch()); }
    { Fixture f; f.open(); f.returned_state(); f.rejected(f.returned()); }
    { Fixture f; f.open(); f.animation_dispatch_state(); f.rejected(f.animation_dispatch()); }
    { Fixture f; f.open(); f.animation_entry_state(); f.rejected(f.qualify()); }
    { Fixture f; f.arm(); f.rejected(f.dispatch()); }
    { Fixture f; f.publish(); f.rejected(f.returned()); }
    { Fixture f; f.to_animation(); f.rejected(f.animation_dispatch()); }
    { Fixture f; f.publish(); f.animation_entry_state(); f.rejected(f.qualify()); }
    for (unsigned stage = 0; stage < 4; ++stage) {
        Fixture f;
        if (stage == 0) f.arm();
        if (stage == 1) f.publish();
        if (stage == 2) f.to_animation();
        if (stage == 3) f.ready();
        f.guard.invalidate();
        f.rejected(f.qualify());
        check(!f.guard.begin_battle(f.context, f.prefix, true), "cancelled context cannot reopen");
        ++f.context.epoch; // Restore increments epoch, even if battle counters restart.
        check(f.guard.begin_battle(f.context, f.prefix, true), "new timeline opens empty guard");
        check(!f.guard.has_publication(), "restore never imports a publication");
    }
    for (unsigned field = 0; field < 4; ++field) {
        Fixture f;
        if (field == 0) f.context.epoch = 0;
        if (field == 1) f.context.battle = 0;
        if (field == 2) f.context.request = 0;
        if (field == 3) f.context.root_generation = 0;
        check(!f.guard.begin_battle(f.context, f.prefix, true), "zero identity rejected");
    }
    { Fixture f; check(!f.guard.begin_battle(f.context, f.prefix, false), "unconfirmed route rejected");
      check(!f.guard.begin_battle(f.context, f.prefix, true), "failed route context cannot retry"); }
    { Fixture f; f.prefix[5] = 0; check(!f.guard.begin_battle(f.context, f.prefix, true), "wrong prompt prefix rejected"); }
    { Fixture f; f.open(); ++f.context.battle;
      check(f.guard.begin_battle(f.context, f.prefix, true), "new battle permitted");
      --f.context.battle;
      check(!f.guard.begin_battle(f.context, f.prefix, true), "old battle denied"); }
    { Fixture f; f.context.epoch = 9; f.context.battle = 9; f.open();
      --f.context.epoch; ++f.context.battle;
      check(!f.guard.begin_battle(f.context, f.prefix, true), "old epoch denied despite larger battle"); }
    { Fixture f; f.context.epoch = std::numeric_limits<std::uint64_t>::max();
      f.context.battle = std::numeric_limits<std::uint64_t>::max(); f.open();
      f.context.epoch = f.context.battle = 1;
      check(!f.guard.begin_battle(f.context, f.prefix, true), "counter wrap cannot resurrect context"); }
}
} // namespace

int main() {
    successful_and_exhaustive();
    invalid_calculation_dispatches();
    invalid_returns();
    mutation_and_animation();
    sequences_and_restore();
    std::printf("PASS %u host assertions; no guest execution\n", checks);
}

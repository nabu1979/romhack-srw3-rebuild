// Host-only tests of the new recovery-v1 coordinator. No guest assets or calls.
#include "visual_skip_scope.h"
#include <cstdio>
#include <cstdlib>
#include <limits>

using namespace srw3::visual_skip;
namespace {
std::uint64_t checks{};
void check(bool value, const char* label) {
    ++checks;
    if (!value) { std::fprintf(stderr, "FAIL %s\n", label); std::exit(1); }
}
Capability profile() {
    Capability c;
    c.renderer = Renderer::software_sdl2;
    c.aspect_4_3 = c.input_supported = true;
    return c;
}
struct Fixture {
    Coordinator c;
    Context context{1, 1, 1};
    std::uint64_t generation{};
    Fixture() {
        check(c.restore(1) == Result::ok, "initial epoch");
        check(c.open_prompt(context) == Result::ok, "first prompt");
    }
    Sample packet(std::uint32_t word = released_buttons) {
        Sample s;
        s.context = context;
        s.raw_generation = s.mapped_generation = ++generation;
        s.raw_active_low = s.mapped_active_low = word;
        s.packet_valid = s.identity_mapping = s.eligible = true;
        return s;
    }
    void release() { check(c.sample(packet()) == Result::ok, "valid release arms"); }
    Lease request() {
        release();
        check(c.sample(packet(square_only_buttons)) == Result::request_created, "fresh Square edge");
        const auto l = c.pending_lease();
        check(l.serial && l.context == context && !c.snapshot().consumed, "pending lease unconsumed");
        return l;
    }
    Lease active() {
        const auto l = request();
        check(c.can_begin(l, profile(), true, true) == Result::ok, "admission preflight");
        check(c.begin(l, profile(), {true, true, true}) == Result::ok, "host accepted begin");
        check(c.suppress_outputs() && c.snapshot().consumed && !c.pending_lease().serial, "one-use active");
        return l;
    }
};
constexpr CommitProof commit{17, 0x1000, 0x2000, true};
constexpr TailProof tail{17, 0x1000, 0x2000, original_normal_return, true, true};

void input_tests() {
    Fixture f;
    check(f.c.sample(f.packet(square_only_buttons)) == Result::invalid_sample, "held before release cannot request");
    check(!f.c.pending_lease().serial, "held cannot issue a lease");
    f.release();
    check(f.c.sample(f.packet(0)) == Result::invalid_sample, "invalid zero is not a release");
    check(f.c.sample(f.packet(square_only_buttons)) == Result::invalid_sample, "chord disarms release");
    (void)f.request();
    for (std::uint32_t word = 0; word <= 0xffffu; ++word) {
        Fixture each;
        each.release();
        const auto result = each.c.sample(each.packet(word));
        check((result == Result::request_created) == (word == square_only_buttons), "only native Square word requests");
        check(!each.c.snapshot().consumed && !each.c.suppress_outputs(), "input cannot consume or suppress");
    }
    for (unsigned mutation = 0; mutation != 12; ++mutation) {
        Fixture each;
        each.release();
        auto bad = each.packet(square_only_buttons);
        switch (mutation) {
        case 0: bad.packet_valid = false; break;
        case 1: bad.identity_mapping = false; break;
        case 2: bad.eligible = false; break;
        case 3: bad.synthetic = 1; break;
        case 4: bad.raw_active_low = 0; break;
        case 5: bad.mapped_active_low = 0xffff; break;
        case 6: bad.raw_active_low = 0x17fff; break;
        case 7: bad.mapped_active_low = 0x17fff; break;
        case 8: bad.raw_generation = 0; break;
        case 9: bad.mapped_generation = 0; break;
        case 10: ++bad.mapped_generation; ++each.generation; break;
        case 11: bad.raw_generation = bad.mapped_generation = 1; break;
        }
        check(each.c.sample(bad) != Result::request_created, "bad packet rejected");
        check(!each.c.snapshot().armed && !each.c.pending_lease().serial, "bad packet discards arm");
        check(each.c.sample(each.packet(square_only_buttons)) == Result::invalid_sample, "bad packet cannot bridge release and press");
        (void)each.request();
    }
    Fixture stale;
    const auto release = stale.packet();
    check(stale.c.sample(release) == Result::ok, "release fixture");
    check(stale.c.sample(release) == Result::invalid_generation, "duplicate packet never re-arms");
    check(!stale.c.snapshot().armed, "duplicate packet conservatively disarms");
    auto repaired = stale.packet();
    repaired.packet_valid = false;
    check(stale.c.sample(repaired) == Result::invalid_sample, "invalid packet raises floor");
    repaired.packet_valid = true;
    check(stale.c.sample(repaired) == Result::invalid_generation, "same generation cannot be repaired");
    Fixture foreign;
    foreign.release();
    auto alien = foreign.packet();
    alien.context.battle = 2;
    check(foreign.c.sample(alien) == Result::invalid_context, "foreign context rejected");
    check(foreign.c.snapshot().armed, "foreign context cannot mutate owned state");
}
void capability_tests() {
    check(!supported(Capability{}), "default capability unsupported");
    check(supported(profile()), "narrow profile supported");
    bool Capability::* flags[] = {
        &Capability::render_thread, &Capability::present_thread, &Capability::frame_generation,
        &Capability::xr, &Capability::netplay, &Capability::replay, &Capability::headless,
        &Capability::other_fast_forward, &Capability::other_hard_mute
    };
    for (const auto flag : flags) { auto c = profile(); c.*flag = true; check(!supported(c), "unsupported capability guard"); }
    auto c = profile(); c.aspect_4_3 = false; check(!supported(c), "aspect guard");
    c = profile(); c.input_supported = false; check(!supported(c), "input guard");
    c = profile(); c.renderer = Renderer::unknown; check(!supported(c), "renderer guard");
    c.renderer = static_cast<Renderer>(99); check(!supported(c), "unknown renderer enum guard");
}
void admission_tests() {
    Fixture f;
    const auto l = f.request();
    for (unsigned i = 0; i != 100; ++i) {
        check(f.c.can_begin(l, profile(), true, true) == Result::ok, "preflight repeatable read");
        check(f.c.pending_lease() == l && !f.c.snapshot().consumed && !f.c.suppress_outputs(), "preflight cannot consume");
    }
    for (unsigned mutation = 0; mutation != 7; ++mutation) {
        auto bad = l;
        auto cap = profile();
        BeginProof proof{true, true, true};
        switch (mutation) {
        case 0: ++bad.serial; break;
        case 1: ++bad.context.battle; break;
        case 2: cap.netplay = true; break;
        case 3: proof.same_battle = false; break;
        case 4: proof.original_admission = false; break;
        case 5: proof.host_accepted = false; break;
        case 6: bad = {}; break;
        }
        check(f.c.begin(bad, cap, proof) != Result::ok, "failed admission rejected");
        check(f.c.pending_lease() == l && !f.c.snapshot().consumed && !f.c.suppress_outputs(), "refusal nonconsumption");
    }
    check(f.c.begin(l, profile(), {true, true, true}) == Result::ok, "same refused lease still admits");
    check(f.c.begin(l, profile(), {true, true, true}) == Result::wrong_phase, "lease begin once");
    check(f.c.suppress_outputs(), "duplicate admission has no side effect");
    check(f.c.open_prompt({1, 2, 2}) == Result::wrong_phase, "active scope cannot be replaced by prompt");
    check(f.c.cancel({1, 2, 2}) == Result::invalid_context && f.c.suppress_outputs(), "foreign cancellation inert");
    check(f.c.cancel(f.context) == Result::ok, "owned cancellation");
    check(!f.c.suppress_outputs() && f.c.snapshot().consumed && !f.c.pending_lease().serial, "cancel preserves consumed battle lock");
    check(f.c.open_prompt({1, 1, 2}) == Result::stale_context, "consumed battle cannot rearm");
    check(f.c.begin(l, profile(), {true, true, true}) != Result::ok, "cancelled lease cannot reopen");
}
void lifecycle_tests() {
    Fixture f;
    const auto first = f.request();
    check(f.c.cancel(f.context) == Result::ok, "pending cancellation");
    check(!f.c.snapshot().consumed, "pending cancellation is not consumption");
    check(f.c.open_prompt(f.context) == Result::stale_context, "cancelled prompt never replayed");
    f.context.prompt = 2;
    check(f.c.open_prompt(f.context) == Result::ok, "fresh unconsumed prompt");
    const auto second = f.active();
    check(second.serial > first.serial, "serial monotonic across cancelled requests");
    check(f.c.commit_enter(second, commit) == Result::ok && f.c.suppress_outputs(), "commit entry keeps suppression");
    check(f.c.normal_tail(second, tail) == Result::ok, "exact normal tail");
    check(!f.c.suppress_outputs() && f.c.snapshot().consumed && f.c.snapshot().phase == Phase::completed, "tail completes once");
    check(f.c.normal_tail(second, tail) != Result::ok, "duplicate tail rejected");
    check(f.c.cancel(f.context) == Result::ok && f.c.snapshot().phase == Phase::completed, "cancel cannot overwrite completion");
    check(f.c.open_prompt({1, 1, 3}) == Result::stale_context, "completed battle cannot rearm");
    f.context = {1, 2, 1};
    check(f.c.open_prompt(f.context) == Result::ok, "next battle allowed");
    check(f.c.sample(f.packet(square_only_buttons)) == Result::invalid_sample, "next battle needs its own release");
    check(f.c.open_prompt({1, 1, 4}) == Result::stale_context, "earlier battle refused");
    const auto next = f.request();
    check(next.serial > second.serial, "serial monotonic across battles");
}
void proof_tests() {
    for (unsigned mutation = 0; mutation != 7; ++mutation) {
        Fixture f;
        const auto l = f.active();
        auto p = commit;
        switch (mutation) {
        case 0: p.occurrence = 0; break;
        case 1: p.sp = 0; break;
        case 2: ++p.sp; break;
        case 3: p.ra = 0; break;
        case 4: ++p.ra; break;
        case 5: p.verified = false; break;
        case 6: check(f.c.commit_enter(l, p) == Result::ok, "duplicate entry fixture"); break;
        }
        check(f.c.commit_enter(l, p) == Result::invalid_proof, "malformed or repeated owned commit cancels");
        check(!f.c.suppress_outputs() && f.c.snapshot().consumed, "bad commit releases but retains lock");
        check(f.c.normal_tail(l, tail) != Result::ok, "cancelled commit never normal-completes");
    }
    for (unsigned mutation = 0; mutation != 7; ++mutation) {
        Fixture f;
        const auto l = f.active();
        auto p = tail;
        if (mutation != 6) check(f.c.commit_enter(l, commit) == Result::ok, "tail fixture entry");
        switch (mutation) {
        case 0: ++p.occurrence; break;
        case 1: p.sp += 4; break;
        case 2: p.ra += 4; break;
        case 3: p.return_value = 0; break;
        case 4: p.restored_registers = false; break;
        case 5: p.normal_return = false; break;
        default: break;
        }
        check(f.c.normal_tail(l, p) == Result::invalid_proof, "tail must match exact entered commit");
        check(!f.c.suppress_outputs() && f.c.snapshot().consumed && f.c.snapshot().phase == Phase::cancelled, "bad tail is cancellation not completion");
    }
    Fixture foreign;
    const auto l = foreign.active();
    auto other = l; ++other.serial;
    check(foreign.c.commit_enter(other, commit) == Result::invalid_lease && foreign.c.suppress_outputs(), "foreign commit cannot affect owner");
    check(foreign.c.commit_enter(l, commit) == Result::ok, "owned commit");
    check(foreign.c.normal_tail(other, tail) == Result::invalid_lease && foreign.c.suppress_outputs(), "foreign tail cannot affect owner");
    check(foreign.c.normal_tail(l, tail) == Result::ok, "owner retains valid exact tail");
}
void restore_and_exhaustion_tests() {
    constexpr auto max = std::numeric_limits<std::uint64_t>::max();
    static_assert(next_counter(0) == 1 && next_counter(max - 1) == max && next_counter(max) == max,
                  "counter helper saturates, never wraps");
    for (unsigned stage = 0; stage != 4; ++stage) {
        Fixture f;
        Lease l{};
        if (stage == 0) f.release();
        if (stage == 1) l = f.request();
        if (stage >= 2) l = f.active();
        if (stage == 3) check(f.c.commit_enter(l, commit) == Result::ok, "restore committing fixture");
        check(f.c.restore(2) == Result::ok, "new epoch invalidates all old phases");
        check(!f.c.suppress_outputs() && !f.c.pending_lease().serial && !f.c.snapshot().consumed && !f.c.snapshot().armed, "restore clears old policy");
        check(f.c.begin(l, profile(), {true, true, true}) != Result::ok, "old lease cannot survive restore");
        check(f.c.open_prompt({1, 2, 2}) == Result::invalid_context, "old context cannot survive restore");
        check(f.c.open_prompt({3, 1, 1}) == Result::invalid_context, "future epoch cannot preempt timeline");
        check(f.c.open_prompt({2, 1, 1}) == Result::ok, "new exact timeline opens");
        f.context = {2, 1, 1}; f.generation = 0;
        const auto fresh = f.request();
        check(fresh.serial == 1 && fresh.context.epoch == 2, "new epoch may restart serial");
    }
    for (unsigned mutation = 0; mutation != 8; ++mutation) {
        Fixture f;
        Result result{};
        if (mutation < 4) {
            (void)f.active();
            const std::uint64_t epochs[] = {0, 1, max, 0};
            if (mutation == 3) check(f.c.restore(2) == Result::ok, "backwards fixture");
            result = f.c.restore(mutation == 3 ? 1 : epochs[mutation]);
        } else if (mutation == 4 || mutation == 5) {
            auto s = f.packet();
            if (mutation == 4) s.raw_generation = max;
            else s.mapped_generation = max;
            result = f.c.sample(s);
        } else if (mutation == 6) {
            result = f.c.open_prompt({1, max, 1});
        } else {
            const auto l = f.active(); auto p = commit; p.occurrence = max;
            result = f.c.commit_enter(l, p);
        }
        check(result != Result::ok && f.c.snapshot().phase == Phase::disabled, "exhaustion and invalid restore fail closed");
        check(!f.c.suppress_outputs() && !f.c.pending_lease().serial, "terminal failure drops policy output gate");
        check(f.c.restore(10) == Result::exhausted, "exhausted instance cannot reset counters into reuse");
    }
    Fixture max_prompt;
    check(max_prompt.c.open_prompt({1, 1, max}) == Result::exhausted, "prompt exhaustion reserved");
    Fixture old_generation;
    old_generation.release();
    const auto generation = old_generation.generation;
    check(old_generation.c.cancel(old_generation.context) == Result::ok, "generation continuity fixture");
    old_generation.context.prompt = 2;
    check(old_generation.c.open_prompt(old_generation.context) == Result::ok, "next unconsumed prompt");
    auto s = old_generation.packet(); s.raw_generation = s.mapped_generation = generation;
    check(old_generation.c.sample(s) == Result::invalid_generation, "new prompt cannot replay old generation");
}
}
int main() {
    input_tests(); capability_tests(); admission_tests(); lifecycle_tests(); proof_tests();
    restore_and_exhaustion_tests();
    std::printf("PASS %llu checks; recovery-v1 pure host coordinator, exhaustive 16-bit button words\n",
                static_cast<unsigned long long>(checks));
}

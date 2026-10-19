#include "no_animation.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <type_traits>

using namespace srw3::native_no_animation;
namespace {
unsigned checks;
void check(bool ok, const char* message) {
    ++checks;
    if (!ok) { std::fprintf(stderr, "FAIL: %s\n", message); std::exit(1); }
}
struct Fixture {
    Machine machine;
    ConfirmedSquare receipt{};
    View view{};
    std::uint64_t next = 20;
    Fixture() {
        receipt.context = {1, 1, 1, 1};
        receipt.source = {1, true, true, true, true};
        receipt.base_depth = 1;
        receipt.prefix = {{0x80011375u, 0, 0, 0, 0, 0}};
        receipt.route = InputRoute::player_52;
        receipt.prompt_floor = 9; receipt.release_generation = 10;
        receipt.press_generation = receipt.raw_generation = receipt.mapped_generation = 11;
        receipt.confirmation_occurrence = 12;
        receipt.confirmation_return = 0x5003;
        receipt.press_raw = receipt.press_mapped = 0x7fff;
        receipt.packet_valid = receipt.identity_mapping = receipt.eligible = receipt.confirmed_owner = true;
        view.context = receipt.context; view.source = receipt.source; view.prefix = receipt.prefix;
        view.authenticated = true; view.original_return_verified = true;
        view.gp = 0x8013bcf0u; view.sp = 0x801f0000u; view.ra = 0x80069af4u;
        view.depth = receipt.base_depth;
        for (unsigned i = 0; i < view.saved.size(); ++i) view.saved[i] = 1000 + i;
        for (unsigned i = 0; i < view.publication.size(); ++i)
            view.publication[i] = static_cast<unsigned char>(71 + i * 7);
    }
    template<class F> auto immutable(F fn) {
        unsigned char before[sizeof(View)];
        std::memcpy(before, &view, sizeof(View));
        auto result = fn();
        check(std::memcmp(before, &view, sizeof(View)) == 0, "const View unchanged");
        return result;
    }
    void begin() { check(machine.begin(receipt), "confirmed fresh Square accepted"); }
    void call(std::uint32_t operand, std::uint32_t opcode, std::uint32_t sub,
              std::uint32_t dispatcher, std::uint32_t subhandler = 0) {
        view.occurrence = next++;
        view.site = 0x80069aecu; view.ra = 0x80069af4u; view.sp = 0x801f0000u;
        view.operand = operand; view.opcode = opcode; view.subcommand = sub;
        view.dispatcher = dispatcher; view.subhandler = subhandler; view.v0 = dispatcher;
    }
    bool dispatch(bool continuation = false) {
        return immutable([&] { return machine.dispatch(view, {continuation}); });
    }
    void return_state(std::uint32_t value) {
        view.site = 0x80069af4u; view.sp = 0x801f0000u; view.ra = 0x80069af4u; view.v0 = value;
    }
    bool returned() { return immutable([&] { return machine.returned(view); }); }
    void calc() {
        begin(); call(0x80011e50u, 0x89, 4, 0x800934f4u, 0x8009426cu);
        check(dispatch(), "original calculation dispatch");
        return_state(0x6001); check(returned(), "original calculation completed");
    }
    void test_dispatch() {
        calc(); call(0x80011e52u, 0xd0, 2, 0x800b9e28u, 0x800b9ed4u);
        view.flag_id = 1; check(dispatch(), "D0/02 dispatch");
    }
    void test_site(std::uint32_t original = 0) {
        view.site = 0x800b9efcu; view.sp -= 48; view.ra = 0x800b9ef8u; view.v0 = original;
        view.saved_ra_16 = 0x800b9e5cu; view.saved_ra_40 = 0x80069af4u;
    }
    Decision choose() { return immutable([&] { return machine.choose_true_arm(view); }); }
    void select(std::uint32_t original = 0) {
        test_dispatch(); test_site(original);
        check(choose() == Decision::true_arm_once, "one original true-arm permission");
    }
    void selected_return() {
        return_state(0x6003); check(returned(), "D0 original normal return");
    }
    void branch() {
        selected_return(); call(0x80011e56u, 0xf0, 0, 0x800c1a58u);
        check(dispatch(), "F0 dispatch"); return_state(0xf000);
        view.operand = 0x80011e64u; view.subcommand = 0x89; // live operand now points at next opcode
        check(returned(), "F0 original operand advance and return");
    }
    void join() {
        branch(); call(0x80011e65u, 0x89, 0x0a, 0x800934f4u, 0x80097a58u);
        check(dispatch(), "shared 89/0A dispatch"); return_state(0x6001);
        check(returned(), "shared 89/0A original return");
    }
    void continuation(std::uint32_t result, std::uint32_t depth) {
        call(0x80011e67u, 0x0a, 1, 0x80069fe4u); check(dispatch(true), "owned original continuation");
        return_state(result); view.operand = 0x80011e71u; view.depth = depth;
        view.return_slot = 0x80011e8au; check(returned(), "native continuation return without value prediction");
    }
    void commit_dispatch() {
        call(0x80011eefu, 0x89, 5, 0x800934f4u, 0x800957a8u);
        view.depth = receipt.base_depth + 1; view.return_slot = 0x80011e8au;
        check(dispatch(), "original shared commit dispatch");
    }
    void commit_entry_state() {
        view.site = 0x800957a8u; view.sp -= 24; view.ra = 0x80093528u;
        view.saved_ra_16 = 0x80069af4u;
    }
    bool enter() { return immutable([&] { return machine.commit_enter(view); }); }
    bool tail() { return immutable([&] { return machine.commit_tail(view); }); }
    void finish() {
        commit_dispatch(); commit_entry_state(); check(enter(), "original commit entry");
        // The ORIGINAL commit is allowed to change results. This module neither
        // supplies nor verifies HP/EN computation and must not freeze its RAM.
        view.publication.fill(0xe3);
        view.site = 0x80095da4u; view.v0 = 0x6001;
        check(tail(), "original restored commit tail");
        return_state(0x6001); check(returned(), "original wrapper commit return");
        check(machine.status().phase == Phase::commit_completed, "commit-only completion");
    }
    void rejected(bool value) {
        check(!value, "bad event refused");
        check(machine.status().phase == Phase::cancelled || machine.status().phase == Phase::disabled,
              "bad event cancels host state");
    }
};

void success() {
    static_assert(!std::is_copy_constructible<Machine>::value, "receipt cannot be copied");
    static_assert(!std::is_move_constructible<Machine>::value, "receipt cannot be moved");
    static_assert(sizeof(Machine) < 512, "bounded host state");
    for (auto route : {InputRoute::player_52, InputRoute::enemy_51}) {
        for (unsigned original : {0u, 0x40u}) {
            for (unsigned opaque : {0u, 2u, 3u, 6u, 8u, 0xffu}) {
                Fixture f; f.receipt.route = route;
                if (route == InputRoute::enemy_51) {
                    f.receipt.base_depth = 6;
                    f.receipt.prefix = {{0x80010101u, 0x80020202u, 0x80030303u,
                                        0x80040404u, 0x80050505u, 0x800173b1u}};
                    f.view.prefix = f.receipt.prefix; f.view.depth = f.receipt.base_depth;
                    f.receipt.confirmation_return = 0x5002;
                    f.receipt.choice_occurrence = 13; f.receipt.choice_return = 0x5001;
                }
                f.view.publication.fill(static_cast<unsigned char>(opaque));
                f.select(original); f.join();
                f.continuation(0, f.receipt.base_depth); // Ordinary wait return is not guessed away.
                f.continuation(0x6001, f.receipt.base_depth + 1);
                f.continuation(0xf000, f.receipt.base_depth);
                f.finish();
                check(f.machine.status().branch_consumed, "one-shot remains consumed at commit return");
                check(f.choose() == Decision::original, "cannot reissue after completion");
            }
        }
    }
}

void bad_input() {
    for (unsigned n = 0; n < 31; ++n) {
        Fixture f;
        switch (n) {
        case 0: f.receipt.press_raw = f.receipt.press_mapped = 0xdfffu; break; // ordinary Circle
        case 1: f.receipt.press_raw = f.receipt.press_mapped = 0xffffu; break;
        case 2: f.receipt.release_generation = 9; break;
        case 3: f.receipt.release_generation = 11; break;
        case 4: f.receipt.raw_generation = 10; break;
        case 5: f.receipt.mapped_generation = 10; break;
        case 6: f.receipt.release_raw = 0x7fff; break;
        case 7: f.receipt.release_mapped = 0x7fff; break;
        case 8: f.receipt.press_raw = 0x17fff; break;
        case 9: f.receipt.synthetic = 0x20; break;
        case 10: f.receipt.packet_valid = false; break;
        case 11: f.receipt.identity_mapping = false; break;
        case 12: f.receipt.eligible = false; break;
        case 13: f.receipt.confirmed_owner = false; break;
        case 14: f.receipt.confirmation_return = 0x5007; break;
        case 15: f.receipt.confirmation_occurrence = 0; break;
        case 16: f.receipt.choice_occurrence = 13; break;
        case 17: f.receipt.choice_return = 0x5001; break;
        case 18: f.receipt.source = {}; break;
        case 19: f.receipt.source.input_vm = false; break;
        case 20: f.receipt.source.original_result = false; break;
        case 21: f.receipt.source.original_branch = false; break;
        case 22: f.receipt.source.original_shared_commit = false; break;
        case 23: f.receipt.context.epoch = 0; break;
        case 24: f.receipt.context.battle = 0; break;
        case 25: f.receipt.context.request = 0; break;
        case 26: f.receipt.context.root_generation = 0; break;
        case 27: f.receipt.route = InputRoute::unknown; break;
        case 28: f.receipt.prefix[0] = 0; break;
        case 29: f.receipt.press_generation = std::numeric_limits<std::uint64_t>::max(); break;
        case 30: f.receipt.route = InputRoute::enemy_51; break; // missing original enemy confirmations
        }
        check(!f.machine.begin(f.receipt), "unconfirmed/stale/Circle input never arms");
        f.test_site(); check(f.choose() == Decision::original, "normal branch preserved without fresh receipt");
    }
    Fixture fresh;
    check(fresh.choose() == Decision::original, "ordinary unrequested branch untouched");
}

void owner_rejection() {
    for (unsigned n = 0; n < 24; ++n) {
        Fixture f; f.test_dispatch(); f.test_site();
        switch (n) {
        case 0: f.view.site ^= 4; break;
        case 1: f.view.occurrence++; break;
        case 2: f.view.sp += 4; break;
        case 3: f.view.ra ^= 4; break;
        case 4: f.view.saved_ra_16 ^= 4; break;
        case 5: f.view.saved_ra_40 ^= 4; break;
        case 6: f.view.operand++; break;
        case 7: f.view.opcode++; break;
        case 8: f.view.subcommand++; break;
        case 9: f.view.dispatcher ^= 4; break;
        case 10: f.view.subhandler ^= 4; break;
        case 11: f.view.depth++; break;
        case 12: f.view.flag_id++; break;
        case 13: f.view.v0 = 1; break;
        case 14: f.view.context.epoch++; break;
        case 15: f.view.context.battle++; break;
        case 16: f.view.context.request++; break;
        case 17: f.view.context.root_generation++; break;
        case 18: f.view.source.generation++; break;
        case 19: f.view.authenticated = false; break;
        case 20: f.view.gp ^= 4; break;
        case 21: f.view.zero = 1; break;
        case 22: f.view.saved[8]++; break;
        case 23: f.view.prefix[0]++; break;
        }
        check(f.choose() == Decision::original, "wrong owner cannot override");
        check(!f.machine.status().branch_consumed, "no authority consumed on rejected choice");
    }
    for (unsigned stage = 0; stage < 4; ++stage) {
        for (unsigned byte = 0; byte < 16; ++byte) {
            Fixture f; f.test_dispatch();
            if (stage == 0) {
                f.test_site(); f.view.publication[byte] ^= 1;
                check(f.choose() == Decision::original, "publication mutation before override rejected");
            } else {
                f.test_site(); check(f.choose() == Decision::true_arm_once, "pre-mutation choose");
                if (stage >= 2) f.selected_return();
                if (stage == 1) f.return_state(0x6003);
                if (stage == 2) f.call(0x80011e56u, 0xf0, 0, 0x800c1a58u);
                if (stage == 3) {
                    f.call(0x80011e56u, 0xf0, 0, 0x800c1a58u); check(f.dispatch(), "F0 before mutation");
                    f.return_state(0xf000); f.view.operand = 0x80011e64u;
                }
                f.view.publication[byte] ^= 1;
                f.rejected(stage == 2 ? f.dispatch() : f.returned());
            }
        }
    }
}

void sequences() {
    { Fixture f; f.test_dispatch(); f.rejected(f.dispatch()); }
    { Fixture f; f.calc(); f.rejected(f.returned()); }
    { Fixture f; f.test_dispatch(); f.return_state(0x6003); f.rejected(f.returned()); }
    { Fixture f; f.select(); check(f.choose() == Decision::original, "duplicate predicate cannot override twice");
      check(f.machine.status().branch_consumed, "cancel preserves one-shot consumption"); }
    { Fixture f; f.calc(); f.call(0x80011e65u, 0x89, 10, 0x800934f4u, 0x80097a58u);
      f.rejected(f.dispatch()); }
    { Fixture f; f.select(); f.selected_return();
      f.call(0x80011e56u, 0xf0, 0, 0x800c1a58u); check(f.dispatch(), "F0 bad return setup");
      f.return_state(0x6002); f.rejected(f.returned()); }
    { Fixture f; f.select(); f.selected_return();
      f.call(0x80011e56u, 0xf0, 0, 0x800c1a58u); check(f.dispatch(), "F0 wrong live operand setup");
      f.return_state(0xf000); f.rejected(f.returned()); }
    { Fixture f; f.select(); f.join();
      f.call(0x80011e67u, 10, 1, 0x80069fe4u); f.rejected(f.dispatch()); }
    { Fixture f; f.select(); f.join(); f.call(0x80011e67u, 10, 1, 0x80069fe4u);
      check(f.dispatch(true), "owned continuation"); f.return_state(0x6001);
      f.view.original_return_verified = false; f.rejected(f.returned()); }
    for (unsigned bad = 0; bad < 5; ++bad) {
        Fixture f; f.select(); f.join();
        if (bad == 0) f.call(0x80011e50u, 0x89, 4, 0x800934f4u, 0x8009426cu);
        if (bad == 1) f.call(0x8001845fu, 0x70, 5, 0x800d46d4u, 0x800d5638u);
        if (bad == 2) f.call(0x80011dcbu, 0x52, 0, 0x8006ae50u);
        if (bad == 3) f.call(0x80011d56u, 0x51, 1, 0x8006a5ccu);
        if (bad == 4) f.call(0x80011e50u, 0x89, 5, 0x800934f4u, 0x800957a8u);
        f.rejected(f.dispatch(true));
    }
    { Fixture f; f.select(); f.join(); f.commit_dispatch();
      f.return_state(0x6001); f.rejected(f.returned()); }
    { Fixture f; f.select(); f.join(); f.commit_dispatch(); f.commit_entry_state();
      f.view.site = 0x80095da4u; f.view.v0 = 0x6001; f.rejected(f.tail()); }
    { Fixture f; f.select(); f.join(); f.commit_dispatch(); f.commit_entry_state();
      check(f.enter(), "commit entry once"); f.rejected(f.enter()); }
    { Fixture f; f.select(); f.join(); f.commit_dispatch(); f.commit_entry_state();
      check(f.enter(), "bad commit register setup"); f.view.site = 0x80095da4u; f.view.v0 = 0x6001;
      f.view.saved[1]++; f.rejected(f.tail()); }
}

void timelines() {
    { Fixture f; f.select(); f.machine.cancel(); check(f.choose() == Decision::original, "cancel stops token");
      check(!f.machine.begin(f.receipt), "same battle replay refused"); }
    { Fixture f; f.test_dispatch(); f.test_site(); check(f.machine.on_timeline(2), "new timeline cancels");
      check(f.choose() == Decision::original, "old timeline receipt cannot choose");
      f.receipt.context.epoch = 2; check(f.machine.begin(f.receipt), "new epoch permits new confirmed battle"); }
    { Fixture f; f.begin(); check(!f.machine.on_timeline(0), "zero epoch disables");
      f.receipt.context.epoch = 2; check(!f.machine.begin(f.receipt), "disabled object stays disabled"); }
    { Fixture f; f.begin(); check(f.machine.on_timeline(2), "advance epoch");
      check(!f.machine.on_timeline(1), "regressed epoch disables"); }
    { Fixture f; f.begin(); f.machine.cancel(); f.receipt.context.battle = 2;
      f.receipt.confirmation_occurrence = 100;
      check(!f.machine.begin(f.receipt), "new battle cannot reuse an old physical Square edge"); }
    { Fixture f; f.receipt.base_depth = 6;
      check(!f.machine.begin(f.receipt), "player cannot invent enemy VM frames"); }
    { Fixture f; f.receipt.prefix[1] = 0x800173b1u;
      check(!f.machine.begin(f.receipt), "player receipt unused prefix words must be zero"); }
    { Fixture f; f.select(); f.join(); f.finish();
      f.receipt.context.battle = 2; f.receipt.context.request = 2;
      f.receipt.confirmation_occurrence = 100;
      f.receipt.release_generation = 20; f.receipt.press_generation = 21;
      f.receipt.raw_generation = f.receipt.mapped_generation = 21;
      check(f.machine.begin(f.receipt), "new battle fresh receipt resets");
      check(!f.machine.status().branch_consumed && !f.machine.status().call_active, "new battle contains no stale token"); }
}
} // namespace

int main() {
    success(); bad_input(); owner_rejection(); sequences(); timelines();
    std::printf("PASS %u synthetic host assertions; no guest execution\n", checks);
}

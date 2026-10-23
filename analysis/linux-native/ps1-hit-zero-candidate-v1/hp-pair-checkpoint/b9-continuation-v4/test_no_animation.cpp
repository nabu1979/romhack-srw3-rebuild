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
    bool dispatch(bool continuation = false, bool passive = false, bool fixed_join = false) {
        return immutable([&] { return machine.dispatch(view, {continuation}, {passive, fixed_join}); });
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
    bool choose_original() { return immutable([&] { return machine.choose_original(view); }); }
    void select(std::uint32_t original = 0) {
        test_dispatch(); test_site(original);
        check(choose() == Decision::true_arm_once, "one original true-arm permission");
    }
    void select_original(std::uint32_t original = 0) {
        test_dispatch(); test_site(original);
        check(choose_original(), "one authenticated intentional original decision");
        const auto s = machine.status();
        check(s.original_decision && s.branch_consumed && s.call_active &&
              s.phase == Phase::original_selected, "original decision retains call and one-shot");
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
    void original_branch(std::uint32_t original = 0) {
        selected_return(); call(0x80011e56u, 0xf0, 0, 0x800c1a58u);
        check(dispatch(), "F0 intentional original dispatch");
        return_state(original ? 0xf000u : 0x6002u);
        view.operand = original ? 0x80011e64u : 0x80011e57u;
        check(returned(), "F0 original setting-specific return");
        check(machine.status().phase == (original ? Phase::await_join : Phase::passive_animation),
              "original predicate selects exact tracked continuation");
    }
    void passive_call(std::uint32_t value, std::uint32_t depth) {
        call(0x8001845fu, 0x70, 5, 0x800d46d4u, 0x800d5638u);
        view.publication.fill(0x91);
        check(dispatch(false, true), "original animation executes with passive owner");
        return_state(value); view.operand = 0x8001385eu; view.depth = depth;
        view.return_slot = 0x800183ecu; view.publication.fill(0x38);
        check(returned(), "passive native return does not predict animation values or depth");
        check(machine.status().phase == Phase::passive_animation, "passive return cannot claim join");
    }
    void original_join(std::uint32_t original = 0) {
        original_branch(original);
        if (!original) {
            passive_call(0x6002, receipt.base_depth + 2);
            passive_call(0xf000, receipt.base_depth);
            view.publication.fill(0x75);
        }
        call(0x80011e65u, 0x89, 0x0a, 0x800934f4u, 0x80097a58u);
        check(dispatch(false, !original, !original), "fixed original route join reacquired");
        return_state(0x6001); check(returned(), "original route fixed join returns");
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

void original_routes() {
    for (auto route : {InputRoute::player_52, InputRoute::enemy_51}) {
        for (unsigned original : {0u, 0x40u}) {
            Fixture f; f.receipt.route = route;
            if (route == InputRoute::enemy_51) {
                f.receipt.base_depth = 6;
                f.receipt.prefix = {{0x80010101u, 0x80020202u, 0x80030303u,
                                    0x80040404u, 0x80050505u, 0x800173b1u}};
                f.view.prefix = f.receipt.prefix; f.view.depth = f.receipt.base_depth;
                f.receipt.confirmation_return = 0x5002;
                f.receipt.choice_occurrence = 13; f.receipt.choice_return = 0x5001;
            }
            f.select_original(original); f.original_join(original);
            f.continuation(0x6001, f.receipt.base_depth + 1); f.finish();
            const auto completed = f.machine.status();
            check(completed.original_decision && completed.branch_consumed &&
                  completed.commit_occurrence && !completed.call_active,
                  "original-only owner retains exactly one original commit identity");
            // The external owner still must prove outer exit and a new prompt.
            // Machine only accepts their independently confirmed fresh receipt.
            f.receipt.context.battle = f.receipt.context.request = 2;
            f.receipt.confirmation_occurrence = 100;
            if (route == InputRoute::enemy_51) f.receipt.choice_occurrence = 101;
            f.receipt.release_generation = 20;
            f.receipt.press_generation = f.receipt.raw_generation = f.receipt.mapped_generation = 21;
            check(f.machine.begin(f.receipt), "later separately confirmed Square can rearm");
            check(!f.machine.status().original_decision && !f.machine.status().branch_consumed &&
                  !f.machine.status().commit_occurrence, "fresh Square clears original-only decision");
        }
    }
    { Fixture f; f.select_original(); f.original_join(); f.finish();
      f.call(0x80011eefu, 0x89, 5, 0x800934f4u, 0x800957a8u);
      f.rejected(f.dispatch()); check(f.machine.status().original_decision,
                                    "duplicate commit cannot erase original decision"); }
    { Fixture f; f.select_original(); f.rejected(f.choose_original()); }
    { Fixture f; f.select_original(); check(f.choose() == Decision::original,
                                          "original decision cannot become an override"); }
    { Fixture f; f.select(); f.rejected(f.choose_original()); }
    for (unsigned original : {0u, 0x40u}) {
        for (unsigned stage = 0; stage < 4; ++stage) {
            Fixture f; f.test_dispatch(); f.test_site(original);
            if (stage == 0) {
                f.view.publication[5] ^= 1;
                f.rejected(f.choose_original());
                check(!f.machine.status().original_decision, "unverified original decision not recorded");
            } else {
                check(f.choose_original(), "immutable original choice setup");
                if (stage >= 2) f.selected_return();
                if (stage == 1) f.return_state(0x6003);
                if (stage >= 2) f.call(0x80011e56u, 0xf0, 0, 0x800c1a58u);
                if (stage == 3) {
                    check(f.dispatch(), "original F0 mutation setup");
                    f.return_state(original ? 0xf000 : 0x6002);
                    f.view.operand = original ? 0x80011e64u : 0x80011e57u;
                }
                f.view.publication[5] ^= 1;
                f.rejected(stage == 2 ? f.dispatch() : f.returned());
            }
        }
        for (unsigned wrong = 0; wrong < 3; ++wrong) {
            Fixture f; f.select_original(original); f.selected_return();
            f.call(0x80011e56u, 0xf0, 0, 0x800c1a58u);
            check(f.dispatch(), "original F0 exact return setup");
            f.return_state(original ? 0xf000 : 0x6002);
            f.view.operand = original ? 0x80011e64u : 0x80011e57u;
            if (wrong == 0) f.view.v0 = original ? 0x6002 : 0xf000;
            if (wrong == 1) f.view.operand = original ? 0x80011e57u : 0x80011e64u;
            if (wrong == 2) ++f.view.depth;
            f.rejected(f.returned());
        }
    }
}

void passive_animation_guards() {
    { Fixture f; f.select_original(); f.original_branch(); f.rejected(f.returned()); }
    { Fixture f; f.select_original(); f.original_branch();
      f.call(0x8001845fu, 0x70, 5, 0x800d46d4u, 0x800d5638u);
      f.rejected(f.dispatch(true)); } // Shared proof never authenticates animation.
    { Fixture f; f.select_original(); f.original_branch();
      f.call(0x8001845fu, 0x70, 5, 0x800d46d4u, 0x800d5638u);
      check(f.dispatch(false, true), "paired passive dispatch");
      f.rejected(f.dispatch(false, true)); }
    for (unsigned bad = 0; bad < 13; ++bad) {
        Fixture f; f.select_original(); f.original_branch();
        f.call(0x8001845fu, 0x70, 5, 0x800d46d4u, 0x800d5638u);
        check(f.dispatch(false, true), "passive wrong return setup");
        f.return_state(0x6001); f.view.operand = 0x8001385eu;
        switch (bad) {
        case 0: f.view.original_return_verified = false; break;
        case 1: ++f.view.context.epoch; break;
        case 2: ++f.view.context.root_generation; break;
        case 3: ++f.view.context.battle; break;
        case 4: ++f.view.context.request; break;
        case 5: ++f.view.source.generation; break;
        case 6: ++f.view.prefix[0]; break;
        case 7: ++f.view.occurrence; break;
        case 8: f.view.sp += 4; break;
        case 9: ++f.view.saved[4]; break;
        case 10: f.view.depth = 0; break;
        case 11: f.view.depth = 33; break;
        case 12: f.view.operand = 0; break;
        }
        f.rejected(f.returned());
    }
    for (unsigned bad = 0; bad < 15; ++bad) {
        Fixture f; f.select_original(); f.original_branch();
        f.view.publication.fill(0x3b);
        f.call(0x80011e65u, 0x89, 0x0a, 0x800934f4u, 0x80097a58u);
        bool proof = true, fixed = true;
        switch (bad) {
        case 0: ++f.view.operand; break;
        case 1: ++f.view.opcode; break;
        case 2: ++f.view.subcommand; break;
        case 3: f.view.dispatcher ^= 4; f.view.v0 = f.view.dispatcher; break;
        case 4: f.view.subhandler ^= 4; break;
        case 5: ++f.view.depth; break;
        case 6: ++f.view.prefix[0]; break;
        case 7: f.view.authenticated = false; break;
        case 8: ++f.view.context.epoch; break;
        case 9: ++f.view.context.root_generation; break;
        case 10: ++f.view.context.battle; break;
        case 11: ++f.view.source.generation; break;
        case 12: proof = false; break;
        case 13: fixed = false; break;
        case 14: f.view.sp += 4; break;
        }
        f.rejected(f.dispatch(false, proof, fixed));
    }
    { Fixture f; f.select_original(); f.original_branch();
      f.call(0x80011e66u, 0x89, 0x0a, 0x800934f4u, 0x80097a58u);
      check(f.dispatch(false, true), "unclaimed external lookalike is only passive");
      f.return_state(0x6001); check(f.returned(), "lookalike native return");
      check(f.machine.status().phase == Phase::passive_animation, "lookalike cannot reacquire fixed join"); }
    { Fixture f; f.select_original(); f.original_branch();
      f.call(0x80011e65u, 0x89, 0x0a, 0x800934f4u, 0x80097a58u);
      f.view.publication.fill(0xa1);
      check(f.dispatch(false, true, true), "new join-local publication accepted");
      f.return_state(0x6001); f.view.publication[0] ^= 1;
      f.rejected(f.returned()); }
    for (unsigned sub : {4u, 5u}) {
        Fixture f; f.select_original(); f.original_branch();
        f.call(0x80011eefu, 0x89, sub, 0x800934f4u);
        f.rejected(f.dispatch(false, true));
    }
    { Fixture f; f.select_original(); f.original_branch();
      check(f.machine.on_timeline(2), "timeline cancels passive ownership");
      f.call(0x80011e65u, 0x89, 0x0a, 0x800934f4u, 0x80097a58u);
      f.rejected(f.dispatch(false, true, true)); }
    { Fixture f; f.select_original(); f.original_join();
      f.call(0x8001845fu, 0x70, 5, 0x800d46d4u, 0x800d5638u);
      f.rejected(f.dispatch(true, true)); } // Rejoin restores original strict shared guards.
}
} // namespace


// Exercise two complete transactions on the SAME host Machine. Synthetic
// receipt authentication is supplied by this fixture, not proof of game input.
void chained_machine_transactions() {
 auto configure=[](Fixture& f,unsigned kind,unsigned battle) {
  Fixture seed;
  f.receipt=seed.receipt;f.view=seed.view;
  f.receipt.context.battle=f.receipt.context.request=battle;
  const auto floor=1000u*battle;
  f.receipt.prompt_floor=floor;
  f.receipt.release_generation=floor+1;
  f.receipt.press_generation=f.receipt.raw_generation=f.receipt.mapped_generation=floor+2;
  f.receipt.confirmation_occurrence=floor+3;
  if(kind&1u){
   f.receipt.route=InputRoute::enemy_51;f.receipt.base_depth=6;
   f.receipt.prefix={{0x80010101u,0x80020202u,0x80030303u,0x80040404u,0x80050505u,0x800173b1u}};
   f.receipt.confirmation_return=0x5002;
   f.receipt.choice_occurrence=floor+4;f.receipt.choice_return=0x5001;
  }
  f.view.context=f.receipt.context;f.view.prefix=f.receipt.prefix;
  f.view.depth=f.receipt.base_depth;f.next=floor+10;
 };
 auto complete=[](Fixture& f,unsigned kind) {
  if(kind&2u){f.select_original();f.original_join();}
  else {f.select();f.join();}
  f.continuation(0x6001,f.receipt.base_depth+1);f.finish();
  const auto st=f.machine.status();
  check(st.phase==Phase::commit_completed&&st.branch_consumed&&st.commit_occurrence&&!st.call_active,
        "chained transaction original commit completed once");
  check(st.original_decision==bool(kind&2u),"chained decision has no prior route residue");
 };
 for(unsigned first=0;first<4;++first)for(unsigned second=0;second<4;++second){
  // Every pair first completes BOTH transactions. Fault cases use independent
  // Machines so refusal cannot contaminate or be hidden by the positive path.
  for(unsigned fault=0;fault<5;++fault){
   Fixture f;configure(f,first,1);complete(f,first);
   const auto old_receipt=f.receipt;const auto old_return=f.view;
   configure(f,second,2);
   if(fault==1){
    f.begin();check(!f.machine.begin(old_receipt),"old completed receipt rejected after next begin");
    check(f.machine.status().phase==Phase::cancelled,"stale receipt cannot keep next owner active");
   }else if(fault==2){
    f.begin();f.view=old_return;f.rejected(f.returned());
   }else{
    complete(f,second);
    if(fault==3){
     f.call(0x80011eefu,0x89,5,0x800934f4u,0x800957a8u);
     f.rejected(f.dispatch());
    }else if(fault==4){
     check(f.machine.status().phase==Phase::commit_completed&&!f.machine.status().call_active,
           "stale receipt checked after completed owner with no active call");
     check(!f.machine.begin(old_receipt),"old completed battle floor cannot be replayed after next commit");
     check(f.machine.status().phase==Phase::cancelled,"postcompletion stale receipt cancels");
    }else{
     check(f.receipt.context.epoch==1&&old_receipt.context.epoch==1,"two completions remain same synthetic epoch");
    }
   }
  }
 }
}

void withdrawal_dialogue_tests(){
 bool seen[7]{};
 for(unsigned input=0;input<65536;++input){unsigned index=0;bool selected=false;for(unsigned bit:{0x20u,0x40u,0x4u,0x8u,0x1u,0x2u}){if(input&bit){selected=true;break;}++index;} (void)selected;check(index<=6,"source selector bounded");seen[index]=true;}
 for(bool b:seen)check(b,"all seven selector results reachable");
 for(unsigned fault=0;fault<20;++fault){
  Fixture f;f.receipt.route=InputRoute::enemy_51;f.receipt.base_depth=6;f.receipt.prefix={{0x80010101,0x80020202,0x80030303,0x80040404,0x80050505,0x800173b1}};f.view.prefix=f.receipt.prefix;f.view.depth=6;f.receipt.confirmation_return=0x5002;f.receipt.choice_occurrence=13;f.receipt.choice_return=0x5001;
  f.select();f.join();f.call(0x80016519,0x52,0,0x8006b608,0x8006b64c);f.view.depth=10;f.view.return_slot=0x80011e6e;
  ContinuationProof proof{true,DialogueSite::withdrawal_16519};
  switch(fault){case 1:proof.dialogue=DialogueSite::none;break;case 2:proof.verified=false;break;case 3:f.view.operand++;break;case 4:f.view.opcode=0x51;break;case 5:f.view.subcommand=1;break;case 6:f.view.dispatcher=0;break;case 7:f.view.subhandler=0;break;case 8:f.view.depth=9;break;case 9:f.view.return_slot++;break;case 10:proof.dialogue=static_cast<DialogueSite>(99);break;}
  bool ok=f.immutable([&]{return f.machine.dispatch(f.view,proof);});
  if(fault>=1&&fault<=10){check(!ok,"machine forged dialogue proof rejected");continue;}check(ok,"machine exact dialogue accepted");
  f.return_state(0x500f);
  switch(fault){case 11:f.view.v0=0x5001;break;case 12:f.view.v0=0x5011;break;case 13:f.view.v0=0x5004;break;case 14:f.view.v0=0x15003;break;case 15:f.view.operand++;break;case 16:f.view.depth--;break;case 17:f.view.return_slot++;break;case 18:f.view.original_return_verified=false;break;case 19:f.view.context.request++;break;}
  check(f.returned()==(fault==0),"machine dialogue exact return contract");
  if(!fault){for(unsigned v=0x5003;v<=0x500f;v+=2){f.call(0x80016519,0x52,0,0x8006b608,0x8006b64c);check(f.machine.dispatch(f.view,proof),"dialogue repeated wait dispatch");f.return_state(v);check(f.returned(),"dialogue all source return values");}}
 }
}
int main() {
 chained_machine_transactions();
 withdrawal_dialogue_tests();
    success(); bad_input(); owner_rejection(); sequences(); timelines();
    original_routes(); passive_animation_guards();
    std::printf("PASS %u synthetic host assertions; no guest execution\n", checks);
}

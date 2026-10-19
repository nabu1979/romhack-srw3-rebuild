# PS1 original-result publication guard, host-only v1

Status: a private local experimental module and synthetic host tests. It is
unlinked. No game source, runtime, build configuration, hook, guest log, save,
repository, or game execution is changed by this directory. Its existing parent
directory name `public` does not constitute publication or redistribution.

The guard records the PS1 game's already-computed result after one authenticated
89/04 call and qualifies that same publication at the existing D5660 boundary.
It never calculates damage, calls RNG, chooses hit/critical/lethal outcomes,
changes HP/EN, writes registers or RAM, or performs a semantic skip. There are
no SFC formulas or fixed battle-damage constants in this implementation.

## Exact supported contract

1. The existing title owner supplies a confirmed battle context: nonzero
   timeline epoch, battle, request, root generation, and its authenticated
   six-word VM prefix (last word 800173B1). The original input, confirmation,
   choice and route checks remain that owner's responsibility.
2. At the existing VM_DISPATCH notification associated with 80069AEC, after its
   JALR link/delay slot and before transfer, observe the exact original 89/04
   operand 80011E50, opcode target 800934F4, subtable target 8009426C, depth 6,
   GP 8013BCF0, original VM RA 80069AF4, and the captured prefix. Save the host
   dispatch occurrence, SP, S0..S7, and FP. The caller must also identify this
   as the existing confirmed pre-animation calculation route.
3. At the matching existing VM_RETURN notification at 80069AF4, after the
   existing slice check and before its first instruction, require that same
   occurrence, context, operand/opcode/subtable, depth, prefix, GP, SP, RA and
   restored saved registers. The wrapper's saved caller RA at original SP-8
   must still match. Require the independently derived original V0 = 6001 and
   agreement with the notification's return argument. Only then copy both
   eight-byte records at 8013C108 and 8013C110.
4. Initially accept only primary result flags exactly 3 and secondary flags
   exactly 2: both ordinary hits, no natural critical, lethal, effect or unknown
   flags. This is deliberately narrower than the existing visual-only
   secondary 0/2/6 extension. No fixed damage is required; the two damage
   halfwords at record +2/+4 are copied as original output. Bytes +6/+7 are
   treated as opaque. Nothing is inferred from the descriptor flag namespace.
   Miss/no-counter routes, including the current player-route fixture reported
   by the task owner, are intentionally outside this initial profile.
5. Observe the later authenticated 70/05 VM dispatch for operand 8001845F,
   target 800D46D4 and subtable target 800D5638. Require a strictly later host
   occurrence, the same six-word prefix plus 80011E61 at depth 7, the same
   context, GP and native dispatch SP/RA, and byte-identical publications.
6. At the existing ANIMATION_BEGIN notification at 800D5660, after its existing
   slice check and before its first instruction, require that same animation
   occurrence, context, prefix, GP, wrapper SP = original dispatch SP-24,
   RA = 800D4708, saved outer RA = 80069AF4, and identical 16 result bytes.
   The existing title owner must independently authenticate the full animation
   route. Qualification is one-shot; it is an additional condition on the
   existing policy/capability/lease admission, never a replacement for them.

No result receipt exists before the matching original return. Repeated or
out-of-order relevant events, an unknown/changed owner, source loss, result
mutation, a changed context, malformed memory, or an explicit invalidation
close the guard and erase its publication. Reopening the same/older epoch and
battle fails. A newer battle/timeline begins with no publication. Guard objects
cannot be copied or moved, and must not be serialized into a guest save state.

The module has fixed-size state, constant bounded loops, no allocation, no
callbacks into the guest, and const-only register/memory observations. Its
read-only publication accessor returns a host copy, never a writeback plan.

## Return value derived from the original PS1 source

`verify_sources.py` checks the private BOOT and generated-source identities and
the actual original instruction words. It does not patch or execute them.

- BOOT SHA-256:
  `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`
- BOOT bytes at 80011E4F are 89 04; operand therefore is 80011E50.
- Opcode table 8011DC08 + 89*4 = 8011DE2C contains 800934F4.
- That wrapper indexes subcommand table 80122760; entry +4*4 = 80122770 is
  8009426C. JALR at 80093520 gives the calculator caller RA 80093528.
- Calculator 8009426C allocates 7C0 bytes. Its generated function has one
  normal `JR RA`, at 80094C68. The final block assigns V0 at 80094BF4 with
  instruction 24026001, `addiu v0, zero, 0x6001`. There is no later V0 assignment
  in that tail. RA restores at 80094C3C, SP restores at 80094C64, then the
  80094C68 jump has a NOP delay slot.
- Wrapper 80093528 restores the saved outer RA, adds 24 to SP, and returns at
  80093530 with a NOP delay slot. It does not assign V0 anywhere in that tail.
  The original outer VM JALR at 80069AEC supplies RA 80069AF4.
- Calculator setup directly selects primary 8013C110 and secondary 8013C108
  at 8009429C/800942A8. Original helper 8009510C publishes its damage accumulator
  into record +4 at 80095758 and record +2 at 8009575C. We copy the final records
  after the wrapper return, including subsequent normalization, rather than
  reconstructing an intermediate helper result.

The 6001 return value is therefore derived for 89/04 itself. It is not borrowed
from the independent 89/05 HP/EN commit routine.

## Remaining integration requirements and limits

This module is not yet safe to enable merely by connecting existing events.

- `SourceProof` defaults both assertions to false. The current title bridge
  checks native ranges 5499C+254, 69850+16B8, 934F4+44, 957A8+604,
  D46D4+44 and D5638+8C. It does not cover the original result calculator
  9426C+A04 or helper 9510C. Its current `native_ok()` must not be reused as
  `original_result_path=true`. A source/execution-identity audit must establish
  the full result path, including its called calculation/RNG dependencies and
  absence of result-replacing shortcuts; the two named functions alone are
  not a demonstrated complete dependency closure. This directory does not
  implement or certify that runtime proof.
- The existing owner must deliver the authentic logical event sites and
  occurrence IDs, using its actual current `Call`, never reconstruct them from
  whichever RAM values happen to match. It must preserve its reentrancy guard,
  root-generation checks, original confirmation/route transitions and native
  capability checks. Booleans in a synthetic host fixture are not authenticity
  evidence for a running game.
  In the current decoder the intended calculation occurs in `Stage::root`
  after the authenticated 80011DFC join; D5660 requires `Stage::animation`
  after the authenticated 80011E5D root transition. These existing state checks
  must not be replaced with constant `true` route arguments.
- Wire `invalidate()` into the owner's cancellation, unknown/reentrant calls,
  unexpected result calculation, root reset, restore/source-loss paths and
  abandoned requests. Relevant duplicate events are rejected locally; the
  module cannot detect an event that the caller never forwards. On a normal
  restore preserve the guard's anti-replay lifetime and supply a greater epoch.
- Same native SP across the calculation and animation VM dispatches is a
  conservative additional bound. It is plausible for the current VM dispatch
  loop, but has not been runtime-validated here. A mismatch declines skipping;
  it must not be loosened without evidence.
- Exact equality of the 16 result bytes at publication, animation dispatch and
  D5660 is also intentionally conservative. Their stability through the
  intervening original setup has not been demonstrated by guest execution.
  Boundary equality is not a complete write-history trace.
- D5660 qualification does not authorize changing the PC, bypassing guest
  instructions, constructing a result, ending a scope, or committing HP/EN.
  Any semantic fast path needs its own proven eligibility/continuation
  contract. Existing commit-entry and normal-tail logic remain unchanged.
- If the host refuses begin after one-shot qualification, continue original
  execution. This module deliberately does not offer same-battle retry or
  stale-receipt recovery; a future retry design needs an explicit safe contract.

### Minimal variant and optional stronger observations

This implementation uses the existing authenticated VM dispatch/normal-return
pair plus a separate current proof that the original result path executed
unchanged. No new result-calculation entry/tail hook is required by this design.

An optional future stricter variant could additionally witness entry to
8009426C and its restored normal tail at 80094C68, binding their nested native
SP/RA to the same dispatch occurrence. Such observations are a proposed extra
mechanism only. They have not been added, tested against a running game, or
established as necessary. They would not replace source-identity proof.

## Host-only validation

Run from this directory:

```
sh run_tests.sh
PYTHONDONTWRITEBYTECODE=1 python verify_sources.py
```

The script compiles only `result_guard.cpp` and `test_result_guard.cpp` into
ignored `.host-tests/` binaries. No emulator/game/runtime object is linked.
O0, O2, NDEBUG, UBSAN, and ASAN+UBSAN variants exercise:

- exhaustive 16-bit flag-space tests for each side and varied original damage;
- return-only capture, missing/duplicate/out-of-order events, changed return
  value/operand/target/subtable, all restored saved registers, native frame
  bounds, malformed memory and null register/memory observations;
- each result byte changed at both later boundaries, altered epoch/battle/
  request/root, prefix/depth, GP/SP/RA, animation occurrence and source proof;
- cancellation, replay, newer timeline/battle reset and counter wrap refusal;
- exact CPU and full RAM equality around every observed guard call.

Python tests verify source pins, derive the normal return, reject in-memory
mutations of key BOOT instructions/tables and generated tails, and check the
new module has no runtime/guest-writing/logging dependencies. They run under
normal Python and `python -O`; no correctness check relies on `assert`.

These are source checks and synthetic host tests only. They establish neither
game compatibility, successful skip/commit behavior, nor a performance gain.

## Rights and scope

No new license grant is made here. Existing license files are untouched. The
guard/tests are newly authored and contain no copied original game function
bodies or assets. Private source inputs remain in their existing locations and
are read solely for local evidence checks; this work does not grant any rights
to distribute them.

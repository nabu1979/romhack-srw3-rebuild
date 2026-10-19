# PS1 native Square input owner, v1

New, independent host-only candidate. No new license grant. This directory does
not alter the existing visual/wait decoder, generated guest source, saved game,
runtime, or repository remote. It does not start an output scope, shorten a
wait, run a result calculation, inspect result flags, or authorize a branch.

The only action permissions are the two `allow_*` booleans. A true result permits
one local Circle-bit OR at its documented original source boundary. All original
instructions, stores, transfers, input publications, and result work still run.
An independent downstream owner must authorize the original no-animation arm.

## Runtime binding

`native_input.h` is the complete API. Use one noncopyable `Adapter` per session,
on the serialized emulation thread. Views contain borrowed const GPR/RAM data;
they are not retained. Hook IDs are logical source sites, not `CPUState.pc`.

- Feed every original VM dispatch at 80069AEC and return at 80069AF4, including
  both generated VM aliases. Preserve one actual dispatch occurrence across its
  return and callbacks. Do not create a new occurrence for a CPS continuation.
- Feed the existing six-event input parser's completed P1 publication through
  `publish(Packet)`, including invalid packets. `owner_checked` certifies the
  original begin/frame, port, pointer, header, valid branch, word and completed
  publication sequence. `native_decode` certifies the executing original source.
  Status, ID and raw word must come from the completed original operations, not
  later reads of the controller buffer. A zero RAM bank is not a release proof.
- At normal P1 start call `begin_packet()`: the old banks become unavailable but
  the previous eligible release arm survives. On decoder/packet sequence failure
  use `invalidate_packet()` (or full `invalidate()` for lost ownership). Invalid
  publications and intervening non-Square inputs disarm even if no confirmation
  callback happens between publications. Generations must advance once per P1
  publication. Replays and missing-publication gaps cannot preserve an arm.
- All `SourceProof` fields default false. The binding must establish native input,
  VM, both relevant handlers and fixed scripts/tables, plus notification delivery
  in the selected execution mode. In particular the old bridge's 69850..6AF08
  interval does not cover the player handler; include 6B608..6B7D8. Reject precise
  slices or any other mode that can bypass required native notifications. Source
  and script guards are not established by matching snapshot RAM alone.
- Root changes and restores are separate: supply increasing root generation
  within the timeline and an increasing epoch on restore/session replacement.
  `reset()` on an unchanged identity invalidates without unlocking a consumed
  battle. Stale identities never roll the owner backward; zero/MAX disable it.
- Forward source loss, reentry, cancellation and unknown owner changes through
  `invalidate()`. Once a local OR was authorized, cancellation does not unlock.

## Exact input profiles

Enemy: operand 80011D56, opcode51/sub1/mode0, menu11/row0/semantic0,
depth6 and captured six-word prefix ending 800173B1. Dispatch target is
8006A5CC, subtable target 8006A72C. `enemy_enter` observes 8006A72C with wrapper
SP = dispatch SP - 24, RA8006A600 and saved outer RA80069AF4. `allow_enemy51`
observes the original completed OR at 8006A7A8: SP = dispatch SP - 64,
saved inner RA8006A600, live S3 = published mapped edge, S0 = S3 | original
synthetic, V0 = that original synthetic. Only synthetic zero is eligible.
After true, the same call must return5002, then original51/02 at operand11D5F
must return5001 at the same prefix/menu. No earlier token is confirmed.

Player: operand 80011DCB, opcode52/sub0/mode0/group10, menu10/row0/semantic0,
depth1 with prefix[0]=80011375; other prefix words are canonical zero. Dispatch
target8006B608, subtable target8006B64C. `allow_player52` belongs immediately
after the existing cost8 slice check at block8006B6B4, before its first original
instruction. The original mapped-held load at8006B6B0 has completed. Require
SP=dispatch SP-24, RA8006B63C, saved outer RA80069AF4, A1=0 and A0=published
mapped held. A true decision permits `A0 |= 0x20`. This handler does not read the
game synthetic field, and V0 must not be supplied as the enemy synthetic value.
Only the same call's original5003 return confirms the player token.

Player polling is a different VM lifecycle from enemy polling:

- Original5007 selects the signed branch at11DD2 back to11DC7.
- Only opcode0A at operand11DC8, count1, handler80069FE4, unchanged depth/prefix
  and prompt/menu can preserve the prompt floor and release arm.
- Original wait return0 keeps that wait state; D002 permits the next exact52
  dispatch. No timer, return value, or wait execution is changed by this owner.
- Circle5003 selects relative branch11DCE+002D = 11DFB, the common join; Cross
  selects11DD0+0004 = 11DD4. Neither ordinary Circle nor Cross creates a token.

Both profiles require a completed, eligible release newer than prompt entry,
then a newer raw/mapped Square-only fresh edge. Current six banks must match the
captured publication, and the complete live mapping table must remain identity.
Repeat, chord, stale publication, pending decode, bad digital packet, synthetic
enemy input, changed source, wrong frame, and changed VM ownership refuse the
local OR. Polling the same unchanged publication does not rearm or consume it.

## Downstream receipt and rearm

`confirmed()` exposes a const token only after the above original returns. It
contains the actual prompt/release/press generations, native active-low words
(FFFF release, 7FFF Square-only), confirmation/choice occurrences and returns,
profile/depth/prefix, and validated evidence flags. No snapshot result bytes or
fixed primary/secondary result allowlist participate in input authentication.
The independent branch owner must establish its own native result and branch
proof; this token alone is not that permission.

Call `finish(token, proof)` only after the authenticated same battle's full
original completion, including post-commit cleanup, outer return and map/menu
readiness. Commit89/05 alone is insufficient. The exact token must match, and
both completion assertions default false. Initial binding may leave the battle
locked when that outer completion proof has not yet been established.

Static continuation evidence explains the distinction: 08 at11F50 calls69F18,
which decrements depth, restores operand from the popped VM stack entry, and
returnsF000. This pops the shared cleanup return11E8A (player2→1, enemy7→6).
11E8A begins89/0D, followed by additional original calls at11E8C and11E8F;
it is not a map-ready boundary. The outer player return11375 is opcode12,
handler6A23C, while enemy return173B1 is82/01. A common map-ready test has not
been proven here; neither saved map screenshots nor commit return replace it.

## Validation

Run `sh run_tests.sh` for pure synthetic CPU/RAM tests, with no emulator/runtime
or generated guest object linked. O0, O2, NDEBUG, UBSAN and ASAN+UBSAN each pass
1253 checks. LeakSanitizer is explicitly disabled because this execution
environment's ptrace prevents it from starting; address/undefined-behavior
instrumentation remains enabled. No game/runtime acceptance is claimed.

Tests cover both positive input routes and original return receipts, player wait
continuation, packet/freshness failures, wrong source/frame/menu/prefix/mapping,
replay/reentry, ordinary Circle/Cross, restore/root changes, consumed lock, and
explicit completion. Each adapter callback is checked for unchanged CPU/RAM.

Source evidence: the current private wait-recovery-v1-host-validation-02 game
shards122/123 and existing recipe-v6 decoder/input provenance; the preserved
normal-play player slot06 SHA256
`dac426746dd75505e2ac981c865fb11ca563b8bbab7a1e489bf18e3ddcac355d` supplies
prompt script/table values only. Its snapshot PC/SP are not callback values.

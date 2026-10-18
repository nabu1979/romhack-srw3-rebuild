# Ordinary attack selection candidate, revision 2

Private prototype additions; no new license grant. Existing dependencies retain
only their existing notices. `native_ready=false`; this is a pending provenance
candidate with no consume, battle admission, damage, publication or RNG API.
The frozen stage-1 directory is unchanged.

## Implemented finite route

The noncopyable Recognizer borrows the sole production Lifetime. Source input is
the authenticated original BOOT, not a PST or fixed encounter receipt. Its 199
source-derived nodes continue the stage-1 cursor selection and first-menu Attack
through the ordinary context/class-zero weapon menu, original target cursor,
MAP_EFF main call/return, original response selection and the original battle
confirmation operand 11DCB. The endpoint is `battle_confirmation_pending`; a
further command revokes the candidate. It cannot authorize an actual battle.

Each functional VM before/after pair uses 80069AD4/80069AF4, source identity,
full live VM call stack and CPU stack pointer, exact original raw-return/operand
semantics, actor records and occupancy checks. The original actor and coordinates
remain owned while the selected slot temporarily changes to the target and back.
Weapon identity comes from the original mapped halfword writer 89/02, including
page, dimensions and mapped row; a visible menu index is insufficient. Primary
mount, target slot and target record become bound only at their actual writers.
The original 89/03 return is retained. This finite candidate accepts only the
observed no-counter representation FB/action1 and non-player target-role routes;
other responses revoke it. PS1's manual counter-selection behavior is unchanged.

MAP_EFF is read from the existing disc only into test memory and pipe input. No
extracted resource is stored. Runtime authentication starts after the actual
81/1B/00 load and ends at the exact 333 main return. The later display constructor
may reuse 801C0000. Tests deliberately overwrite the old resource after that
return and still reach the pending endpoint. Effect queue count/actor/type,
cache nonaliasing and the special terminal return-stack push are checked.
Original renderer tasks, waits, input and returns are never replaced or advanced
by this code. A nonreturning wait grants nothing and stays pending.

## Failure and scope

Errors preserve the complete View and caller Receipt and require fail-stop.
Supported cancellation, unknown paths, changed actors or changed Lifetime
lineage revoke the candidate. The host must invalidate before card operations,
campaign replacement, movement, reset or restore. Neither success nor rejection
writes guest RAM or changes Session RNG/publications/completed battle counts.

This is a deliberately finite experimental admission precursor. It does not
make movement or other lawful game actions illegal, and unsupported paths cannot
be called SFC-resolved through silent PS1 fallback. Current battle/restore
rejection remains required in the pending native probe.

The root geometry is conservative and the tests use synthetic addresses. Source
ranges are authenticated, but this is not a general dynamic-memory proof of all
original callees. In particular, nested display parameter-ring/pointer bounds,
compressed-glyph output and renderer storage need their own domain closure before
an unconditional battle-ownership claim. Existing original GPU behavior remains
a shared assumption. No new whole-renderer termination proof is required merely
to preserve a pending candidate across actual original calls and returns.

## Verification

Run `sh public/sfc-normal-attack-token-v2/run_tests.sh` from the repository root.
Original BOOT, SFC ROM and disc are read-only. Only synthetic temporary reserve
roots under this directory's `.build` are created; injected entropy is test-only.

- 19479 host checks at O0, O2/NDEBUG and ASan+UBSan.
- 2052 source/pin/graph checks and frozen 1377 response-source checks before/after.
- Full pending path, input/wait repeats, cancellation, mapped-mount changes,
  constructor/source mutations, target changes, queue/count/cache alias failures,
  resource mutation, exact resource release, special call-stack corruption,
  unsupported responses, card lineage and full-ring equality are exercised.
- No guest CPU, game process, source card/save data, resource extraction, real
  user seed or external publication is used by these tests.

Native integration and ordinary-menu execution are separate next steps. A native
pending success would establish only the exercised route and these guards, not
all normal battles or campaign coverage.

## Revision 2 source correction

The first native probe reached two authentic cursor selections but stopped with
`action-dispatch/result` before weapon-pending. Its fixed failure category does
not identify a guest PC. Static reinspection, not new guest tracing, found:

- 91/01 and 82/01 increment the operand once and return 6001. Revision 1 expected
  no increment and 6002, giving the same next address but the wrong handler contract.
- 81/09 returns 6003, 81/1D returns D002, and 7B/01 returns D001.
- The three selected 7C/00 script arguments select D007. Its alternative 6007 is
  rejected here, even though it gives the same next address. The D dispatcher
  yields whereas 6 immediately dispatches; the runtime does not replace either.
- BF/0A remains 6002. Its DFFF instruction is a sign-extended flag-clear mask,
  not a busy return. An injected DFFF is rejected.

The constant-return audit binds final original return instructions for every
constant command family in the 199-node route, including generated-function split
continuations. Dynamic call/branch/menu/input/effect families retain their separate
source contracts. This does not prove termination or all side effects of callees.
The current-RAM subtable guard now covers 801224EC..80122CEC, including 81/88/89/BF.

91/01/00 also conditionally ORs 02000000 into the hover actor's first word.
Revision 2 tracks this exact original mutation only at that handler return:
hover must be FF or the currently owned root; full flag word must clear exactly
bit 1, hover must remain unchanged, and the full actor record must equal the
previous record with only the prescribed OR applied. Other hover actors revoke.
Other record changes remain checked. This does not infer the bit's game meaning,
ignore it generally, or grant a battle capability. Tests cover an already-set
bit, unrelated changed bits, non-owned hover and wrong flag results.

Frozen revisions and run001 remain unchanged. Source comparisons currently cover
208548 BOOT bytes at each active before/after pair, plus resource authentication
while owned. Correctness comes first; actual cost has not been isolated from
concurrent native work.

# Ordinary first-menu action ownership: bounded source plan

2026-10-18. Newly authored private prototype design; no new license grant.
This directory contains static source checks and a proposed functional contract.
It contains no original game file, captured guest values, card contents, save
payload or runtime diagnostic. No runtime hook or admission guard is changed.

## Result and exact scope

The cursor selection, first-menu setup, menu selection and call into the attack
routine can be connected without a PST identity. The smallest closed script
route found here requires all four context probes in helper 80016F85 to return
their no-target result. The other result executes a data-dependent script call;
it cannot be silently treated as a display-only helper.

This is an implementation-domain restriction on an experimental ownership proof.
It does not make adjacent units, movement, cancelled movement, or any other
ordinary legal operation illegal under SFC rules. Unsupported routes lose the
candidate. A subsequent unsupported battle must not fall through to PS1 and
be reported as SFC-owned.

The result is a proposed **action-origin capability at attack entry 80011BA5**.
It is not yet a battle admission capability. The remaining, finite work from
that entry through weapon/target/confirmation selection is specified below.
Existing fixed actor, caller, current-resource, role and source qualifications
are not weakened by this plan.

## Closed source control flow

All addresses below are original virtual addresses; shortened script addresses
retain the 80000000 prefix. Every relative offset is based at its own field.

1. At 10D9E, command 82/03/00 writes the map-cursor actor to 8013C13C.
   Its handler returns 6002, advancing to 10DA1. This is an actor selection,
   not a claim about a particular physical button or player eligibility.
2. 90/03 at 10DA1 builds the selected working context and returns 6001.
   85/01 at 10DA3 must return 5003. Its operand plus 3 selects field 10DA7,
   whose signed offset reaches 11155. Other 85/01 results are different paths.
3. 92/01/01 at 11155 and 92/08/01 at 11158 advance to 85/02 at 1115B.
   That command must return 5001, selecting field 1115D and reaching 1119C.
4. 1119C, 1119F, 111A2 and 111A5 execute their exact source commands.
   Call32 at 111A8 pushes 111AD and enters 16F85. After its return, call16
   at 111AD pushes 111B0 and enters menu helper 117C3.
5. The menu helper has a finite input loop. 51/01 at 117E0 returns 5002
   for the confirm edge to 117E9, 5004 for the cancel edge to 117F2, or 5006
   for the input-processing edge to 117FE. The last edge's 52 command and
   sound/jump branch return to 117DD. The successful return is 08 at 117F1;
   the cancel return is 08 at 117FD after logical zero is explicitly written.
6. 51/03 at 117EF translates the selected menu entry through the menu mapping
   table and stores its value plus one at 8013C0FD. Therefore the accepted
   logical value 2 is not inferred from a screen row or raw cursor index.
   At 111B0, primary 12 returns 5004 and selects field 111B5, reaching 1136A.
7. 1136A hides the menu, 1136D performs 82/01/01, and 11370 writes logical
   zero. Call16 at 11372 pushes 11375 and enters 11BA5. The 82/01 handler
   changes cursor visibility; it is not the selected-actor writer 82/03.

The VM return dispatcher confirms that 500x means an offset in **bytes** to
a signed relative-16 field. 600x adds its low bits to the handler's current
operand pointer. Some handlers update that pointer themselves. A future core
must check both the post-handler pointer and raw result, then the next matching
pre-dispatch frame. Applying one universal `semantic index * 2` formula to all
handlers is incorrect.

The menu's 89/00 and 89/01 dispatch to 80093538 and 80093A9C. Actual 89/04
dispatches to 8009426C. A blanket rule rejecting every 89 command would reject
the proved setup; allowing every 89 command would erase the battle boundary.

## Context helper: the non-opaque branch

16F85 performs EB/04/02, then four EB/04/00 probes at 16F88, 16F96, 16FA4
and 16FB2. The verified EB handler's no-target path returns 600D. Because the
operand is one byte after each opcode, this skips exactly to the next probe,
or to the final 08 at **16FC0**. The helper's end-exclusive address is 16FC1.
EB/04/02 returns 6002 and clears its four result slots.

The other EB/04/00 result is 6003. It proceeds through E8/FF09 and E8/FFFB,
then EB/04/01. FF09 incorporates a working-unit field into its resource key.
FFFB pushes a VM return address and changes the script pointer to the scratch
record's **offset 0** at 80156488, returning F000. It is not the separate
FFF8 callback at scratch offset 8. No callback target is invented here.

The finite first version accepts only the four ordered 600D results and the
exact final pop back to 111AD. A 6003 result discards the candidate before the
next E8 instruction. Supporting that branch later requires authenticating the
resolved script and its actor/movement effects, including nested calls and
returns. Merely seeing the expected return address later is insufficient.

## Proposed host-owned capability and lifecycle

Use a separate, non-copyable action recognizer borrowing the existing single
production Host/Lifetime. It has no seed, ring-write, Session construction or
restore API. Candidate creation and invalidation consume no RNG.

- Source/backend validation and the paired VM frame checks precede candidate
  creation. Reuse the existing functional before-69AD4 / after-69AF4 seam,
  preserving both overlapping generated-function insertions and original
  stores, delay slots, CPS returns and deferred flushes. No observer is added.
- At the **after** return of exact 82/03/00, capture a fresh host serial, boot
  generation, progress generation, immutable source identity, selected actor,
  validated metadata root and that actor's original coordinates. Record origin
  from `metadata_root + actor * 16`, bytes 0 and 1. The shift-by-4 is proved
  by the original movement producer. Do not use shared 8013BFA4/BFA5 or an old
  fixture position. Bound the map/record read before dereferencing it; require
  a non-sentinel actor and coherent cursor/map-cell/record identity.
- Capture the caller stack prefix with strict RAM bounds and depth capacity.
  The existing rifle owner ultimately requires a root prefix of depth zero
  before the 11375 call; accepting an arbitrary prefix here does not authorize
  that owner. The first executable version should require that known prefix.
  Track each exact helper push/pop, not just the most recent return value.
- Recheck actor index, metadata root, identity fields, original coordinates,
  source, boot/progress generation and card/battle exclusion on every paired
  notification. Context builders may change working buffers and bookkeeping;
  do not claim complete RAM invariance. Validate those buffers' disjoint
  geometry rather than assuming an arbitrary root cannot alias actor data.
- Only the ordered branch decisions above advance the recognizer. Menu input
  loops preserve it only within the exact helper/caller stack. Confirm must
  pass through the logical-result writer; logical 2 then selects the attack
  edge. Other menu choices, including a jump back to 1119C, invalidate it.
- Cancellation, a new actor selection, any movement path, scenario replacement,
  reset/restore attempt, ordinary card operation, unknown command/call/return,
  unexpected reentry, changed identity/coordinates or exhausted serial discard
  the candidate. Another current actor or repeated entry cannot reuse it.
- A legitimate unsupported UI route is a discard event, not permission to run
  unsupported battle arithmetic. Structural/source/backend errors are fail-stop.
  After an original handler has executed, a failed check cannot promise guest
  rollback. It can preserve host ring/capability state and stop before the next
  owned effect. Do not label post-effect rejection guest-atomic.
- A card begin discards any idle action candidate before the original Save/load
  effects. Load application clears all action caches before the existing exact
  cache acknowledgement; completion releases the card lease normally. Save's
  bookkeeping also discards the candidate. Neither operation reseeds or draws.
  A later ordinary map selection creates a new capability in the then-current
  progress generation. No token is serialized into SYS or a sidecar.

At 11BA5 the capability becomes `attack_selection_pending`, with its immutable
origin and root actor. A prospective profile adapter may consume it once only
after the still-unclosed attack-selection chain and all unchanged live profile
guards pass. A source address or caller-supplied Boolean is not a substitute.

## Exact remaining work; no new game rule

1. Implement/test the recognizer's finite graph, bounded reads, paired frames,
   stack operations, legitimate discard versus structural failure and stale
   generation rejection. Verify all commands' post-pointer/raw-result behavior,
   especially input yields, against source before permitting them. The current
   verifier establishes branch geometry and key results, not that full core.
2. Finish the native closure/geometry contract for the selected context builders
   90/03, 92/01/01, 92/08/01, menu construction and their temporary output roots.
   The observed original metadata identity is sufficient to identify a candidate;
   a complete no-transient-mutation proof is not asserted just from equality at
   two endpoints. Source pinning alone does not prove handler semantics.
3. Close **11BA5 to confirmation and 89/04**. Its target/weapon-selection scripts
   themselves use 82/03/01, 82/03/02 and 88 subcommands. These may select a target
   or control a targeting cursor; a blanket all-82/all-88 rule is wrong. Preserve
   the root actor in host state while proving the allowed temporary-selection
   writers, successful selection, cancellation and restoration. The existing
   fixture receipt only covers the later 52 confirmation at operand 11DCB and
   its path into 89/04 at operand 11E50. It cannot fill the earlier gap.
4. Keep SFC role/status continuity distinct. Stationary action ownership does
   not establish initial friendly/enemy role, neutral effects, supported caller,
   weapon legality, nonlethal result or campaign-wide encounter mapping. New
   ordinary-play qualification must retain or independently replace each of
   those facts. Never translate an arbitrary PS1 word into SFC status.
5. Compose a new Host target only after those facts exist. The frozen production
   card target deliberately rejects all actual battle ownership and asserts
   zero publications. A token recognizer alone does not remove those guards.

Movement followed by return to the same square remains outside this first
recognizer's path. That is not a historical-movement prohibition in the SFC
model: the separately authenticated SFC filter compares packed current/original
coordinates and then its source weapon conditions. The broader movement model
must eventually preserve that source behavior.

## Validation and handoff

Run `python3 -B public/sfc-normal-firstmenu-action-plan/verify_sources.py`.
The same read-only checks run under `python3 -O`; no Python `assert` supplies
source validation. `source-pins.json` holds complete source/dependency hashes
and named source spans. No state/card input or guest execution is required.
This directory does not contain an enabled token implementation or claim a
native ordinary-play battle result.

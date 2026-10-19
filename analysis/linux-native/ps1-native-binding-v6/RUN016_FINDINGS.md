# Run016 bounded original shared continuation

## Observed progress and failure

The retained run016 audit reports input_accept=1, confirmed=1, calculation=1 and
branch_accept=1. Before original commit completion, source rejection rose from
9 to 10 and the first token failure was source_dynamic_script, with sequence
rejection still zero. v3 therefore passed the earlier finite E7 return, original
calculation and selected branch, then rejected external shared-script provenance.
No first-failure guest address was logged; the precise notification is not claimed.

## Original common path

Original BOOT script 11E61/05 pushes return11E64 from the animation-side cleanup
call. The no-animation F0 arm also joins at11E64. Both execute 89/0A there, then
0A/01 at11E66, followed by the same 06 at11E69 (operand11E6A). The 06 pushes
11E6E and transfers to17026. This is original common processing after both paths.

The fixed callee is:

- 17026 EE/17, operand17027, normal6001.
- 17028 E8/FF0C, operand17029, normal6002. It prepares [80156488].
- 1702B E8/FFF6, operand1702C. The same native push path as FFF5 pushes
  1702E and transfers to the captured pointer, returning F000.
- The external scenario executes normally. Its E7/03 pops and clears the E8
  frame, publishes its own operand at80156488 and restores1702E, returning F000.
- 1702E EE/18, operand1702F, normal6001.
- 17030 11/00, operand17031, normal6001.
- 17032 08, operand17033, restores11E6E and the base depth, returning F000.

The retained fixture resolves FF0C to801928CB. Its script has an E7/03 at80193161
(operand80193162). This target is evidence for the fixture, not a new arbitrary
RAM allowlist or a claim that the external script bytes are pinned.

Original opcode dispatchers are06=80069E40, E8=800C02A8, E7=800C1F00,
EE=800BE3E8, 11=8006A21C, 08=80069F18. Original EE table80122BC4 has
[80122C20]=800BFAE8 for17 and [80122C24]=800BFB00 for18. v4 adds only this
8-byte table pin; E7's separate entry and all existing native/code pins remain.
Evidence is original BOOT plus generated shards122/151, including E8 atC04A8,
FF-selector publication atC062C, E7/03 atC21A4, EE17/18 atBFAE8/BFB00.

## Exact ownership boundary

A host-only stage machine starts only at the pinned11E6A/06 dispatch after a
normal original89/0A join. It validates the paired native return to17026 with
return slot11E6E, then the exact fixed EE17/FF0C/FFF6 sequence. The E8 normal
return must add slot1702E at base+1 and enter the captured dynamic pointer.

Only that active shared scope can accept external live provenance. The two
lower scope slots and original battle prefix remain equal, depth cannot cross
the scope boundary, all native dispatch/return pairs retain SP/RA/callee-saved
ownership, and fixed code/table/anchor proofs remain required. Nested ordinary
05/06/07/08 calls retain normal push/pop checks. Unknown stack effects and new
interactive/animation/calculation/commit entries reject. No second E8 variant
or arbitrary external post-join call is admitted.

E7/03 must consume the owned top E8 frame and regain pinned1702E. Fixed EE18,
11/00 and08 must complete with their original return values and regain pinned
11E6E at base depth. Original89/05 is now additionally gated on that completed
scope. It still requires original native entry/tail/VM return and exact cleanup
frame11E8A. The input-v2 outer-exit/fresh-next-prompt rearm contract is unchanged.

Marker/stage consumption occurs only after both binding and branch-machine
return checks. This matters for E7 while the branch machine is already active.
Cancellation, root/epoch change and battle exit clear the entire host scope.

## Result/publication contract, without a new invariant

The existing pure branch machine requires opaque result16[8013C108..117]
equality from original calculation through D0, F0 and the89/0A normal join.
It does NOT require this publication to remain immutable during ordinary shared
continuation or commit. v4 does not relax or replace an existing commit-value
comparison: no such value comparison existed at that stage.

EE17/18 save/restore byte8013C13C via8013C13D, outside result16. E8 and E7/03
also do not write result16. The external scenario includes result-dependent
branches and ordinary dialogue/state operations. Its whole effect is not newly
claimed to preserve result16, target state, resources, or all future RNG bits.
Instead all original shared instructions execute unchanged before the original
commit. No host code writes or invents any result, HP, EN, ammo or target value.
Existing publication equality through join, native result/commit ownership and
fixed-boundary reacquisition remain in force. Runtime outcome comparisons remain
necessary; host tests establish owner behavior, not gameplay equivalence.

## Implementation and tests

Only the new binding-v4 package changes. Generated hooks, C ABI, source fact
schema, input-v2 and no-animation-v1 are unchanged. External script provenance
is never relabelled pinned. ContinuationProof verifies the bounded original
native execution/stack ownership; it does not certify unknown external asset
bytes. The only action override remains the prior one-shot D0 predicate choice.

Synthetic tests cover the entire shared route followed by original commit/outer
exit, and reject external entry without the fixed opening, missing scope at
commit, wrong selector/frame slots, table loss, new calc/interactive entries and
bad return operand. A synthetic publication change after the join remains
accepted, matching the existing pure shared-continuation contract, not asserting
that a particular guest script must produce such a change.

Enemy slot07 opaque outer-prefix support remains deferred. No game execution,
new guest-value logging, added notification site, or GitHub write was performed.

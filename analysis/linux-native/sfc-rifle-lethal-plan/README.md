# Rifle enemy-lethal implementation plan

2026-10-18. Read-only source review. No guard changes, new seed, game execution,
guest observation, save/card reads or writes, or old-observer restart. This
folder contains authored planning and source hashes only. No new license grant.

## Why the present rejection is necessary

`gundam_rifle_owner.cpp:84-87` rejects computed lethality, capped lethal damage,
and kill result bits before committing its local candidate. Owner/token/live RNG
remain unchanged. This matches its explicitly nonlethal policy; it is not an
SFC probability adjustment or permission to reroll/fall back to PS1.

Its downstream contract is also nonlethal: `commit_finish:145-156` assumes the
ordinary hit-morale update, and `cleanup:158-174` requires both actors alive with
no retirement. `runtime_reader.cpp:64-86,230-246` independently requires live IDs,
positive HP and an empty removal set. Enabling kill at admission alone would
contradict these later checks. Dropping those checks wholesale would lose causal
ownership and permit an unsupported death path.

## Established pieces and bounded gaps

### 1. Caller, packets and RNG

Established:
- The exact player-first caller has calculation depth1, nested commit/removal
  depth2, inner return depth1, and outer return depth0. It returns through
  11E8B then 11376. Preserve frame/RA/VM prefix, actor/source/receipt and all
  current eligibility guards. These are not the old enemy-first depths6/7 or
  outer return173B2.
- Existing source/core/final/packet code can calculate a primary lethal result:
  damage is capped to receiver current HP and the PS1 result carries hit/kill.
  Descriptor flags are a different namespace; never copy result flags to them.
- This rifle response is source-qualified0400 with PS1 secondary FB. It has
  **one SFC resolution**, E0/B0/P0/E1/producer-return, no B1/P1 or counter draws.
  The original pair loop/FB skip and secondary-zero seal remain necessary.
  The old two-weapon lethal model calculates both packets even after first
  kill; that rule must not be imported into this no-counter profile.
- Original post-loop first-kill normalization clears only secondary result
  kill8. An already-zero secondary stays zero. Original primary +2/+4 stores
  and producer return must remain untouched.

Gap: add an explicitly versioned outcome policy and tests that seal lethal
consistency, original producer records, display-consumption expectations and
exactly-once P0 publication. Keep local prepare/commit, full-ring comparison,
and existing admission rejection atomicity. After publication, a failure must
remain a fail-stop active transaction; it cannot roll back already-run guest
writers or release the shared Lifetime lease.

### 2. HP, death marking and cleanup

Established:
- Original957A8 checks outgoing kill8 and calls95DAC, which writes receiver HP0;
  it bypasses normal subtraction. The dead actor's later attack/ammo branch
  is skipped. For the rifle/FB pair the intended immediate endpoint is player
  HP unchanged, enemy HP0.
- HP0 is not completed death removal. Original85/0B tests both participants;
  the enemy-side check after11EFE can call common death script121F4 through
  11F04. Death map-flag writers are in89/06 handler961A0, not95DAC.
- Original90/07 scan8C2D8 removes occupied enemy-faction death-marked units,
  clears their slot/robot/pilot identities, then returns. Original inner and
  outer VM pops still matter; a95DA4 return alone does not complete cleanup.
- Prior enemy-counterkill trial code provides a useful typed removal witness:
  retained roots/addresses, exactly one eligible dead enemy before scan, exact
  tombstone after the original scan, and token-bound ordered returns. Its native
  result is for the opposite Dra-C-to-GM two-weapon profile, not rifle first kill.

Gaps:
- New rifle disposition must mean **side1 enemy removed / side0 player alive**.
  Old `first_kill` denotes an allied death in that old profile. Do not re-use its
  side0 enemy assumptions or relax its excluded allied-death case.
- Retain pre-death identities, then permit only source-proven stage-specific
  death flag/HP/tombstone transitions. Rework `actor_keys`, `raw`, graph checks,
  `cleanup_context`, scan/pop/decode receipts accordingly; do not treat zero IDs
  as a wildcard or re-derive a retired actor from a mutable selected slot.
- Bind the rifle's primary-kill presentation/death-script path to the existing
  player-selected action-header receipts and depth2-to1-to0 cleanup. Preserve
  the survivor's post-action update. Prove the target death marking, singleton
  removal set and absence of unexpected nested battle entry; unresolved nested
  paths must keep the lease pending or stop, never synthesize success.
- Existing outer11376 decode is a causal script boundary, not proof of completed
  map rendering/input. Later native acceptance must include normal UI return.

### 3. Shot and EN consumption

Established source contract (`rifle-resource.md:24-107`):
- The surviving player's original selected-ammo call occurs once on miss, hit
  or primary kill; FB makes no selected-weapon resource call. No host decrement,
  refund, refill, re-entered builder or duplicated commit is allowed.
- Dead/FB actors still reach common descriptor EN stores. All four descriptors'
  supported zero-cost/special fields and raw EN endpoints must remain checked;
  zero base weapon EN alone is insufficient.
- Relevant builders' actor-refill path is excluded, including the kill helper's
  temporary actor form. Bound current cells, roots and selected mount literally.

Gap: implement/test the lethal immediate endpoint and duplicate-commit rejection.
Reprove any retained full-resource-row equality over the kill helper; do not
extend it through death removal or map recovery. Do not widen HP/EN/actor/action
eligibility merely to reach a lethal demonstration.

### 4. Kill count, morale, EXP and money

Direct inspection of original generated95DAC confirms HP-zero, acting-pilot kill
count and morale writes, including other occupied actors. Its direct calls are
B627C,7CEA4,697BC. It is not established as the EXP or money writer.

Required finite contracts:
- Identify the killer/recipient pilot set, kill-counter width/cap/overflow, and
  combined kill-helper plus normal-tail morale effects, with exact commit-time
  expectations. The present two-pilot ordinary-hit formula is insufficient.
- Locate EXP, level-up and money writers and their actual caller/return timing;
  bind recipients, eligibility, amount/caps and once-only execution. These are
  unlocated by this bounded review, not presumed absent or handled by95DAC.
- Current rifle Mutable and old trial endpoint checks do not verify these
  rewards. Allowing post-commit pilot changes is not a reward proof.
- Retaining original PS1 reward writers can be an explicitly limited native
  connection stage. SFC-equivalent rewards require a separate source comparison;
  prior enemy-counterkill completion does not establish that equivalence.

### 5. Native coverage and shared Lifetime

The current bridge **already** includes957A8/09F8, covering95DAC completely;
its conservative base ranges include the direct helper dependencies. Re-adding
that range is not the missing fix. Audit actual death/presentation/reward paths,
especially961A0 and loaded script continuations, for pinned native/interpreted
ownership. Range coverage alone does not prove correct outcomes or cleanup.

The existing shared adapter publishes RNG once at P0 and releases its battle
lease only when the reader reaches terminal. A new profile must retain this
rule, invalidate retired-actor caches/receipt, and reject stale/reused authority.
It must not import the old trial's two-battle limit or mixed PS1-reference policy.
Ordinary card operations remain excluded until verified cleanup releases idle.

## Smallest next implementation sequence

1. Preserve the old profile. Add a distinctly bound primary-enemy-lethal sibling
   under the same current actor/caller/source/response guards; use existing
   one-sided arithmetic, not a second damage engine or a fake second packet.
2. Close kill-count/morale and bounded resource endpoint projections; keep EXP/
   money writer identification explicit. Add stage-specific death/retirement
   observations and player-first cleanup receipts without new guest logging.
3. Pure tests: capped hit/critical kill, miss, exact-HP boundary, inconsistent
   flags, unchanged rejected RNG/output, one P0 publication, no counter draws,
   one shot/no FB shot, EN drift, duplicate commit, wrong retired side, unrelated
   pending removal, reordered/nested returns, stale cache and early lease release.
4. Verify additive source recipe/backend coverage and typed cleanup independently.
   Only then consider a separately scoped native ordinary-action trial, preserving
   source/state originals and using existing host lifecycle checks plus UI.

This review created no new successful-lethal claim and ran no tests. References
and exact hashes are in source-pins.json; no game bytes, save identities, saved
field values, input-specific RNG or copied generated code are included.

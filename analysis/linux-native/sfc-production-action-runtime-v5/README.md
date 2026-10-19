# Production-host ordinary-menu pending probe

Private prototype additions; no new license grant. Frozen predecessors and their
existing notices are unchanged. `native_ready=false`. This target exercises one
finite ordinary menu provenance path and ordinary SYS cards; it has no battle
capability or general ordinary-play claim.

## Composition

One existing `production_host::Host` owns one production Lifetime and its boot
reservation/card bridge. A separately authenticated BOOT is used to allocate one
`normal_attack_token_v5::Recognizer` borrowing that same Lifetime. File checks,
allocation and exit-handler registration all occur before durable reservation.
There is no second Session, fixture receipt, fixed bootstrap or new seed policy.

The original four functional VM before/after calls are reused unchanged. A
candidate is visited only at the exact selector entry or while active. The new
wrapper validates static backend conditions and source-qualified token frames.
It emits host completion counts for created, weapon pending, confirmation pending
and discarded candidates, without guest addresses, actor values or RNG contents.
The complete RNG is compared internally before outcome reporting and at exit.

Candidate invalidation occurs before the unchanged card bridge can acquire its
lease or mutate progress. The empty-cache acknowledgement thus has no retained
candidate to invalidate later. Successful/failed ordinary load/save never reseed
or advance the ring. The old card-dispatch body is identical after removing the
single new action-dispatch call. All fourteen rejection exports are unchanged.
The main boot hook, generated source, original handlers, renderer tasks, selection
menus and manual response selection are unchanged.

The action token is only a pending candidate. It revokes at the next command
following confirmation-pending, and the original production battle/restore
rejection stays in place. Unknown paths remain unsupported. The test operator
must stop or cancel at the confirmation screen and must not start a battle.
No whole-game admission closure is claimed from this probe.

## Builder and native scope

From the repository root:

    python3 -B public/sfc-production-action-runtime-v5/build_o2.py --verify-only
    python3 -B public/sfc-production-action-runtime-v5/build_o2.py --output private/sfc-production-action-native-o2-v5

The base is the already-tested production-card binary, SHA-256
`809e540a1c7d1b34d6ac65fe9e6d832bd09f4a5a6cc02f97e4235cb66f0757d8`.
The builder replaces exactly two wrapper objects, adds the token and movement-lease TUs, and reuses
456 unchanged objects: 4 compiles, 460 linked objects. Main is checked against its
original exact recipe; the existing four card callbacks retain exact reverse
verification. No new generated call or main hook is introduced. Every input
source/object/header/library/asset is verified before and after; output must be a
new private directory. No binary is executed by the builder or verifier.

Use the existing production-card harness conditions, adding the required option:

    SRW_SFC_ACTION_RUNTIME=normal_menu_pending_v5

The required existing options remain:

    SRW_SFC_CARD_RUNTIME=ordinary_sys_only_v1
    SRW_SFC_RUNTIME_MODE=ordinary_card_no_battle_v1
    SRW_SFC_BOOT_POLICY=reserve_warmup_plus_one_v1
    SRW_SFC_PROFILE_OUTCOME_AUDIT=1
    SRW_SFC_STATE_ROOT=<explicit existing owned private test root>
    SRW_SFC_OWNED_ROM=<absolute original SFC source path>
    SRW_SFC_OWNED_BOOT=<absolute original BOOT path>

Use a copied valid ordinary SYS test card, cold boot and CONTINUE. Select an
actor, choose Move in the first menu, move to an empty reachable tile, then choose
Attack in the second menu. Continue through weapon/target selection only as far as
confirmation-pending. The stationary first-menu path remains covered.
Do not supply PST/PSX_LOAD_SLOT, old owner settings or visual-skip settings.
The first test is arrival/guard behavior through pending; a source/geometry
rejection is a fixed-category fail-stop requiring static diagnosis, not permission
to loosen a guard. Normal cancellation or unknown routes revoke the candidate.

Each active before/after compares 210696 total source bytes across 24 code/script spans plus the 244-byte scope; the active
MAP_EFF interval additionally hashes 53889 bytes. Measure real menu latency and
host CPU cost; the current code intentionally prioritizes strict checking.
Dynamic display pointer/ring bounds and compressed output are not generally
closed. Existing GPU behavior is shared, and the pending result cannot be promoted
to battle ownership on that basis. No renderer/task rewriting is performed.

## Host verification

`sh public/sfc-production-action-runtime-v5/run_tests.sh` runs the actual wrapper and
backend with synthetic CPU/memory/platform stubs. The ordinary-card cases and
full first-menu/weapon/target/effect/response pending path execute under the same
single boot object. The synthetic path is copied exactly from the frozen pure
test; original assets are piped in memory, never extracted to a file.

- 384 parent assertions at O0, O2/NDEBUG and ASan+UBSan; child assertions also
  execute and any nonzero child exit fails the parent test.
- Pending success then revocation, candidate→card invalidation/load/save,
  unsupported battle, source corruption and action backend rejection are tested.
- Existing card success/cancel/apply/exit, cold generations, all backend modes,
  reentry, snapshots and old-profile rejection remain covered.
- Production object has no synthetic-entropy test export.
- Recipe tests pass both normally and with Python `-O`.

These are host/stub results, not game/menu execution or listening/visual results.
No real seed/card/save root is generated or modified by this implementation work.

## Revision 4 movement scope

This explicit wrapper revision links only `normal_attack_token_v5` and the frozen
`normal_move_lease`. The required v5 option prevents mixing runtime revisions.
The original first-menu Move, cursor confirm/cancel, path planning, interpolation,
empty-tile completion, second menu Attack and movement cancellation execute in
the original guest handlers. The host checks exact source-described changes to
coordinates, occupancy, path cursor and work/roster movement cost. It never
implements or changes movement, actor data, cost or renderer work.

Movement and movement costs remain original PS1 behavior in this limited probe;
this is not completion of SFC movement rules. The source contract evaluates 95
original command positions; the candidate accepts the finite non-special branch
subset (85 positions, 135 cases). Boarding and special terrain effects revoke the
candidate. This is an implementation scope limit, not a new game restriction.
A failed post-handler check does not roll back original guest writes. It refuses
the provenance claim and cannot authorize a battle.

Synthetic cases cover completed move into the attack path, cancellation including
cost/occupancy restoration, candidate invalidation before card load, and battle
rejection after movement. The prior raw-zero menu waits and exact 91/01 actor OR
remain tested. Original run001/run002 failures and run003 stationary-menu partial
results stay in their frozen directories. No new guest logging is added.

Native execution is a separate result. At freeze this directory contains only
host/stub tests and a source-verified build recipe, with no native movement claim.

## Diagnostic-only v5 delta

Fourteen fixed movement failure names replace selected broad result failures.
The pure token checks exact reverse to v4, and this wrapper checks exact reverse
after removing only those enum-to-fixed-string cases and the explicit v5 name.
Guard conditions, state updates and success logs are unchanged. No guest/PC/RAM/
RNG values are logged. A category identifies a rejecting host check, not a game
defect. The v4 failure remains preserved. Native movement is not yet verified.
The builder also permits a new /tmp/sfc-production-action-native-o2-v5* output
for this low-disk workspace, with the same no-existing-path and source checks.

# Ordinary-card bridge to one running SFC Lifetime

Private prototype additions; no new license grant. Existing included notices
remain with their original files. This directory contains authored code and
source hashes, not card payloads, game binaries or checkpoint contents.

## Status

The pure bridge and native-glue stub tests pass at O0, O2/NDEBUG and ASan/UBSan.
The additive shard recipe passes exact reverse tests. This is **not a native
Save/CONTINUE execution result**. `runtime_connected` remains false here.
The first native shared-Lifetime rifle build is separate from the subsequent
card-seam composition. Existing snapshot/rewind prohibitions remain in force.

One borrowed `profile_session::Lifetime` owns the running ring. The card bridge
never creates a Session, calls bootstrap, reads entropy, installs a fixed seed,
restores a ring, draws RNG, or writes custom bytes into an original card.
The current shared Lifetime bootstrap is explicitly test-only. The existing
platform-entropy/next-boot policy candidate has not become a product default.
Ordinary same-process card operations leave all 64 RNG words, byte pointer,
boot generation and publication count unchanged. A successful SYS load advances
only progress generation. Cold boot policy adoption remains separate.

## Qualified operations

- **Existing SYS normal map Save:** reserve before `80010FF1` calls `80016E39`.
  Require SYS read `16ECE`, bookkeeping merge `16ED5`, mode-1 serialize `16EE0`,
  original write `16EEA` returning `6006`, logical zero at `16EF1`, return
  `16EF3` and the matching outer `10FF6`. Clear host caches after the successful
  write, acknowledge the current operation, then release. Save does not replace
  the actor campaign or increment progress generation. It does update original
  bookkeeping/history; it is not claimed to leave guest RAM unchanged.
- **SYS CONTINUE:** reserve before `80016DB0` calls `8001699D`. A validated read
  at `16A0F` must be immediately followed by the mode-0 apply at `16A16`.
  The apply-entry state records possible replacement before original writes.
  Return `6004` records actual replacement and invalidates host caches. Keep the
  lease through exact outer/helper/map milestones; release before normal
  `10D04` input only after the same operation's cache acknowledgment.
- **Bounded no-apply cancellation:** read-error dialog call `16A23`, its exact
  Cross or semantic-no result, zero-writing and matching returns to `16DB3`.
  A bare logical zero, sector completion or title selection is not sufficient.
  After possible/actual replacement, unknown results keep the lease and halt.
- New-SYS creation, numbered load, unleased apply/write/merge, unknown card
  mutations and unsupported routes fail closed. These are not PS1 fallbacks.

The immutable BOOT is authenticated once; critical script, VM, dispatch and
card-handler spans are compared again at active functional seams. This is a
bounded critical-span gate, not a claim that every asset/helper is authenticated
by this module. Native composition also uses the existing shared backend guard
and dedicated card native-range checks. All VM call/return stack boundaries are
validated before effects; type-07 indexed calls use the pinned original table.
The actual ambient VM stack prefix is captured, never assumed to be empty.

## API and ownership

`Bridge(Lifetime&, const Source&)` is non-copyable and non-movable. The sole
Lifetime must outlive it, and the emulator thread exclusively owns both.
`before(memory, gpr, 80069AD4, receipt)` runs before the primary handler;
`after(memory, gpr, 80069AF4, receipt)` runs before consuming its result.
Two overlapping generated occurrences of each seam exist and must be covered.

Every error preserves Bridge, Lifetime and output arguments. The native caller
must halt before proceeding on any error. An after-call failure cannot undo
already performed guest writes: replacement-possible/replaced state and the
lease remain explicit. This is not rollback or whole-machine atomic restore.

`acknowledge_cache_invalidation(operation)` requires the current operation and
completed actual cache clearing. Save acknowledgments cannot precede its final
successful write. A load acknowledgment does not permit release before map
input. All progress-derived cache readers remain disabled during the lease.
`guard_battle_entry()` and the shared Lifetime's battle reservation enforce
mutual exclusion; every supported adapter must use that same Lifetime.

The native wrapper borrows `srw_sfc_profile_lifetime()`, checks
`srw_sfc_profile_validate_backend()`, and uses
`srw_sfc_profile_invalidate_progress()` before acknowledging. The latter clears
rifle captures, actor/row/root snapshots and fixture capability, retaining the
ring and immutable sources. It does not recreate a stationary rifle fixture.
A subsequent unsupported encounter is still rejected.

## Same-process Save → No → title → CONTINUE

After ordinary Save returns to `10FF6`, result zero at `10FF9` calls the resume
question at `136C4` through `10FFE`. The semantic no is **choice 1**, not Cross:
Cross returns to the question. No writes logical zero at `13729` and returns
through `1372B` to `11001`; the zero branch reaches `11006`, A2/04 at `11009`,
then the relative jump `1100B → 10628 → 16C01` to the title script.
Title selection index 3 reaches `16DAC`, then SYS caller `16DB0`.

These are original VM branches, with no direct host reboot call. The pinned
base main has reset calls only at snapshot-loaded notification and
`session_reboot`; its sole launcher/rematch transfer is distinct from this
script route. The parent must confirm its additive main still bootstraps once
at true host boot, with no added bootstrap at title/menu transitions.
The direct route does not prove transitive safety of every callback/helper.

## Native composition, not installation

`prepare_card_seams.py --input-shard <pinned rifle shard122>` verifies in memory.
Optional `--output-dir` accepts only a new private directory and emits a copy;
it never overwrites a source/prepared directory. Reverse removal of its two
declarations and four calls reconstructs the entire input byte-for-byte.
Original instructions, cycles, delay slots, interrupts and rifle calls remain.

Build the replacement shard122 with the exact original compile flags. Keep the
other four rifle shards and both restore notification copies. Add these TUs:

- `sfc-card-owner-bridge/card_owner_bridge.cpp`
- `sfc-card-owner-bridge/card_native_bridge.cpp`
- the existing shared `sfc-profile-session/profile_session.cpp`, once only

Keep the shared rifle runtime/adapter implementation, not the older owner
runtime. Enable explicitly with `SRW_SFC_CARD_BRIDGE=ordinary_sys_v1`; reuse the
already authenticated `SRW_SFC_OWNED_BOOT` path. There is no card boot/reset hook.
Native output contains a fixed rejection reason on failure. The existing
`SRW_SFC_RIFLE_OUTCOME_AUDIT=1` option additionally emits only host lifecycle
completion counts (save/load/cancel, boot, publication, completed battle) and
`ring_unchanged=1` after internal checks. No guest payload, addresses, RNG values
or card data is logged. Internal invariant checks compare the ring around
every card callback. No game build or run is performed by this directory's test script.

## Tests and remaining evidence

Run `sh run_tests.sh`, `python3 -B verify_sources.py`, and
`python3 -B test_prepare.py`. Tests synthesize host memory and functional return
receipts from the authenticated BOOT. They exercise sequential loads, Save,
strict cancellation, stale serials, interposed reads, malformed source/frame,
stack bounds, cache acknowledgments and fail-before-next-effect behavior.
The native glue is tested with stubbed runtime services and the real bridge.

The helper-body tests deliberately use an immediate-return command to model
return-stack effects. They do **not** execute or certify helper bodies `137DE`,
`164D0`, `12DBA`, No-side helper `17456`, title initialization, or every yielding
callback. The first native integration must keep all battle-entry guards and
source-qualified fixture constraints, preserve the source artifacts, and use
normal UI to establish map input after Save/No/CONTINUE. The goal is one process,
one bootstrap, one rifle publication, one Save and one SYS load with an unchanged
ring throughout both card operations. Re-loading a PST is not that evidence.

# Neutral fixed-profile host, v2

Private authored prototype, with no new license grant. No native game build or
execution is performed by this directory. Existing third-party notices remain.

## Ownership and test scope

One neutral `Host` owns the sole v2 `Lifetime`. Rifle and saber endpoints borrow
it. Card code borrows the same pointer. No endpoint/card constructor seeds a
ring. Set `SRW_SFC_PROFILE` once to `rifle_fixture_v3` or
`gm_saber_initial_nonlethal_v1`, plus the explicit test-only bootstrap option
`SRW_SFC_PROFILE_TEST_BOOTSTRAP=explicit_ring_once_v1`. Old owner options are
rejected, including simultaneous old GM/rifle options. A changed, absent or
unknown selected option after boot is fatal. All selected battle guards reject
without another-profile attempt or PS1 calculation fallback.

This version accepts only the two previously verified fixed RNG wire identities
hard-coded in the wrapper. It is not the POSIX product boot policy. Both complete
source inputs are authenticated by the selected frozen source verifier before
initialization. A duplicate bootstrap cannot reseed. `SRW_SFC_OWNED_ROM`,
`SRW_SFC_OWNED_BOOT`, and `SRW_SFC_OWNED_RNG_FIXTURE` are explicit read-only inputs.
The optional `SRW_SFC_PROFILE_OUTCOME_AUDIT=1` emits only host lifecycle counts and
fixed failure classifications. No guest/PC/RNG values are logged.

## Two independent restore authorities

- Rifle keeps its exact accepted-buffer hash/size, final original-loader commit,
  current confirmation checkpoint and one original Circle decision. Its
  FixtureGate is not used to authorize saber.
- Saber has a distinct request → buffer begin → actual accepted-buffer SHA →
  final loader commit receipt. The source-pinned original-state identity comes
  from the previously successful saber trial; it is not its RNG fixture digest.
  The old trial did not capture such a receipt. The new hooks establish it in a
  future native run. Hashing is bounded to 32 MiB and only the actual accepted
  loader buffer may be supplied. Static backend/source guards run at final commit.
- The saber endpoint's separate source-bound initial capability requires pristine
  boot 1 / progress 1 / encounter 0 / card serial 0. Neither that capability nor
  a past accepted blob establishes the entire subsequent menu/control history.
  The actual contract is the **first currently-qualified encounter**: fixed
  pair/order, actor rows, initial positions, resources, weapon/upgrade/status,
  stage nibble and original caller/script are checked again by the frozen reader.
  An unsupported first battle rejects at admission. Card activity invalidates
  pristine admission; no restore or ordinary load rearms it. Menus that return
  to all identical checked live conditions are not separately history-tracked.
  The first native test must retain the existing fixed fixture and its actual
  saber-selection control record. No general initial-role/history claim follows.

Restore/reset is permitted only in the pristine pre-admission boot. It never
replaces the host ring. After any admission, including completed cleanup, PST,
rewind and host reset remain rejected. Any pre-admission card operation also
prevents initial-fixture rearming. Snapshot restoration itself remains the old
restricted test facility; this work does not make device restore atomic.

## Publication, cleanup and cards

Every battle/card/restore callback shares `CallbackScope`. Internal backend/cache
calls may borrow it only on the same thread. Cross-thread and nested top-level
callbacks reject. The original store-cycle barrier is followed by backend
revalidation and a fresh publication proposal; the stale pre-barrier proposal
is never accepted. Store geometry is checked before the original result store.
A post-effect validation failure stops the process; no rollback is claimed.

Rifle P0 publishes its ring once. Saber P0 publishes the complete pair stream
once; P1 stores its prepared result without publishing or drawing again. The
frozen original commit and causal outer cleanup own battle completion. No
terminal-only shortcut clears the lease. Ordinary Save/SYS load use the existing
card state machine and common backend; successful cache invalidation is bound
idempotently to the active card serial. Immutable sources, the sole Lifetime and
its ring survive. Save's live checksum/history bookkeeping is not called RAM
invariance. Successful load advances progress generation only after its known
normal-input boundary; applied-but-incomplete progress retains the card lease.

## Exact native source recipe for the parent builder

`verify_source_recipes.py` is read-only. It reruns the pinned rifle and saber
preparers on unchanged original sources. Removing only the two known additional
rifle producer-return declarations/calls and normalizing only authored guards
and hook prefixes produces **byte-identical complete C in all four common
shards**. This proves the eleven common hooks retain the same entry, original
CPS/delay-slot/return and overlapping-function placement. The extra original-52
and producer notifications are rifle-specific; saber treats them as non-owning
notifications. Actual admit/E/B/P/commit hooks never silently return to PS1.

Use the existing verified five rifle game-shard proposals (122, 123, 133, 136,
137) as the common ABI source locations. Compose shard122 with the exact frozen
card seam recipe. Use both verified boot_state/savestate restore copies. The
existing `srw_sfc_rifle_*` C ABI names label these verified source locations;
selection is immutable in the neutral host. The verified main copy adds exactly
one `srw_sfc_profile_test_bootstrap()` after true-host-reset and before cycle boot
reset. Ordinary game title/CONTINUE scripts do not call that main hook.

` sources.list ` is the exact 31-TU production host set. Build every listed TU
fresh in one target, using v2 headers. Also rebuild main and all five prepared
game shards plus both restore copies for that target. Never link the frozen v1
Session, old rifle adapter/bridge, old card objects, old private-RNG GM bridge, or
an archive containing those objects. V1/v2 have equal C++ names and differing
declarations; include-directory ordering cannot migrate their explicit relative
includes. The new rifle/card headers explicitly include v2. Unchanged unrelated
PSX runtime objects may only be reused under the parent's existing exact pin and
compile-flag validation; no v1-dependent object qualifies for reuse.

The main command must retain its original compdb flags and include directory,
and all generated-source compile flags must preserve the existing static native
configuration. Preserve the original card pair corresponding to the initial
snapshot in a private copied harness. No card contents or snapshot payload are
part of this public module. Parent review/build/run is still required.

## Verification boundaries

- `run_tests.sh`: synthetic Host/receipt/exclusion tests plus the actual neutral
  wrapper linked to dedicated endpoint stubs. These prove mode routing,
  common backend rejection, fail-stop behavior and no fallback; link stubs do
  not prove real source admission, store acceptance or full game cleanup.
- `run_production_link_tests.sh`: rebuilds all 31 actual production host TUs in
  O0/O2/ASan+UBSan, links ordinary device stubs, authenticates existing ROM/BOOT
  and approved fixed wire inputs, boots each mode once and rejects rebootstrap.
  It executes no generated game code and reads no save/card files.
- Separate real saber endpoint tests exercise both publication directions and
  causal cleanup on authored synthetic memory. The rifle adapter body is an
  exact frozen copy; only its explicit Lifetime include changes to v2. Exact
  migration checks and production full-source authentication run independently.
- Card pure/native-stub tests retain their full existing sequences with the
  explicit v2/shared-exclusion migration. Ordinary game Save/CONTINUE still
  needs the new neutral binary's separate native test.

All failures leave the original input files untouched. The fixed test receipt,
limited profiles and successful host compilation do not establish campaign-wide
encounter support, product seeding, lethal support, or a native game result.

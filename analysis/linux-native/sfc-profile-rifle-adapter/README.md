# Shared Session rifle adapter, revision 1

Private local prototype; no new license grant. No game tables, binary, save or
RNG fixture bytes are included. The original rifle revision 3 remains unchanged.

## Exact first-build change

The parent builder replaces only the frozen rifle bridge translation unit and
the main boot translation unit. It adds these two translation units:

- `sfc-profile-session/profile_session.cpp`
- `sfc-profile-rifle-adapter/rifle_session_adapter.cpp`

The five prepared game shards and the two prepared restore translation units
remain byte-identical to rifle prepared004. All source readers, fixture gates,
arithmetic, Owner and original HP/ammo/action/cleanup writers remain unchanged.
The thirteen rifle C hook names and five restore notification names are retained.
No additional guest notification or guest-data diagnostic is introduced.

Main declares `extern "C" void srw_sfc_profile_test_bootstrap(void) noexcept;` and
calls it once between the existing `srw_sfc_rifle_reset()` and
`psx_cycles_reset_for_boot()` in genuine boot. It is not called by pause, card
CONTINUE, successful PST reanchor, or frontend rollback. A repeated attempt is
fatal. Soft boot/restart after this initial candidate is not supported.

The bootstrap requires both existing rifle profile selection and the explicit
`SRW_SFC_PROFILE_TEST_BOOTSTRAP=explicit_ring_once_v1`. It authenticates the exact
existing ordinary-hit wire once, as well as the full SFC/BOOT source hashes. This
is test bootstrap, not the durable product seed policy. No entropy/seed persistence
translation unit is added or linked by this change. The card lifecycle header
is used only for its operation enum; its implementation is not needed.

## Admission, publication and cleanup

The initial accepted fixture PST restore creates the existing stationary receipt
without touching the boot ring. Unknown/failed restores cannot qualify. After
any admission, PST/rewind/reset remain blocked even after cleanup. Replaying a
save to reset or repeat the RNG is unsupported.

Each adapter admission constructs a fresh transient frozen reader/Owner using the
current Lifetime ring. All frozen identity, scene, numeric, neutral, resource,
range, response, fixture and native-source guards still run. No count threshold
is substituted for qualification. Only after complete admission does the Lifetime
grant a fresh encounter ticket.

At P0 the bridge prepares a prospective result, invokes the original store-cycle
barrier, repeats backend and current-state validation, and discards the earlier
proposal. A private pending capability binds adapter, ticket, capture and stages.
The original halfword store and readback precede the one authoritative ring
publication. A store/readback or post-store failure is fatal; it is not reported
as an atomic rollback. Original HP/ammo/EN/morale/action stores are retained.

The Lifetime stays in battle through original result commit and every causal
cleanup receipt. Only the frozen terminal transition retires the encounter.
An old pending capability cannot be reused at the same local stage in a later
encounter. Frozen reader/Owner failures leave the Session and adapter unchanged.

## Shared card integration API

`runtime_bridge.hpp` declares the internal, serialized-thread interface:

- `srw_sfc_profile_lifetime()` borrows the sole Lifetime, or returns null before
  bootstrap. Card code must never construct/reseed another Session.
- `srw_sfc_profile_validate_backend(CPUState*)` reuses the exact rifle backend
  guard. Card-specific semantic/native source coverage remains the card wrapper's
  separate responsibility. Failure is fatal with a fixed reason.
- `srw_sfc_profile_invalidate_progress()` requires the current card lease and no
  battle. It clears the transient Owner, snapshots, row/root references, capture,
  pending cleanup state and fixture receipt. One acknowledgement per operation
  serial is idempotent. SourceProof, immutable source bytes, binding, Lifetime,
  RNG, ticket and counters survive.

Save bookkeeping also requires this invalidation acknowledgement. Save completion
does not increment progress generation. Apply success does, at the card bridge's
verified completion boundary. Neither operation recreates the stationary fixture
receipt, so subsequent rifle admission still requires a future independent
eligibility design. These exports exist for the second build; card-native hooks
are not linked or claimed by this first build.

## Verification and native acceptance

`python3 verify_components.py` checks every frozen dependency and every new
production component against `dependency_pins.json`, including new binding
digests compiled into `contract_pins.hpp`. Optional `--sfc`, `--boot`,
`--checkpoint`, `--rng` paths verify the four private inputs read-only. The build
must verify before and after compilation. Hashes authenticate dependencies;
they do not themselves prove a current callsite or loaded fixture.

`sh run_tests.sh SFC BOOT CHECKPOINT ORDINARY_RNG` compiles the actual new bridge
against synthetic host accessors and the unchanged frozen reader's host sequence.
O0/O2/ASanUBSan cover full source-qualified admission through cleanup, failure
invariance, repeat publication, initial-restore RNG preservation, cache invalidation
and a stale pending capability at a second synthetic epoch. That second fixture
uses explicitly declared synthetic authority; it does not invoke a PST restore,
rearm the runtime fixture, or prove native repeated gameplay.

Native acceptance for build 1 requires: exactly one fixed `boot` counter, existing
`admitted` outcome, exactly one `publication`, existing `cleanup-completed` and
one `completed`, all in one process; normal map return with the original rifle
fixture's HP75/ammo9; no fatal rejection or fallback. The original outcome strings
are retained for the parent harness. New optional Session output contains only
these three event names and cumulative boot/publication/completion counters.

This first native pass will establish the shared boot-to-terminal route only.
Card lifetime continuity, a second real battle, GM/saber coexistence and product
bootstrap remain separate acceptance targets. No native execution is performed
by this component's tests.

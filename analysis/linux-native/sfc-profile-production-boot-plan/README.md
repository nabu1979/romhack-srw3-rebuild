# Production boot connection plan

2026-10-18. Plan only: no implementation, seed generation, native execution,
card/state access, or existing-runtime modification. No new license grant.

## Result and minimum change

The POSIX candidate publishes `card_rng::Session`; the newer shared
`profile_session::Lifetime` only has test-ring initialization. Connect the
reservation directly to the **one Lifetime**. Do not boot a temporary Session
and copy it through `initialize_test_once`, or create a second running owner.
The ordinary-card bridge can retain its existing no-reseed contract.

Proposed changes, not existing APIs:

1. **POSIX store** (`posix_boot_store.cpp:43-80`): retain the 64-byte wire,
   filenames, source identity, policy and legacy Session API. Add a production
   entry accepting an unstarted Lifetime and explicit policy, returning detailed
   storage errors. Share the storage body privately between two closed publish
   targets, Session and Lifetime. Keep its lock through publication. Do not add
   a public PreparedBoot-to-live initializer or arbitrary publication callback.
2. **Lifetime** (`profile_session.hpp:35-67`): add only a friend/private,
   fixed-size, noexcept production publication. Assign prepared ring, reservation
   generation as boot generation, progress generation 1 and empty tickets/counts;
   set idle last. Reject started state/policy before I/O. Preserve noncopy/nonmove,
   no reset/reseed and no mutable-ring API. Test initialization stays test-only.
3. **Native adapter** (`runtime_bridge.cpp:133-148`): separate authenticated source
   setup from test-fixture loading. Complete fallible source checks/allocation
   before reservation. Require explicit Linux policy selection, reject test
   bootstrap/fixed-RNG-fixture options in product mode, reserve/publish once,
   then set ready. No fallible operation may separate durability and publication.
   Never fall back to a fixture or default seed after failure.
4. **Main/build**: use a separately pinned exact-reverse recipe at the current
   bootstrap seam, after rifle reset and before cycle reset. The resolved root
   is available (`private/sfc-profile-session-native-o2-v1/main.cpp:19916-19933`).
   Pass an opened root FD; preserve the old test build. A repeat host rematch/
   reboot must initially reject **before reset**, rather than skip bootstrap
   while resetting the guest. Ordinary title/menu VM transitions do not call
   this hook. Deliberate full host-lifetime restart needs a separate contract.
5. **Card bridge**: retain sole-Lifetime borrowing, battle/card exclusion, logical
   apply tracking, cache invalidation and map-input completion. No seed, storage
   path or bootstrap API is added here.

Future implementation should use an isolated source/build stage with reviewed
new pins. The existing frozen inputs remain unchanged by this plan.

## Root and failure order

Use one explicit private-owned state root outside update replacement paths,
possibly the existing stable saves root, independent of slots/card filenames.
The current helper checks directory type, not owner/access; the native caller
must validate these and hold its FD. Root migration is explicit. A missing
record in an accidentally changed root cannot be distinguished from first use.

The short-lived reservation flock does not exclude concurrent game/card writers.
Prove an existing process-lifetime root lock, or add one before any writable
runtime initialization and hold it until exit. Distinct roots stay independent.

Preserve the existing failure sequence:

- Reject started destination, invalid source/policy/root; acquire the dedicated
  regular single-link reservation lock. Read/decode without following symlinks.
  Only ENOENT permits first-use entropy. Other read/schema/CRC failures preserve
  the record and stop; no entropy fallback.
- First use gets one 16-bit word through Linux getrandom. Existing valid metadata
  supplies its next seed without entropy. Prepare verified reset plus 256
  warmup draws locally, then encode the next reservation.
- Create pending with O_EXCL; write fully; fsync file; rename; fsync directory.
  Preserve/reject a stale pending file. Current code can request first-use
  entropy before discovering stale pending; no live ring is published.
- Before successful rename, the old record is intact. Clean up only this call's
  pending file. Lock/temp creation are side effects; failed unlink can leave
  pending data. Do not claim the whole directory is unchanged.
- After rename, failed directory fsync means **durability_uncertain**. The record
  may already be replaced. Keep Lifetime unstarted and stop; no rollback or
  automatic retry/reseed. A deliberate later attempt can skip a reservation.
- After both fsyncs, publish once with no failure-capable work. V1 needs no
  shutdown or gameplay-draw update to this next-boot record.

This path never opens original cards. Its preservation guarantees do not certify
ordinary card-write power-loss durability. Stale-pending recovery and actual
filesystem power-loss behavior remain acceptance work.

## Card lifecycle and original SFC differences

- Save/load/cancel add no entropy, sidecar access, bootstrap, rewind or RNG draw.
  Existing native callbacks compare the full ring, boot generation and battle
  publication count. Save can change guest checksums/history/bookkeeping; it
  does not replace campaign actors or advance Lifetime progress generation.
- Load holds the lease through apply, cache invalidation and map-input return,
  then increments progress generation once, retaining the current ring. After
  apply, errors retain the lease and disclose replaced progress; they are not
  an atomic cancellation.
- Cold boot prepares a new stream before CONTINUE loads campaign progress.
  No custom RNG is written into game cards. The reviewed original SFC loaders
  omit ring/pointer/seed; later scripts are outside that bounded proof.
- `reserve_warmup_plus_one_v1` uses `(last warmup word + 1) mod 65536` for the
  next boot. This remains an explicit Linux candidate needing adoption. Original
  SFC advances its seed in a workload-dependent foreground loop. These power-on
  behaviors are not identical. No supplied SRAM exists to reconstruct its seed;
  invalid SRAM does not imply a zero initial seed. Sixteen-bit seeds can repeat.

## Verification proposed before connection

No new tests were executed for this plan.

- Keep legacy wire/Session regression; test the Lifetime target at O0/O2 and
  sanitizers, full-state unchanged on rejection and pre-I/O repeated-boot reject.
- Inject all storage-phase failures, distinguish pre/post-rename outcomes,
  preserve corrupt/pending/symlink targets, and prohibit fallback/publication.
- Check first-use entropy once, existing-record zero entropy, cold generations,
  overflow, policy rejection and root concurrency/aliases. Existing phase-hook
  tests do not prove real power cuts, short-write/EINTR or getrandom deployment.
- Host seams: battle publish, cleanup, Save, cancel and applied SYS load share
  one Lifetime; verify exact full-ring continuity and progress generation.
- Review source pins, reversible main changes, early error presentation and root
  ownership before native testing. Real entropy/durability tests come later.

## Remaining gameplay restriction

Lifetime still admits only `rifle_fixture_v3`; the adapter requires its accepted
stationary receipt and fixed actor/caller/source/cleanup checks. The rifle owner
rejects lethal results (`gundam_rifle_owner.cpp:84`). Arbitrary seeds can expose
unsupported outcomes. Never retry seeds, relax guards or silently fall back to
PS1 to obtain a passing demonstration. Product boot completion and broader
encounter/outcome support need separate evidence.

`source-pins.json` records exact reviewed source identities and line ranges,
plus this README's hash. No private save/card payload or seed values are included.

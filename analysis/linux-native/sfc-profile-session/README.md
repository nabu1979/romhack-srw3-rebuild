# Shared profile lifetime, first native candidate

This private prototype supplies one authoritative running RNG ring, an exclusive
battle/card lease, and monotonic encounter/progress identities. It grants no new
license. Existing dependency notices remain in their original files.

The sole native instance is owned by the new rifle runtime bridge. Profile
adapters receive a reference; they cannot reset, reseed or mutate the ring through
an accessor. Every operation is serialized on the emulator thread. These types
are not independently thread-safe and do not establish game/source eligibility.

## State contract

- `unstarted -> idle`: explicit test bootstrap once, valid 64-word ring and even
  byte pointer. This does not call the product POSIX seed-reservation candidate.
- `idle -> battle`: exact current ring, supported profile and fresh opaque ticket.
  No RNG changes at admission. Counter capacity is reserved before admission.
- One publication accepts the frozen profile's prospective post-result ring.
  Duplicate, cross-instance, old-progress and old-epoch tickets reject unchanged.
- Only the profile adapter's verified terminal cleanup may complete a battle.
  Original HP/ammo commit alone keeps the lease. No active abort/reseed API exists.
- `idle -> card -> idle`: the card bridge holds one ticket through actual I/O,
  apply, cache invalidation and the exact return-to-map boundary. Successful
  progress-replacing operations increment progress generation. Save/failure/cancel
  preserve it. All card outcomes preserve every RNG word and its pointer.

`complete_battle` and `finish_card` trust their owning adapters' causal evidence;
they are not public game-admission APIs. A caller cannot infer cleanup or a safe
failed load from these signatures. Unknown post-apply paths must retain the lease.

The current accepted profile is `rifle_fixture_v3`. GM and saber are intentionally
not registered yet: their directional stages and eligibility guards need separate
adapters. A transient frozen rifle Owner holds prospective/local copies, while
this Lifetime owns the only authoritative ring. No old boot Session or mutable
RNG owner is constructed in this integration.

## Validation and limits

`sh run_tests.sh` compiles authored tests at O0, O2 and ASan/UBSan. Tests cover
128 sequential synthetic battles interleaved with card operations, full RNG
preservation on rejection, phase exclusion, stale/foreign tickets, double
publication and bootstrap, and premature completion. Maximum integer counters
have explicit preflight guards; reaching 2^64 operations is not a tested scenario.

The first native target is one fixture-qualified rifle battle through the shared
lifetime, followed by ordinary map control. Repeated native battles, product seed
storage, and ordinary card bridge linkage are subsequent integration stages.

# Shared profile lifetime v2: pure rifle and GM-saber admission

This private prototype is a new, separately compiled copy of the frozen
`../sfc-profile-session`. It grants no new license. Existing dependency notices
remain in their original files. It contains no game data and performs no guest
execution, native game integration, storage, seed reservation or runtime hookup.

## Exact implementation delta

The public namespace and API remain `srw3::profile_session`. Relative to v1, the
only header/implementation changes are:

- Append `Profile::gm_saber_initial_nonlethal_v1` after `rifle_fixture_v3`, keeping
  the previous enum values.
- Explicitly accept those two named profiles in `Lifetime::begin_battle` and
  `Lifetime::battle_matches`.

Unknown and all other profile values reject. No reference, neutral, catch-all or
no-draw profile has been added. This adds no RNG method or mutable accessor.
The test runner verifies that the implementation delta remains exactly this.

Profile registration alone is not game eligibility proof. The pure lifetime
trusts a profile adapter to verify its input, computation, and complete causal
cleanup; a profile name does not establish those facts. Saber adapter validation
and any later runtime integration are separate tasks. No native bridge or other
existing target has been changed to use this copy.

## State contract preserved from v1

- One authoritative ring with 64 u16 words and an even byte pointer in 0..126.
- Explicit test bootstrap once; there is no reset, restore or reseed API.
- Admission requires idle phase, an explicitly supported profile, the exact
  current ring and available monotonic counters. Admission never changes RNG.
- The opaque ticket binds owner, boot/progress generation, encounter epoch,
  serial and exact profile. A foreign or stale ticket rejects unchanged.
- Exactly one publication accepts the prospective ring. Only verified full
  cleanup may complete the battle. A partial game-side commit cannot justify
  completion. No active-abort API has been added.
- Battle and card leases exclude each other. Successful load, import, rebind
  and new-campaign card operations advance progress generation. Save, cancel
  and failed operations preserve it. Every card outcome preserves the full RNG.
- Card completion still trusts the card adapter's actual I/O/apply/cleanup
  evidence. An unknown post-apply failure must keep its lease.

This is a serialized host lifetime, not an independently thread-safe store or
source authenticator. Maximum-counter preflight guards are unchanged. Reaching
2^64 operations is not exercised by the tests.

## Build isolation: never combine v1 and v2 in one program

v1 and v2 deliberately have the same C++ namespace and type/symbol names. They
are alternative definitions, not coexisting types. Never mix the v1 and v2
headers, translation units, compiled objects, static/shared libraries, plug-ins,
or precompiled headers within one binary or linked process.

A future migration requires a complete dependent recompilation: select v2 for
all dependent includes, rebuild every dependent component from source against
that choice, and remove all v1 objects and caches from that target. Do not reuse
a v1-compiled adapter or bridge, even if layouts or enum integer values appear
compatible. That future migration is not implemented here.

The runner builds each test executable using only this directory's v2
`profile_session.cpp`. Existing neighboring headers provide declarations/types;
none of their implementation files or any v1 objects are linked.

## Validation

Run `sh run_tests.sh` in this directory. It checks frozen v1 hashes, exact
header/implementation deltas and the original regression-test copy, then builds
and runs both suites independently at O0, O2 and ASan+UBSan with warnings as
errors. Frozen inputs are checked again after the runs.

- `test_session.cpp` is byte-identical to frozen v1: all 3,645 original checks,
  including its 128 synthetic rifle battles and original card regressions.
- `test_profiles.cpp` adds 9,631 checks across 136 synthetic battles: every
  rifle/saber pairing in two simultaneously active owners, foreign tickets
  before/after publication, 128 alternating-profile encounters, stale tickets,
  unsupported values, complete state preservation on rejection, unchanged
  output tickets, invalid candidate pointers, duplicate publication/completion,
  and card/progress isolation for both supported profiles.
- The total is 13,276 checks and 264 synthetic battles per build mode.

The candidates in these tests are authored synthetic ring edits. They do not
execute battle formulas, use game fixtures or prove native gameplay behavior.
ASan leak detection is disabled consistently with v1; address/undefined-behavior
checks are enabled. See `tests.log` for actual output and `validation.json` for
frozen inputs, authored-output hashes, compiler and limits. Build products live
only under ignored `.build/`.

# Shared-session GM saber adapter: pure first encounter

This is a new private prototype, with no new license grant. It borrows the one
`sfc-profile-session-v2` Lifetime and wraps the frozen `sfc-gm-saber-trial`
reader/model/cleanup implementation. There is no native bridge, guest execution,
new observation, guest-data export, storage, bootstrap or reseed implementation.
All tests use authored synthetic memory and rings.

## Supported contract

Only the existing initial, exact ordered Dra-C-to-GM encounter with manual GM
saber selection is accepted. The frozen source, actor, map, terrain, range,
resource, upgrade, prepared-result and original-commit guards are reused without
changes. The existing packet requires both possible critical results to remain
nonlethal. Spray, reference/no-draw battles, subsequent saber encounters and
new actor/terrain/HP/resource profiles remain unsupported.

The adapter is noncopyable and nonmovable. It takes no RNG input of its own:

1. On first successful admission, initialize a prospective local reader State
   from the Lifetime's **current** ring. Complete frozen eligibility checking
   before taking an opaque `gm_saber_initial_nonlethal_v1` battle ticket.
2. E0/B0/P0 retain the exact original reader sequence. P0 publishes the packet's
   prospective pair result to Lifetime once. Preparing it does not mutate either
   owner. The capability binds this adapter, Lifetime ticket, local token,
   snapshot seal, publication direction and barrier phase.
3. E1/B1/P1 retain the frozen sequence. P1 accepts the already-computed second
   result with the same ring; it neither draws nor publishes to Lifetime again.
4. Original HP/resource commit and its checked return arm cleanup. They do not
   complete the Lifetime lease. Only the frozen decoder's internally produced
   causal cleanup witness reaches local terminal and completes that lease.
5. Completion consumes this adapter permanently. Card-lease invalidation clears
   its progress-derived State and permanently invalidates even an unused
   initial-role capability. Save/Load never rearm it or reconstruct its RNG.

Every transition operates on a copy before acceptance. Rejections preserve local
State, ticket/consumption flags and Lifetime. The real native bridge must keep
the existing no-fallback/fatal policy for failures after a guest-side effect;
these host transactions cannot roll back guest stores.

## What the enclosing bridge must still prove

The pure adapter trusts the frozen reader's Source/Binding inputs. It does not
authenticate a nonzero digest or a hand-built Source. A later bridge must use
the actual frozen source verifier and exact source/table pins, and bind all new
authored components and selected native recipe. A profile enum is not eligibility
proof. No private input is read by this test suite.

The bridge must serialize callbacks and maintain native/backend/current-boundary
proof. At publication it must reprepare after the original store barrier, keep
that proof across the original result stores and acceptance, preserve the
original halfword/context flags and required GPR result transfer, and fail hard
on a post-store inconsistency. The pure API does not create that exclusion.

Cleanup reuses the unchanged scan and two-return chain through final map-script
decode. In particular, a commit tail or a final-looking decode before the right
causal phase is not completion. The legacy decoder intentionally ignores some
unrelated decodes while waiting; this adapter preserves that behavior with the
lease held, rather than treating those notifications as a cleanup receipt.

## Validation and reproduction

Run `python3 verify_components.py`, then `sh run_tests.sh`. The runner builds
only the v2 Lifetime, this adapter and the frozen saber dependencies, at O0,
O2 and ASan+UBSan with warnings as errors. It does not link any original runtime
bridge or run a game. Build products are confined to ignored `.build/`.

Each mode passes 2,809 shared-adapter checks and all 13,156 unchanged legacy
runtime-owner checks. The test includes the original test source byte-for-byte
and preserves its normal main suite. Shared tests exercise:

- Current-ring admission following a synthetic prior rifle lease; battle/card
  exclusion; source-profile rejects and complete failure invariance.
- P0-only publication, unchanged P1 ring, foreign Pending, duplicate P0/P1,
  stale P0 at the P1 barrier and a terminal Pending in a subsequent rifle lease.
- Completion-like callbacks before publication, commit endpoint mismatch,
  premature/incorrect cleanup, and the full exact cleanup chain.
- Terminal duplicate rejection, no rearm and card invalidation with no RNG
  change. A no-publication Lifetime completion explicitly rejects.

The prior/subsequent rifle leases use synthetic candidate ring edits solely to
exercise ownership boundaries. They do not prove a mixed native gameplay route.
See `tests.log`, `dependency_pins.json` and `validation.json`. ASan leak detection
is disabled, consistently with the previous suites. Dependency hashes are
reproducibility metadata, not a runtime source-authentication implementation.

## Next native step and remaining boundaries

No v1-compiled object may be linked with v2. These versions deliberately use the
same namespace/symbol/type names; apparent layout compatibility is insufficient.
Future integration must make separate migrated rifle/card sources, select the
v2 header everywhere and rebuild **every dependent translation unit**, including
their adapters, wrappers and any main/dispatcher that includes those types.
Remove old objects, libraries and precompiled-header caches from that target.
Frozen v1 sources and working binaries remain independent artifacts.

The minimum later integration is a new single dispatcher borrowing one Lifetime,
with unique profile selection followed by unchanged full guards. It must not
link the old GM bridge's private RNG owner or let failed admission silently fall
back. The common semantic hooks can route to this adapter; the rifle-only
decision/producer hooks must remain rifle-only. Bootstrap input selection and
the initial restore receipt require an explicit new recipe: the previous saber
trial used a different declared fixed test ring from the rifle bootstrap.

Native acceptance would require one authenticated test boot, one exact eligible
saber admission, P0 publication count +1, P1 +0, exact cleanup completion +1,
normal map return and unchanged original resource/result behavior. That verifies
one saber lease using the shared Lifetime. It would not establish unrestricted
reusable saber admission, real rifle-to-saber campaign reachability, reference
ownership, spray rebinding or card-load requalification. Those need separate
contracts; reference battles must never be disguised as RNG publications.

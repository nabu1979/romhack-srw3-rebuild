# Candidate boot plus ordinary SYS-card native seam

Private authored prototype; no new license grant. Existing dependency notices
remain in their original files. This is a separate target from the frozen title
probe. `native_ready=false`: no battle profile or general-play support is added.
No game/save/card/seed payload is stored in this directory. Real entropy and game
execution are reserved for the parent's bounded integration runs.

## Sole Host and card contract

`runtime_bridge.cpp` owns exactly one production Host. It does not construct a
second Session, a rifle/saber adapter, a fixture receipt, or an actor cache. The
Host allocates the authenticated existing card core before durable reservation.
All before/after/VM/boot/exit callbacks share one nonrecursive atomic exclusion
scope. The native card wrapper borrows Host::cards; it has no bootstrap API of
its own and no lazy allocation after startup.

The existing source-qualified functional seams are unchanged: before the
primary dispatch at 80069AD4, and matching return before 80069AF4's move of the
result register, each present in both overlapping generated entries. Original
instructions, delayed stores, delay slots, original writers and CPS dispatch
remain untouched. The core compares exact BOOT scripts, handlers and dispatch
tables over ten immutable spans before beginning or advancing an active card
operation. Same caller/frame/return/lineage and source guards still apply.

`card_backend.cpp` carries the neutral backend's CPU/store-callback, slice,
lockstep/replay, recording, DMA, render, exception/isolation, rewind, overlay,
capture and compiler exclusions. It preserves the exact eight card executable
ranges for interpreter-override and native-text validity checks, plus the RAM
geometry check. Rifle/saber actor and fixture source ranges are excluded because
no such owner or cache exists here. The card core's independent immutable-source
comparison remains required. Backend checks read functional inputs and never
write guest state or add a guest logger.

After actual progress apply returns successfully, or after the final successful
normal Save write, the wrapper calls Host::acknowledge_empty_caches for that exact
operation. There is nothing to invalidate in an actor/fixture cache. The existing
core still requires the correct phase, operation identity, no pending return,
and write/apply status; it holds the card lease through map-input reconstruction.
Save changes the original game's checksum/history/bookkeeping as before. The
host claim is ring continuity, not unchanged game RAM.

Every callback checks the full ring against the initial boot ring and checks
zero battle publications/completions. Successful loads advance only the card
progress generation. Save and pre-apply cancellation do not. VM notifications
allow the card phase, including the interval after progress replacement and
before reconstruction completion. Actual apply followed by an error is fatal;
it is never relabeled as cancellation or failure-atomic rollback. Process exit
with an active card lease fails with a fixed classification rather than claiming
successful completion. All fourteen prototype/bootstrap/battle/restore reject
exports remain exactly equal to the frozen title-probe versions.

## Explicit configuration and bounded native operation

Use the same five production-host source/root/policy keys plus audit, replacing
the title-probe selector with this target's mandatory selector:

- `SRW_SFC_CARD_RUNTIME=ordinary_sys_only_v1`
- `SRW_SFC_RUNTIME_MODE=ordinary_card_no_battle_v1`
- `SRW_SFC_BOOT_POLICY=reserve_warmup_plus_one_v1`
- `SRW_SFC_STATE_ROOT`: explicit private test root, current UID, owner-only
- `SRW_SFC_OWNED_ROM` and `SRW_SFC_OWNED_BOOT`: authenticated absolute source paths
- `SRW_SFC_PROFILE_OUTCOME_AUDIT=1`

Remove `SRW_SFC_TITLE_PROBE`, all old profile/fixture/card-bridge selectors,
`PSX_LOAD_SLOT` and `PSX_SRW_VISUAL_` options. Unknown protected options reject.
The existing durable boot ordering, root lease, no retry/repair/rollback and
uncertain-fsync poison remain intact. No card operation invokes reservation,
entropy, reset, reseed or a second guest boot. Snapshot/rewind blocks remain set.

The planned native acceptance scope is a copied existing valid normal SYS test
card: cold boot, title CONTINUE, map input, ordinary Save, Save-No title return,
then normal quit. Preserve the source card and all prior seed/save artifacts.
No PST restore or new battle is allowed. Only the existing supported SYS success
and exact pre-apply cancellation paths are connected. Fresh/corrupt SYS creation,
numbered progress slots, unknown callers and unsupported writes/apply routes
are not newly qualified. General normal-play battle-start coverage is still
unproven outside the known rejected hooks; a successful card run does not close
that gap or authorize user-play distribution.

Lifecycle diagnostics are fixed host counts only:

- `SRW_SFC_CARD_RUNTIME outcome=boot / guest-entry / process-exit` retains boot,
  reservation generation, entropy-request and zero battle counts.
- `SRW_SFC_CARD outcome=load_completed / save_completed / load_cancelled` retains
  completion counters and `ring_unchanged=1`, after full-ring internal checks.
- `rejected site=... reason=...; no fallback` exits 86, with no guest/PC/seed data.

The cold CONTINUE then Save plan should produce one load and one save, zero
battle publications/completions, and one guest entry. The new record does not
change during card operations. `process-exit` alone is not proof of visible map,
Save success or title return; use the normal UI/control record and exit result.

## Exact-source build recipe

```
python3 -B public/sfc-production-card-runtime/build_o2.py --verify-only
python3 -B public/sfc-production-card-runtime/build_o2.py \
  --output private/sfc-production-card-native-o2-v1
```

The builder never launches the game and requires a fresh private output path.
It uses the frozen neutral native O2 v1 as its source/object base, retaining its
original card-enabled shard122 and all original card writers. Only main is a
new copy, with the same proven once-before-label bootstrap and every-entry guard
as the title target. Nine new host TUs are compiled; ten compiles total, 31 old
host TUs removed, 458 linked objects and 448 reused objects. The complete base
source/object identities and actual compiler header closure are rechecked.

Prototype Session/endpoint symbols, hidden owners in reused objects/archives,
and test-injection exports reject. The reused card shard's only SFC card
references are the expected undefined before/after exports; final linkage must
supply both new exports. Main has exact reverse verification; retained card
seams are independently reversed/reapplied to reproduce the entire pinned shard.
Original compiler flags/local include paths and third-party notices are kept.
No frozen title-probe or neutral source/object is rewritten.

## Host/stub verification

`run_tests.sh` compiles the real new C ABI and backend with platform stubs and
only compile-time deterministic entropy, using fresh temporary roots and
read-only authenticated sources. O0/O2/ASan+UBSan each pass 293 parent assertions plus child-path checks, covering
both cold lifetimes and
Save→title→load→cancel→second load within one boot. A separate positive path
uses the planned cold CONTINUE→map→Save→title order. The helper models only
source-proven VM stack/return behavior and selected return codes; it is not a
game interpreter and contains no card-progress payload.

Negative cases include source/frame/backend/native-range failures, all eight
forced-interpreter intersections, CPU/callback and mode exclusions, old mode
selectors, null/preboot calls, repeated boot/reset, recursive callbacks, unknown
apply, bad return, battle entry during idle/card phases, restore after apply,
post-apply error and incomplete-card exit. No write callback is used by the new
code. The original reservation record remains byte-identical through card work.
A non-test production object is also compiled without running it or entropy.
Source verification pins fifteen inputs, checks fourteen unchanged reject
exports, exact native ranges and card seam restoration, and excludes prototype
headers from all nine new host TUs. Three recipe tests cover damaged seams and
synthetic compile-flag rejection. Native gameplay validation remains pending.

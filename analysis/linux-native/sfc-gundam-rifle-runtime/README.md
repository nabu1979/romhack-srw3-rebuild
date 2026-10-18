# Private fixed-fixture Gundam rifle runtime

2026-10-18. Revision3, newly authored private prototype. No new third-party license grant.
Existing dependency notices are retained. No original game payload, generated
C, RAM dump, state or asset is included here.

## Implemented scope

One player-first, stationary Gundam/Amuro rifle shot at the known map62 Dra-C,
using the independently frozen source reader, arithmetic and nonlethal owner.
It is a separate profile: `player_first_rifle_nonlethal_fixture_v1`.
The original PS1 UI, chosen actions, result HP/ammo/EN/morale/action writers and
cleanup execute normally. The original FB secondary packet stays zero.
The first profile admits only a nonlethal source resolution. A natural critical
that caps to lethal is rejected without consuming owner RNG, never rerolled.

The source path derives core725 and working-hit124. The explicitly selected
`ordinary_hits.rng` fixture resolves to a normal725 shot and enemy75HP in the
host model. This is not a claim that a game-connected battle has passed.
The SFC ring is one authoritative host owner, advances once at accepted P0,
and has no implicit seed, per-battle reset or second-direction publication.

## Fixture provenance and lifetime

The ordinary-play history is in `../gundam-fresh-phase-fixture/`. It starts with
the turn2 map, ends that phase, defends both GM battles, then enters the fresh
player phase and selects Gundam through the unit list, attack, rifle and target.
No movement menu is selected. The state is1440063 bytes with SHA256
`21dd4ed2717dbd5fd57b753d870f24a49be46cbcb71a82df229d2bcde0d69fe7`.
This bounded input history supplies a private stationary-fixture rule; general
PS1 movement eligibility is still unresolved. See `source-contract.md` for the
rejected shared-coordinate shortcut and source-owned neutral/role proof.

A successful ordinary restore must authenticate the actual accepted blob,
not a path or slot number. New additive notifications cover:

1. Staged load execution begins: invalidate prior receipt and advance generation.
2. `boot_state_load_buffer` begins: invalidate on every attempt, including rollback.
3. Full original apply succeeds: hash the still-live accepted buffer itself.
4. Final ordinary save load has passed its resume-PC gate and existing resync /
   frontend handling: verify current exact confirmation checkpoint and arm waiting.
5. Final failure: invalidate after any rollback.

Only the exact original52/sub0 owner may continue. Its original5007 result
keeps waiting,5003 starts once,5005 or any unexpected result/owner invalidates.
Any further52 decision while starting invalidates, including a second Circle
or a return to no-input waiting. Admission consumes that generation once at
exact89/04. No extra input getter, guest logger or script call is introduced.

The source-bound fixed script path from that Circle goes to the calculation
caller; the exact source script area, dispatch and relevant native closure are
checked. New checkpoints are current live reads, not replayed save-time values.
All actual restore callbacks run at original CPU/scheduler boundaries. Main's
session reboot and rollback-loaded notifications must separately invalidate.
Do not invalidate from ordinary disk-load frontend reanchor or pause/resume.
After owner admission, save/rewind stay blocked; a restore/reset reaching the
adapter is a fatal unsupported lifetime change. A transaction codec is absent.

## Current-reader and original-write contract

`runtime_reader.cpp` bounds 2MiB RAM reads, checks exact scene/actor/row/action,
source roots and disjoint rows/resources/stack/descriptors, neutral raw fields,
current levels/morale/upgrades/ammo/range/environment, direct pilot/link graph,
and source-bound native caller, VM prefix and prepared identity at actual seams.
Both source capabilities are zero. Current raw neutrality and the fresh-phase
role continuity are separate from source initial-role projection metadata.
The SFC enemy critical projection0100 is preserved through directional-v2.

E0, B0, P0, E1 and the restored producer return are distinct. FB does not create
B1/P1 or a selected enemy weapon. Only the actual player rifle is inspected for
prepared weapon attributes and original special/absorption exclusions.
All four original descriptors' EN/special costs must remain zero. No host
builder is reentered merely to inspect its output.

Publication writes only the checked primary flags through the original halfword
accessor and supplies S2. Both original display/commit halfword stores remain.
The original unique commit must produce enemy75 on the ordinary-hit fixture,
playerHP unchanged, EN unchanged, current rifle ammo minus one, all other bound
literal resource cells unchanged, original morale delta and actionbit OR.
Post-commit identity checks permit the original HP/ammo/morale/level/experience
changes instead of comparing entire old records. Cleanup requires original
removal-scan return, inner08 return and outer08 return with exact causal VM
landmarks; nonlethal current identity/alive and no pending retirement are checked.

`runtime_bridge.cpp` owns one State and FixtureGate, verifies source once, and
serializes entry. The backend rejects precise/interpreter overlap, dirty native
ranges, replay/recording/overlay/compiler/capture modes, DMA/render reentry,
exception/isolate state and rewind. No automatic fallback is allowed after a
boundary failure. Host failures use fixed site/reason text. Optional successful
output has only admitted/cleanup-completed host counters.

## Preparation and build handoff

`prepare_runtime.py` reuses the hash-checked authored splice/source verifier,
renaming only its authored additions after exact original-byte roundtrip. It
adds producer-return and original52-decision seams. Original delay slots,
deferred cycle flushes, interrupt checks, stores and returns remain intact.

With `--boot ORIGINAL_UI_BOOT --generated ORIGINAL_GENERATED_DIRECTORY
--runtime ORIGINAL_RUNTIME_SRC` and no output option, verification is read-only.
`--output-dir NEW_PRIVATE_DIRECTORY` creates five separate game C copies,
`boot_state.c`, `savestate.c`, `rifle-trial.cmake` and a metadata manifest.
The destination must be new and below this workspace's private root. It never
installs, builds or runs the game. Current authored dependencies and the compiled
binding digests must match `dependency_pins.json` before preparation.

The parent selects all five shards and both restore copies and adds the17
listed host translation units. Main reset wiring is parent-owned. Do not combine
with other SFC-owner bridges. These copies are based on original generated C;
they do not merge prior visual-skip notifications in overlapping shards. A
combined visual-skip build requires its own additive-recipe validation.

The fixed runtime also requires a fresh process configured with
`runtime.overlay_cache=false`. The original true setting initializes an active
overlay loader even when automatic compilation is disabled, and is rejected.
Use the parent-authored same-directory static-only config copy, preserving its
relative paths. See `source-contract.md` for the two preserved failed v1 runs.

Required explicit environment:

- `SRW_SFC_GUNDAM_RIFLE_TRIAL=player_first_rifle_nonlethal_fixture_v1`
- `SRW_SFC_OWNED_ROM`, `SRW_SFC_OWNED_BOOT`: the authenticated private inputs
- `SRW_SFC_OWNED_RNG_FIXTURE`: an explicit valid ring fixture
- Optional `SRW_SFC_RIFLE_OUTCOME_AUDIT=1`: fixed host completion counters only

The original source/state identities and all authored dependencies are pinned.
Bindings cover the actual source identities, verified original source recipe,
current authored reader/owner/arithmetic code and fixture provenance. A nonzero
caller-supplied arbitrary digest is not substituted for those checks.

## Validation boundary

`run_tests.sh ORIGINAL_SFC UI_BOOT FRESH_CHECKPOINT` tests authored code at
O0, O2 and ASan+UBSan. The reader test reads original inputs and the approved
save format, then constructs synthetic callsite RAM in host memory only.
The bridge test links the real authored bridge against synthetic host APIs and
checks actual accepted-blob hashing, checkpoint/decision lifetime and backend
rejections. Neither runs original game code. Python tests verify the full-source
pins, additive roundtrip, hook set, delay/flush/interrupt placement and restore
ordering, also under `python -O`. Prepared C copies receive syntax-only checks.

Revision2 corrects two source-writer-proved prepared fields: rifle selector
bit8 is1 and +39 is source byte2 low6=0. It independently verifies live lower /
upper range1/4, preserves primary context0 and absorption bit9=1, and adds
selected-record live source bindings. `test_writer_fields.py` verifies the
original transfer instructions separately from the authored C++ reader and
constructs no guest execution. The complete field table is in
`source-contract.md`. Only fixed Error enum names augment failed-boundary
messages; success output is unchanged.

Revision3 additionally brackets the original post-action header update using
three existing VM notifications. It requires the exact player-selected route
and branch inputs, then accepts only the source-derived player header change
0F001406 to0B001406 and map flags OR08000000 after the original commit. Enemy
identity is unchanged. Admission and pre-action checks retain the old exact
header; scan requires all three ordered receipts. Unknown bits, actors,
missing/reordered/repeated receipts reject without changing owner or RNG.
Original scripts/helpers remain responsible for every guest write. No new
notification or log is added. `test_cleanup_fields.py` checks the independent
source instruction/record path, and the host fixture derives the writer masks
from authenticated BOOT instruction fields.

Native reachability, real original endpoint/cleanup and final display remain
parent-owned validation. They are not inferred from host test success.

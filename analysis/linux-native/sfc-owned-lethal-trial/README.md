# Two-owned-battle lethal trial: isolated connection contract

Experimental connection source with synthetic/static validation and bounded
parent-run x86_64 nonlethal/counterkill results. Initial
parent-run connections failed closed at the cleanup stack guard; the source
correction and its validation are recorded in `cleanup-return-audit.md`. Existing
`sfc-owned-trial` fixture-v1, its source preparation and results remain unchanged.
No new license grant, guest logger, Redux run, ROM/save edit or original
generated-source edit is part of this authored-source work. Native gameplay
results below were obtained separately by the parent through ordinary controls. The opt-in preparation
command can emit additive shard copies only into a new private directory.

## Scope and route decision

The proposed new opt-in is explicitly **mixed-reference experimental**: at
most two SFC-owned battles for the pinned ordered Dra-C/soldier → GM/Hayato
pair; other positively identified actor pairs use the original PS1 reference
route. This is an experiment for reachability/connection, not a complete SFC
campaign or a product fallback policy. The opt-in and rule/source binding must
be distinct from fixture-v1. Never enable both trial bridges in one build.

Classify actors before testing weapon/HP/status eligibility and before any
owned publication. A target actor/slot identity mismatch, reversed fixed pair,
unreadable classification, target eligibility failure (including the first
battle), source/frame failure or failure after owned admission is fatal.
**None can select reference as recovery.** An unrelated, valid actor pair can
use reference only while no owned transaction is active and the explicit
experimental policy is present. Its route/token remains latched through the
original commit and subsequent normal-script return; later hooks must not
reclassify it from mutable globals.

Reference battles do not advance the independent owned SFC RNG or ticket.
They retain the original PS1 RNG and every original calculation/commit. They
may affect a fixed actor or global morale; record that provenance in bounded
host state, not a new guest logger. A later fresh capture is therefore not
claimed to arise solely from the previous owned battle. Unknown special
dispatch/return paths remain unsupported, not silently completed.

The implemented first runtime domain is narrower than the value model:
owned results may be nonlethal or counter-kill of the enemy Dra-C; allied
first-kill is rejected before publication. Reference battles must use this
ordinary script, positive HP, one pilot per robot with nextFF, no linked/mapflag4
substitution and neutral supported status. Reference kill8/special result flags
are rejected before the original commit; reference HP0 at commit finish is also
rejected. Other reference death scripts are not declared supported.

## Owned admission and completion

1. Read current HP, unchanged maximum HP, both live morales and selected GM
   ammunition at each target admission. Keep the exact mapping, level,
   weapon/mount, terrain, zero EN-cost, neutral status and no-link/mapflag4
   constraints. Preserve the full initial fixture eligibility on owned battle
   1. The proposed battle-2 envelope is positive HP up to fixed maximum,
   morale100..102, selected finite ammo1..8, EN91|96/80 and only the
   source-proved readiness/palette header26 variation; carrier flag2 remains
   excluded. See `admission-turn-audit.md`. Leaving this domain is a rejection,
   never permission to broaden the profile or change a save.
2. Derive the fixed actors from the existing pinned source reader, replace
   only each actor's selected morale with the captured live value, and call
   the existing source/core preparation again. Never reuse325/357 or PS1
   prepared damage. Bind the fresh raw capture and source-derived inputs to
   the new monotonic ticket and caller frame.
3. `sfc-lethal-contract::prepare` computes both ordered packets from the
   retained RNG. First kill still has two packets and both draw histories.
   P0 commits the full after-RNG once; P1 only supplies the cached result.
   No RNG reseeding, stage/ticket reset, absent counter or synthetic miss.
4. Preserve the original publication stores, descriptor builders and
   post-generation result normalization. Keep generated flags separate from
   commit flags; after first kill only reverse result kill8 is cleared.
   At commit entry check normalized result flags, durable `+2` damage and
   admitted raw HP. At commit finish check projected HP and the original
   frame/latched return. No host HP/ammo/EN/death writer is introduced.
5. Extend the pinned native commit interval957A8/0604 to957A8/09F8, including
   the complete95DAC kill helper and continuation dispatch. The existing six
   semantic sites remain resolution/commit sites. Reference calculations
   additionally require their original PS1 helper closure, since those paths
   are no longer bypassed; the old owned-only coverage is not sufficient proof.
6. A95DA4 commit-tail return is **not normal-script cleanup completion**.
   Subdispatcher93528/93530 returns to69AF4, where V0=6001 enters further VM
   dispatch. Keep the transaction in an awaiting-cleanup state. Only a
   separately source-proved normal-script boundary may permit the next
   admission or declare terminal completion. A killed actor also requires
   the original dead-unit/script cleanup evidence, not just raw HP0.
7. After verified cleanup, retain the owner RNG/ticket history and admit a
   new token only if fewer than two owned battles completed and both fixed
   actors remain eligible. Finish the bounded trial after battle2 or earlier
   fixed-actor death. The separate v4 option below permits one checked reference
   after enemy counterkill. Save/rewind/active restore remain blocked throughout.

## Review gates before a runtime connection

- Pure tests must reject target-to-reference fallback, active-route changes,
  stale/duplicate tokens, wrong publication order, duplicate RNG consumption,
  invalid second-packet admission, stale live morale/ammo, generated-vs-commit
  flag confusion, and completion before normal-script/dead-unit proof.
- Source preparation must pin unchanged normalization/death/return code,
  native closure and every new semantic continuation. No injected guest logger
  or automatic save repair is permitted.
- Runtime review must distinguish packet publication, original actor commit,
  VM return decoding, actual death cleanup and normal map/script resumption.
  Only the last proved boundary enables a second owned encounter.
- Parent run006 reached the second fixed-pair prompt by normal controls, but
  admission rejected before publication. See `admission-turn-audit.md` for the
  classification-only revision, current-energy proposal, and one-time seeds.
  Run009 subsequently proved two owned nonlethal completions through the
  opt-in host outcome checks. Run010 then proved the fixed enemy counterkill
  and original causal cleanup, as described below.
  The previously hypothetical route below requires fresh current-state checks.
  The `(86,575)` enemy/ally HP endpoint from an ordinary first attack and a
  critical counter is an enemy-counterkill candidate: if both morales become
  101 and the next exchange has ordinary hits, fresh calculation gives
  `(0,247)`. Actual live HP/morale/ammo must still pass admission. The earlier
  `(86,250)` two-critical candidate is unsuitable for a subsequent first hit:
  that kills the allied GM first and is rejected by this runtime profile.

Detailed established lethal semantics remain in
[`../lethal-exchange-design`](../lethal-exchange-design/README.md) and the
reusable value component in [`../sfc-lethal-contract`](../sfc-lethal-contract/README.md).

## Current evidence and deliverable

`trial_model.hpp/.cpp` is the pure admission/route/packet/commit model.
`runtime_owner.hpp/.cpp` provides fresh read-only RAM capture, prepared/frame
checks and the original-commit lifecycle. `cleanup_guard.hpp/.cpp` creates a
token-bound witness only after the original removal scan, specific inner08 pop,
its inner return decode, the later outer08 pop, and outer opcode decode.
`runtime_bridge.cpp` binds these to11 semantic hooks,
loads verified source inputs, retains one owner RNG, and performs only the
already-reviewed packet publication write/GPR update. Fatal rejections use a
bounded error message. A separately enabled host outcome summary is described
below; default operation adds no successful-boundary messages.

The `runtime_connection_ready=false` constant/report is validation metadata,
not a compile or execution switch. Its legacy false value is not a current
test-result summary: run009/010 establish the bounded nonlethal/counterkill
connections below. It does not enable broader inputs or future encounters. There is
no unconditional compile stop. The tests use
synthetic memory/source values; they do not execute generated game code.

[`cleanup-return-audit.md`](cleanup-return-audit.md) identifies the original
normal-script continuation and death-specific boundaries. A read-only parser
of the already-existing normal Linux state proves the copied title/cache hook
matches its pinned BOOT carrier exactly; hashes and structural metadata are in
`saved-cleanup-evidence.json`. The existing interpreter fallback is in scope.
A separate profile with overlays disabled plus existing loader-state checks
can make that backend selection explicit without changing owned native ranges
or the normal package configuration. Enemy-only death and allied first-kill
cleanup are separate review gates. The implemented enemy-only completion guard
makes nested-script reachability a pending condition, never an assumed success.
Its terminal boundary is calling-script opcode decode, not completed execution
of that next opcode or confirmed map-UI interactivity.

## Dedicated preparation/build handoff

Run `prepare_lethal_source.py` with `--boot`, `--shard122`, `--shard133`,
`--shard136`, `--shard137`, and `--dispatch` naming the untouched pinned private
inputs. `--verify-only` checks all proposed splices in memory. To prepare source,
instead pass `--components-root` naming `public` and `--output-dir` naming a
nonexistent directory beneath the project's `private` directory. The command
emits four additive shard copies, `lethal-trial.cmake`, and a manifest; it never
installs them or modifies the original input files.

Select all four prepared shards in a separate build and include that private
CMake fragment after `psx-runtime` exists. Do not combine the fixture-v1 bridge
with this bridge. It names 13 host sources and explicitly includes the new
trial/contract and every component include directory. Use a copied game profile
with `[runtime] overlay_cache=false`
and empty/omitted `overlay_autocompile_cmd` and `_tcc`; put the trial binary in
its own directory with a new empty `cache`. The normal package profile remains
unchanged. Backend guards also verify loader/capture/compiler inactivity with
existing read-only APIs, rather than trusting an empty directory alone.

Enable with `SRW_SFC_OWNED_LETHAL_TRIAL=experimental-two-owned-enemy-v1` and leave
`SRW_SFC_OWNED_TRIAL` unset. Supply the verified existing `SRW_SFC_OWNED_ROM`,
`SRW_SFC_OWNED_BOOT` and explicit `SRW_SFC_OWNED_RNG_FIXTURE`. The fixture is a
one-time test seed loaded at first admission; no per-battle reset occurs. This
does not establish a campaign seed policy. Load the unchanged approved initial
state before admission using normal permitted controls; no save rewriting is
provided or needed by this code.

### Optional host outcome verification (v3)

Set `SRW_SFC_LETHAL_OUTCOME_AUDIT=1` before launching the dedicated trial to
emit one line after each successful admission and one after each verified
causal cleanup. The only fields are event, route (`owned`/`reference`),
`owned_completed`, `reference_completed`, and `cleanup_completed`. Unset/empty
keeps this off. Other option values fail closed during initial loading.

`lifecycle_outcome.hpp` reads existing host model state only. At admission,
all earlier epochs completed, so successful cleanup count is `last_epoch-1`;
after cleanup it is `last_epoch`. Subtracting `owned_completed` gives completed
references. No new counter, guest read, actor ID, HP/EN/RNG/PC dump, input
observer, seed reset or altered route is introduced. A cleanup message appears
only after `complete_cleanup` succeeds; an admission message is not a completion
claim. Two-owned success requires `cleanup-completed route=owned` with
`owned_completed=2`. Same-named enemy graphics cannot establish that outcome.

Run008 reached later same-named Dra-C prompts without fatal errors, but its
screenshots/log do not identify the route. The displayed enemy damage326 is
incompatible with the admitted fixed pair's source-derived ordinary counter
damage at allowed morales. See `admission-turn-audit.md`; do not call this
second-owned success pending explicit host outcome evidence.

Run009 supplies that separate evidence: the unchanged v3 bridge reported
owned cleanup1, reference cleanup1, then owned cleanup2 (three successful
causal cleanups total), and the parent exited normally. It used the
`miss_then_ordinary` fixture and does not exercise enemy death. Run008's
individual screenshots remain insufficient to assign its route retrospectively.

### Native enemy-counterkill result (run010)

[`native-counterkill-validation.json`](native-counterkill-validation.json)
records the x86_64 O2 v3 binary, source, fixture and existing evidence hashes.
Using ordinary controls and the one-time synthetic counterkill seed, the parent
completed owned1, reference1 and owned2, with three checked causal cleanups and
exit0. Before owned2 the UI showed enemy443 HP/96 EN and GM564 HP/80 EN,
both morale101, with GM Beam spray gun selected.

Pinned-source recalculation predicts enemy ordinary damage328 and GM critical
damage722 capped to enemy443 HP: result flags3/14 and final HP0/236. This was
not inferred from the next enemy's displayed474 HP. The existing runtime guard
requires the exact result records and HP endpoint, then the original removal
scan must remove exactly the fixed dead enemy and clear its robot/pilot IDs.
The token-bound inner/outer VM returns must complete before the owned2 success
count is emitted. The later UI independently showed GM236 HP and morale106.

This establishes fixed-pair enemy counterkill plus original normal-script
cleanup in the dedicated profile, with the hash-bound title interpreter
interval still explicit. It does not establish allied death, reference death,
arbitrary actor mapping, production RNG, or an unrestricted campaign. V3 is
terminal after this outcome; a subsequent combat admission is still rejected.

The next minimal extension is a separately opted-in **single nonlethal PS1
reference encounter after verified enemy death**. It must retain the removed
enemy's checked identity/tombstone, keep the owned RNG/ticket unchanged, check
the next original calculation/commit/cleanup, and reject reference death or
unknown paths. Merely clearing terminal state, skipping all hooks, or claiming
the dead fixed pair is alive would invalidate the established safety contract.

### Single post-counterkill reference option (v4)

Set `SRW_SFC_OWNED_LETHAL_TRIAL=experimental-two-owned-enemy-reference-once-v1`
from launch to select the separate rule binding. The old exact option retains
its previous terminal behavior. Missing, unknown or changed options after
initialization fail closed; neither option can recover from failed eligibility.
The original actor/weapon/domain guards, two-owned budget, one-time seed and
source-derived packets are unchanged.

Only a successfully completed owned enemy-counterkill may enable the next
**single nonlethal original-PS1 reference encounter**. Completion atomically
retains the cleanup token, rule/source binding, after-RNG, table roots and the
exact removed enemy record addresses. It never clears the historical death
terminal, creates another owned ticket, resets the RNG, or claims both fixed
actors are alive. The next pair must classify as reference and must not touch
the retired enemy's slot or row.

The read-only guard requires that enemy's unit remain absent with HP0 and
cleared robot/pilot IDs, while the fixed GM remains present with positive HP.
It binds the retired record bytes through original calculation and commit entry,
checks GM again before original commit even when GM is outside the reference
pair, and rechecks the receipt/GM at every cleanup hook including waiting
opcode/pop paths. Fresh later GM HP/morale are allowed on reference paths;
there is no substitution of earlier owned values. Reference kill8/special
results, HP0, identity/root drift, unknown cleanup and missing receipts reject.

Both original VM returns must complete again. The reference witness explicitly
says the previously retired enemy remains removed; it does not manufacture a
new death or set `fixed_pair_alive=true`. Success consumes the one-reference
budget and retains the terminal state. A further combat admission is rejected.
On the proposed two-owned/one-intervening-reference route, the existing optional
host summary will then show `route=reference owned_completed=2
reference_completed=2 cleanup_completed=4`. Admission alone is insufficient.

This v4 continuation is pure/static-tested; actual normal-UI continuation
remains pending. The protected run010 v3 result above is independent evidence
for enemy removal, not a claim that v4 has run. The dedicated build keeps the
same four prepared shards, 13 sources and 10 include directories. Incremental
rebuilds need `runtime_bridge.cpp`, `runtime_owner.cpp`, `trial_model.cpp`, and
`cleanup_guard.cpp`; no shard splice changes are required.

A distinct private one-time seed for that next experiment has SHA256
`6a086f38afeedf2bf78067114eb3f8081400042e05c88b0e74aef2954a5d5266`.
Pure evaluation gives first enemy miss/GM ordinary hit (HP443/900), then enemy
miss/GM critical. If second live HP is443/564 with both morale101, the endpoint
is0/564, with RNG byte pointer0→6→12. The full allowed morale grid gives GM
critical damage708..736; actual second enemy HP≤708 and positive GM HP suffice
for that owned counterkill. Original-reference damage before or afterward is
not predicted by this seed; its own nonlethal guards still decide acceptance.
The run010 seed and original save are preserved.

`run_tests.sh` compiles/runs the model, causal guard, raw adapter and real bridge
with host API stubs at O0/O2, then checks source-splice regressions. Optional
`SANITIZE=1` repeats the C++ tests with ASan/UBSan. In this ptrace executor use
`ASAN_OPTIONS=detect_leaks=0`; no LeakSanitizer result is claimed.

## Native v4 continuation result

The 2026-10-18 x86-64 run011 completed two owned encounters, two explicit PS1 reference encounters, and four causal cleanups. After the fixed enemy counterkill, the single permitted nonlethal reference completed and the map was restored; the process exited0. See native-terminal-reference-validation.json. This closes the bounded post-death continuation test, not campaign-wide ownership.

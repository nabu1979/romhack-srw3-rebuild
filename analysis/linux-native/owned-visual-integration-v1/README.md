# Combined SFC-owned ordinary exchange and scoped visual wait

Private development recipe, 2026-10-18. This composes the frozen SFC owned-v4
six-site trial with the existing visual admission-v3 / wait-v3 O2 implementation.
No new combat profile, result acceptance, RNG seed policy or runtime optimization
is introduced. Original binaries and generated inputs remain unchanged.

## Implementation

`prepare_combined.py` verifies 49 authored dependencies and both original source
preparation chains. It merges insertions in original byte coordinates and emits
only two shards in a new private directory. Shared commit entry and normal tail
both run the SFC guard/transition before the visual notification. Original slice
checks, register restoration, delay slot, cycle flush, IRQ check, stores and CPS
handoff remain in place. Removing either feature's additions exactly recreates
the other frozen prepared shard. See `../owned-visual-integration-design/`.

The primary result must still be 3 and secondary exactly 0/2/6. Existing
ordinary_hits (3/2, 325/357) is the positive combined fixture. Existing
both_critical (7/6) and both_miss (1/0) remain outside visual admission because
of the unchanged primary guard. The SFC calculations themselves still support
their original fixed-domain fixtures; this combination does not claim visual
suppression for those two fixtures.

SFC admission sets the original save/rewind title blockers. They stay set after
SFC stage 9 and after visual normal-end/cancel. The visual bridge does not reset
SFC ownership or RNG. Its host begin occurs only later, at the existing70/05
animation boundary, after the pair has been published. The SFC normal commit
finish checks original endpoints and sealed RNG before visual normal-end emits
its success and resumes presentation. SFC rejection retains exit 86/no fallback.
A visual cancellation can restore output while SFC continues its original
owned commit. This is still a single admitted SFC exchange, not campaign support.

## Preparation and build

From the project root, with absent destinations:

```sh
python3 public/owned-visual-integration-v1/prepare_combined.py \
  --generated private/project/generated \
  --boot private/project/disc/SLPS_025.30 \
  --output private/owned-visual-prepared-v1 --private-root private
python3 public/owned-visual-integration-v1/build_o2.py \
  --prepared private/owned-visual-prepared-v1 \
  --output private/owned-visual-native-o2-v1
```

Omit output/private-root to verify preparation in memory. Build uses the frozen
wait-v3 object map: 13 new O2 compilations, 447 reused objects, 2 replacements and
11 SFC additions, 460 linked objects. No runtime translation unit is changed or
recompiled. New include roots precede original fallbacks. The exact commands,
460-row object map and all protected source/object/binary hashes are saved in
the private build. `build-validation.json` records the successful isolated link.

Eight source/composition tests pass, including source restoration, shared hook
order, dependency mismatch, missing tail, malformed visual insertion and
invalid output destinations. These are source tests, not synthetic gameplay or
architectural-equivalence tests. The compiler accepted both actual combined
shards and all unchanged SFC components under O2. Run the source tests with:

```sh
python3 public/owned-visual-integration-v1/test_prepare.py
```

## Fixed normal-control comparison

`run_trial.py` pins the combined binary, original slot7 and existing ordinary-hit
synthetic RNG fixture. Each invocation uses its own copied state and process.
Only savestate-load before admission, ordinary button input, composed
present-shot/sequence and quit are permitted. No raw guest read, debugger probe,
profiler or new observation hook is enabled.

The no-Square control uses the original confirmation button (active-low 57343)
for one frame. The skip run uses one-frame Square (32767), with no pad identity
or connected override. This is an intentional input difference to exercise the
feature, not an assertion of bit-identical controller histories. Existing host
lifecycle audit stages the pending composed screenshot only after begin. Both
runs require the same two SFC publications and one original commit completion.
The Square run additionally requires begin 1/end 1/cancel 0, wait applications > 0
and held/resumed actual presentation. The harness waits 15 seconds after normal
commit before its completion screenshot; the actual picture must also be reviewed
for the next response prompt. Exit 0 alone never proves this visual outcome.

```sh
python3 public/owned-visual-integration-v1/run_trial.py \
  --binary private/owned-visual-native-o2-v1/SRW3_UI_Native_Prototype \
  --run private/owned-visual-normal001 --port 4520
python3 public/owned-visual-integration-v1/run_trial.py \
  --binary private/owned-visual-native-o2-v1/SRW3_UI_Native_Prototype \
  --run private/owned-visual-square001 --port 4521 --square
```

These commands use dummy SDL video/audio and the existing local assets. They
are not a physical handheld or audible-cleanup test. Preserve failed trials;
do not repeat or broaden guards merely to extract a successful case.

## RNG and cleanup evidence boundary

The ordinary fixture's initial SHA is 79d2adc7a24d7d900a9062836bc03919103641075c2c17cf217ddbb9ad3553e7.
The existing pure fixture expects final RNG pointer 8. Identical initial wire and
source-derived deterministic two-packet resolution establish the same after-state.
At normal commit entry/finish, the existing SFC owner validates the sealed pair,
committed after-state and unchanged RNG; the successful completion line is
conditional on those checks. There is no new final RNG dump or runtime RNG hash.
This is source-backed runtime-contract evidence, not a directly sampled final
memory comparison. It concerns SFC authoritative RNG only; PS1 visual/FX random
history is not claimed equal.

Normal finish validates original HP endpoints, selected result flags/damage,
zero-cost EN inputs, map bits and restored frame. Visual end preserves canonical
SPU progress and flushes its host output queues using the frozen implementation.
No CD/XA input queue or GPU command is discarded. Audible residual/driver output
remains untested. Complete loaded-script branch termination, exact writer counts,
save serialization, a second owned battle and broad title support remain open.

## Paired native result

Both authorized trials completed with exit 0. The unchanged SFC implementation
published direction 0 flags 3/damage 325 and direction 1 flags 2/damage 357 in
each process, followed by exactly one original commit-tail completion and no
owned rejection. The ordinary confirmation did not begin a visual scope. The
Square trial had begin 1/normal-end 1/cancel 0 and 128,511 wait applications. Its
composed presentation request stayed at sequence 1 while active, completed at
sequence 2 after normal end, and another ordinary presentation completed at
sequence 3. The existing SFC commit completion preceded visual normal end.

Both reviewed final images show the next counterattack prompt, GM HP 575/900 and
EN 80/80. The full upper status area and menu are pixel-identical. The complete
images differ in 2,255 pixels within the map-unit area (447,265)-(515,337), so
full-image equality is not claimed. Initial screenshots are byte-identical;
immediate post-commit screenshots were sampled at different presentation phases
and are not a synchronization/equivalence test.

The quit request returned the existing busy response in both processes; both
subsequently exited normally with code 0 without forced termination. All inputs
were still unchanged in the post-trial check at 17:31:15 UTC. See
`native-validation.json` for hashes, fixed summaries and evidence boundaries.
This pair establishes the combined fixed ordinary-hit trial, not campaign-wide
integration, broad visual-branch coverage or a measured speedup.

## Subsequent shared-source change and reproduction

After both trials, a separate parent-owned profile-2 change updated the shared
resolution-kernel `.cpp` and `.hpp`. This binary and its dependency pins retain
the old source hashes. The current shared-source recipe/test correctly refuses
that mismatch; do not repin this historical result to the newer source.

Both old files match the existing private lethal-v4 source snapshot. All 49
pinned dependencies plus this preparer and dependency manifest were copied by
hash into `private/owned-visual-reproduction-v1`. Running that copied preparer
against the unchanged original BOOT/generated inputs recreates both combined
shards and the manifest byte-for-byte. `snapshot-reproduction.json` records
each copied source and hash. The compiler build was not repeated from this
snapshot; the successful build and trials above retain their original evidence.
All 449 reused original objects, 228 runtime headers, original binaries and
slot 7 remain unchanged. The shared-source change is explicitly separated from
the previously built executable, rather than silently accepted by this recipe.

Verify the old source preparation without rewriting current shared files:

```sh
python3 private/owned-visual-reproduction-v1/public/owned-visual-integration-v1/prepare_combined.py \
  --generated private/project/generated --boot private/project/disc/SLPS_025.30
```

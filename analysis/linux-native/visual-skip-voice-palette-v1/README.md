# Voice omission plus four-pass palette: isolated composition

2026-10-19 UTC. Authored fixed-fixture experiment. The frozen voice-omit candidate and earlier palette experiment remain unchanged. This package stores no game bytes or generated game C. New private data is reconstructed from authenticated existing private assets.

## Why these two changes can compose

The palette change only retimes the already-retained finite tasks: 19/11 ordinary task passes become four/four. All 32 E1 calls per task, their order, counters, signal31 acknowledgment, retirement and body layout remain. Exactly two replacement bytes change in each main image. The original main and original asset arrays remain untouched.

The four-pass lower bound follows the original intro contract, independent of elapsed voice time. After helper6 consumes signal0, reachable active intro positions have already passed source7/6/5/4. Four complete task walks cover the remaining source4 write, display-flag clear and F6 waiting position even in the worst case and either task-record order. The next VM acknowledgment cannot precede completion of that fourth walk. An unreachable before-source7 position would need a fifth pass; it is not silently admitted.

Voice omission changes only a bounded future new-request edge. It keeps the original text pointer advancement, stages, genuine FF, signal ownership and complete task walks. Thus it does not weaken the palette barrier. Palette retiming creates no request and does not alter the text/voice producer. Both still depend on the existing no-recursive-VM, stable source/no-alias, quiet-entry, original cleanup and owner contracts.

This is structural compatibility, not a claim that timing savings add. The earlier palette-only trial showed no speed benefit.

## Immutable choice and ownership

The new exact opt-in is `PSX_SRW_SEMANTIC_PALETTE4=fixture-v1`. A cached process-lifetime boolean selects static private four-pass arrays. Off selects the existing semantic replacement arrays, never the full original animation. Both installation and `held_assets()` use the same choice. No runtime option switch can change an installed image's expected bytes.

The original owner copies the chosen replacement into `owned_`, authenticates all original bytes before write, and restores its independent original backup. Host pointers to the selection do not outlive installation as mutable data. Foreign-write and ownership failures still stop rather than fall back after a partial change. No shared-header ABI or second translation-unit definition changes.

A single fixed host notice is printed only after a successful selected installation: `[srw-semantic-palette4] installed=1`. It contains no guest data and is not a new observer. Native voice omission, original audio settings, all actual requests, genuine text completion, 61/09, 70/0F and later cleanup are inherited unchanged.

## Verification and build

`prepare.py` reconstructs the prior exact four-byte transformation using its frozen assembler/review, emits two small private files, and proves exact inverse recovery of the voice adapter. `test_prepare.py` checks reconstructed effects/order/end fields, the four-task-walk barrier, the actual constexpr selector with original Owner installation/restoration and foreign-write failure, and exact-option immutability. It uses synthetic proof booleans and does not certify live admission or complete device equivalence.

Only `semantic_runtime.cpp` is rebuilt at O2. The previous new shard158 and 467 other objects are reused, for 468 reused and 469 linked. Existing runtime headers and resources stay unchanged. Build output is a fresh `/tmp/srw-voice-palette-*` directory because workspace capacity is limited. A verified private compressed archive is retained after completion; no original object or binary is deleted.

The completed comparison uses the same new binary and existing fixed copied-slot7 ordinary controls, voice omission on in both cases, and palette off/on sequentially. The normal no-Square trial must still have no semantic/visual installation. Only existing lifecycle/outcome counts, one fixed installation notice, host endpoint CPU measurements and normal composed images are used. No additional guest-value logging or per-call clocks are introduced.

## Completed same-binary native result

All three sequential trials passed: normal with both options requested, Square with voice omission on/palette off, and Square with both on. Normal installed neither feature. Each Square trial had begin1/normal_end1/cancel0, all five semantic milestones, four omitted future voices, original SFC325/357, one original commit, presentation hold/resume and exit0. Only palette ON emitted its one successful installation notice.

In this single pair, OFF measured 3.988 seconds wall / 4.05 seconds all-thread process CPU; ON measured 3.774 seconds / 3.82 seconds. The observed difference is approximately 0.215 seconds wall and 0.23 seconds CPU. Endpoint reads use 50/100 ms polling and 10 ms CPU resolution; a single sequential pair does not establish a stable improvement. Do not add this difference or a percentage to savings from other experiments. Wait applications changed 62,287 to 57,770, which is a count, not a CPU fraction.

All three composed images (before, resumed, completed) were RGB byte-identical between the two Square modes. The normal trial's immediate-after image differed only in the enemy-ship animation region; its before and completed images matched. All stats regions matched, and the completed normal menu showed GM HP575/900 EN80/80. No whole architectural guest-state equality is claimed.

Original device/resource handling and original audio settings remain intact. Actual FF, 61/09, 70/0F and the original audio-cleanup milestone completed. Dummy audio still leaves listening validation open. All 1,631 protected inputs, the new binary and its copied resources were rechecked after the trials.

## Exact local commands

From the repository root, use fresh output/run names and unused ports:

```
python3 public/visual-skip-voice-palette-v1/prepare.py --output "$PWD/private/voice-palette-fresh-source"
python3 public/visual-skip-voice-palette-v1/test_prepare.py --prepared "$PWD/private/voice-palette-fresh-source"
python3 public/visual-skip-voice-palette-v1/build_o2.py --prepared "$PWD/private/voice-palette-fresh-source" --output /tmp/srw-voice-palette-fresh-native
python3 public/visual-skip-voice-palette-v1/run_trial.py --binary /tmp/srw-voice-palette-native-o2-v1/SRW3_UI_Native_Prototype --run "$PWD/private/voice-palette-fresh-normal" --port 4564
python3 public/visual-skip-voice-palette-v1/run_trial.py --binary /tmp/srw-voice-palette-native-o2-v1/SRW3_UI_Native_Prototype --run "$PWD/private/voice-palette-fresh-off" --port 4565 --square --palette-off
python3 public/visual-skip-voice-palette-v1/run_trial.py --binary /tmp/srw-voice-palette-native-o2-v1/SRW3_UI_Native_Prototype --run "$PWD/private/voice-palette-fresh-on" --port 4566 --square
```

The harness pins the tested binary hash. A newly path-dependent rebuild must be reviewed before changing that identity. `collect_validation.py` reads the completed named trials without running a guest. `archive_build.py` stores a completed temporary build as a fresh private archive, actually restores all its regular files into another fresh temporary directory, and compares every hash without deleting any source/output. Archive details are in `archive-validation.json`; the private archive is not part of the public package. The reconstructed data header and protected source prerequisites remain in their existing private locations.

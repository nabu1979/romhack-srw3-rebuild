# Five-clock post-restoration CPU intervals, v1

This diagnostic-only companion narrows the previously observed restoration-to-cleanup CPU interval. It adds no guest read, new guest hook, value/PC/address logging, timer/device change, guard relaxation, or script transformation. The successful original-voice semantic skip remains the functional baseline.

## Four fixed regions

All markers use the original decoder's already captured, validated VM call fields and original return argument. The cached six-word caller prefix, known depth and saved caller word qualify each occurrence.

1. `shutdown_ns`: first original70/0F dispatch to the original map-reconstruction call05. The first marker precedes the semantic backup-restoration callback, so that restoration/check cost is included. This is not exactly the older externally polled `restored` timestamp.
2. `map_setup_ns`: map-reconstruction call to original80/0C dispatch, including the nested map setup, loading and its ordinary scheduler/device work.
3. `map_publish_ns`: original80/0C dispatch through the completed original70/46 return, including VRAM readback/patch/upload and the intervening sound setup/predicate.
4. `post_map_cleanup_ns`: that return through the original normal commit tail and successful host scope release, including later original calls, cleanup and audio-finalization checks.

These are inclusive source-route regions, not GPU/CD/dispatch function categories or an exclusive device CPU attribution. A long region identifies where to investigate next. It cannot justify discarding graphics, sound, CD input or original resource work.

Original70/0F legitimately dispatches repeatedly across its two9000 phase returns; only repeats of this current boundary are ignored. Original80/0C finishesD002 and advances, so duplicate publication boundaries invalidate the diagnostic. The final70/46 marker requires its actual6002 return. Missing, reversed, unexpected repeated boundaries, clock failure or decreasing timestamps produce an invalid/incomplete/error summary, never a functional cancel or fabricated completion.

The pinned source verifies command bytes and wrapper table identity privately. No original script body or game image is distributed. The inherited runtime guards are unchanged; these markers classify the existing validated route, not a new authentication of all transitive callees.

## Bound and lifecycle

Exact `PSX_SRW_POSTRESTORE_PHASE_CPU=1` enables the companion. Acceptance creates counter state without reading a clock. Four valid route markers and a normal finish make at most five `CLOCK_THREAD_CPUTIME_ID` calls. Any failure stops further clock reads. Cancellation emits one incomplete summary without a closing clock; restore discards the prior timeline. There is no per-call or polling clock inside the runtime. The existing external harness still performs its previously authorized host endpoint timing.

The runtime adapter binds the emulation thread at accepted scope entry. Other-thread clock attempts fail without calling the clock or changing its output. Time conversion validates sign, nanosecond range and 64-bit overflow. Clock operations, exact opt-in lookup and terminal output preserve errno. Durations are unsigned monotonic differences; invalid summaries emit zero durations. Output is four fixed nanosecond fields plus clocks/valid/incomplete/error.

This is emulation-thread CPU, excluding other process threads and sleep. Whole-process CPU and external wall bounds from the existing harness are separate measurements. Five clock calls and fixed diagnostic bookkeeping remain in the measurement; overhead is not subtracted. No optimization is implemented, and performance improvement requires a later diagnostic-off matched comparison.

## Source/build validation

The preparer adds marked host-only blocks to the pinned title header, decoder and bridge. Removing them restores all original bytes. Guest-access expression order is checked. Both consumers of the modified private Decoder/Host class are rebuilt at O2, using private headers first. The other467 objects of the original469-object voice binary are reused and hash checked. Original binary, sources, objects, state and fixture remain protected. This inherits existing compiler/header dependencies and is not a hermetic build.

Pure core tests cover the exact five-read bound, zero-clock opt-out, legal repeated shutdown, wrong order, missing markers, repeated completion, cancellation, restore, clock failure, backwards clocks and near-maximum integer values. Decoder integration exercises actual synthetic caller/frame events. The old/new policy fixtures each pass1,834 checks under O0/O2/NDEBUG/UBSan/ASan. The bridge test replaces only the host clock in its synthetic test translation unit, verifies exact output and opt-in settings, errno and other-thread rejection. It does not execute a game.

## Reproduction

```
python public/visual-skip-postrestore-phase-cpu-v1/prepare.py --output private/visual-skip-postrestore-phase-cpu-prepared-v1
python public/visual-skip-postrestore-phase-cpu-v1/test_prepare.py
python public/visual-skip-postrestore-phase-cpu-v1/test_bridge.py
python public/visual-skip-postrestore-phase-cpu-v1/build_o2.py --prepared private/visual-skip-postrestore-phase-cpu-prepared-v1 --output private/visual-skip-postrestore-phase-cpu-native-o2-v1
python public/visual-skip-postrestore-phase-cpu-v1/run_trial.py --binary private/visual-skip-postrestore-phase-cpu-native-o2-v1/SRW3_UI_Native_Prototype --run private/visual-postrestore-phase-cpu-square001 --port 4559 --square
```

Use absent private output paths. The copied-state ordinary one-frame Square trial uses the unchanged bounded normal-control allowlist and existing semantic events. It retains original voice settings and the qualified copied overlay_cache=false profile. SDL dummy audio cannot establish audible output quality or listening confirmation. See native-validation.json for the measured regions and normal result/presentation/exit checks.

## Fixed native result

The one ordinary Square trial completed normally: scope1/1/0, all five original semantic lifecycle events, SFC325/357, one commit, held presentation1 then resumed2, completed prompt3, exit0. All before/after/completed RGB pixels equal the frozen voice baseline; all1,158 protected inputs remain unchanged.

Five owner-thread CPU reads measured shutdown7.496221ms, map_setup1501.994699ms, map_publish5.371037ms and post_map_cleanup12.603685ms. The map-setup region therefore contains nearly all the measured post-restoration CPU in this trial. Its loaders, decompression and resource completion waits are the next source targets; the result is not a GPU/CD/dispatch split. No fade or sound cancellation change is justified by this measurement.

The existing external harness observed5.021594384–5.021796629s wall and5.09s all-thread process CPU for the broader scope-through-presentation interval, with50/100ms endpoint polling and10ms CPU ticks. Those are separate diagnostic measurements. There is no speed improvement claim.

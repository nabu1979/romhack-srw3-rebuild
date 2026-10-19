# Quiet-entry future voice omission, fixed-battle candidate v1

2026-10-19 UTC. Authored local prototype, explicit opt-in. This package contains no game program bodies, assets, saved state, or new license grant. It changes the presentation semantics of an admitted Square skip: a qualified subset of future battle voice creation calls is omitted. No preexisting request is discarded, no completion is fabricated, and audio configuration is unchanged.

## Scope and ownership

The existing semantic-voice admission and shortened script remain unchanged. They authenticate the fixed two assets, native/source binding, same battle/epoch, task ownership, and quiet audio entry before either script write: empty ring, zero outstanding requests, idle service, and all eight request slots terminal. Existing active text may remain at an authenticated record boundary. The bounded future producer closure is at most 12 entry-active records plus four starts of at most 12 records each. Two bank reload enqueues are distinct and are retained.

`PSX_SRW_SEMANTIC_SKIP=fixture-v1` and the new exact `PSX_SRW_SEMANTIC_VOICE_OMIT=fixture-v1` must both be enabled. The gate additionally requires the existing installed owner, current timeline, same RAM, active host scope, existing health binding and the exact source call/command class. A recognized installed-owner health failure exits through the existing fail-stop (78). It never abandons a partially installed semantic script to replay the original animation. At most 60 qualified omissions are allowed; a 61st fail-stops.

Every unreached, nonnative or out-of-scope producer still follows original playback. This is a subset omission contract: a native application counter greater than zero proves only the intercepted calls, not universal interpreter coverage. Original record advancement, real FF, 61/09, and all cleanup still wait for any requests actually created. No call result is reported as an allocated or completed request.

## Single producer and CPS contract

The only modified generated site is inside original D3DEC, at its D4098–D40A4 call to 55410, with continuation D40A8. All original pre-call instructions, JAL RA assignment, delay slot, cycle flush, slice/fetch operations and IRQ check remain. A constant local target is selected before that check and passed to both the check and `cpu->pc`. IRQ dispatch/long-jump therefore observes the same selected continuation; the target is not recomputed after reentry. No global continuation state is introduced.

Static liveness proof is narrower than a general ABI assertion:

- 55410 changes only v0, v1 and a1; it leaves SP, RA, HI/LO and other registers intact.
- Continuation D40AC overwrites a1. Renderer 74818 unconditionally calls 6F9EC before branching, without consuming the old v0/v1.
- 6FA08 defines a1, 69828 defines v1, and the necessarily entered memory-fill loop at 69834 defines v0 before their later uses. D40C8/D40CC reload v0/v1 afterwards.
- Original S0, saved RA at SP+36, saved S0 at SP+32, and renderer fifth argument at SP+16 are retained.

Thus the omitted callee's dead temporary values need not be synthesized. Neither a fake success register nor a new guest write is introduced. Original execution timing for the removed callee is intentionally absent; retained call-site charges and all subsequent normal event/device processing remain.

## Text and resource completion

The original timer/voice selection is retained. Timer-based records still use their ordinary delay. The actual voice branch may omit only its new 0D request and continues with original renderer/stage/pointer logic. Every attacker/recipient start, 1C yield, real FF, gameplay publisher, signal acknowledgment, retained resource call and bank reload remains. 61/09 and 70/0F execute normally. Map BGM and unrelated resource owners are not silenced.

The gate remains enabled through both sides, including after second-resource-ready. It ends when the installed owner restores the original script. At that boundary the final genuine FF and 61/09 have completed. D3DEC's FFFF path at D3E94–D3EA0 writes progress FF while retaining its pointer on that terminator. Subsequent 70/0F phases introduce no new text start; phase 2 unregisters CC748 through CC6F8. Intervening callbacks can only reread the terminator, so installed-only gating is sufficient.

**Correction to the frozen battle-voice-stop design:** its blanket requirement to retain omission after restoration until callback retirement, and its demand that a generated-only interception cannot be useful, were stronger than this voice-only subset contract needs. Those restrictions apply to an abandoned/cancelled unfinished text stream or a claim of universal voice suppression. This candidate preserves genuine text completion and explicitly permits original playback for unhooked calls. The frozen report itself is unchanged.

## Files, reproduction and validation

- `prepare.py`: hashes existing private inputs, emits only a fresh private two-source copy, and proves exact inverse restoration of original source. Original instruction-comment sequence and cycle/flush/slice/fetch primitive counts remain exact.
- `voice_omit.inc`: authored owner/opt-in gate and bounded terminal count; no runtime observer.
- `verify_sources.py`: compares reviewed original instruction comments against pinned BOOT, emitting only counts/hashes.
- `test_prepare.py`, `test_gate.cpp`: actual authored gate and prepared CPS edge; synthetic owner-health dependency, 25 isolated cases each under O0/O2/NDEBUG/UBSan/ASan. This is not a proof of full live admission.
- `build_o2.py`: two O2 translation units (`semantic_runtime.cpp`, shard 158), 467 unchanged objects, 469 linked, original headers and resource identities retained. Host dependencies are explicitly non-hermetic.
- `run_trial.py`: pinned existing fixed ordinary-controls harness, exact explicit opt-in, original copied slot7 and ordinary_hits fixture, existing lifecycle/result counters, bounded host CPU endpoints and composed images. No new guest logging.

Commands from repository root:

```
python3 public/visual-skip-voice-omit-v1/prepare.py --output "$PWD/private/voice-omit-fresh-source"
python3 public/visual-skip-voice-omit-v1/verify_sources.py
python3 public/visual-skip-voice-omit-v1/test_prepare.py --prepared "$PWD/private/voice-omit-fresh-source"
python3 public/visual-skip-voice-omit-v1/build_o2.py --prepared "$PWD/private/voice-omit-fresh-source" --output "$PWD/private/voice-omit-fresh-native"
python3 public/visual-skip-voice-omit-v1/run_trial.py --binary "$PWD/private/visual-skip-voice-omit-native-o2-v1/SRW3_UI_Native_Prototype" --run "$PWD/private/voice-omit-fresh-normal" --port 4561
python3 public/visual-skip-voice-omit-v1/run_trial.py --binary "$PWD/private/visual-skip-voice-omit-native-o2-v1/SRW3_UI_Native_Prototype" --run "$PWD/private/voice-omit-fresh-square" --port 4563 --square
```

The tests extract the actual prepared seam after verifying its exact match to the intended replacement. The native harness accepts only the recorded binary SHA; a different reproducible output must be reviewed rather than silently re-pinned.

Pure, build and completed native results are recorded separately. Scope duration is a bounded external observation including polling uncertainty, not guest cycles or an audio-listening measurement. SDL dummy audio does not establish audible resumption. Wider assets, live-entry cancellation, universal interpreter interception, and hardware-device fault recovery remain outside this fixed candidate.

## Completed fixed native comparison

The new binary passed normal (no Square), Square/omission ON and Square/omission OFF sequentially. All three returned 325/357 through one original commit and exited 0. Normal had no visual or semantic scope. Both Square trials had begin1/normal_end1/cancel0, the five original semantic milestones, presentation hold/resume and the next ordinary prompt. ON selected four omissions; OFF selected none.

The same-binary ON trial measured approximately 3.997 seconds wall / 4.04 seconds process CPU; OFF measured 5.430 seconds / 5.48 seconds. This single pair observed about 1.433 seconds less elapsed time. These endpoints include 50/100 ms polling uncertainty, CPU includes all process threads with 10 ms resolution, and scheduling variance is not controlled. This is useful fixed-fixture evidence, not a stable general speedup estimate.

Before and immediate-after composed images are RGB byte-identical across normal/ON and OFF/ON. The 15-second completed images differ within the animated enemy-ship region; their stats region is byte-identical, and both visually show the normal next prompt, GM HP575/900 EN80/80. Full-image or full-guest-state equality is not claimed. No additional guest-state capture was used. Original input/binary/resources and 1600 protected inputs were checked unchanged after all runs.

The original audio cleanup event and genuine text/61/09/70/0F path completed. New audio requests were intentionally not created at four qualified edges; existing requests were neither erased nor marked complete. SDL dummy output means audible cleanup/resumption is still unverified. The remaining roughly four seconds is retained guest work, so the candidate is not a claim of instantaneous omission.

Use `--voice-omit-off` with the same new binary for the recorded original-voice control. `collect_validation.py` rereads the three completed private trials, their images and protected hashes only; it never runs or contacts a guest.

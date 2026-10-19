# Residual CPU: evidence boundaries and next source target

2026-10-19 UTC. Authored analysis of existing local results and static source only. No new guest capture, original code edit or performance optimization.

## What previous host measurements can and cannot establish

The original component-sampling-v2 trial predates the successful semantic tape/voice revision. It sampled the whole6.4345-second owner-thread scope, not the later restored-map phase. Its inclusive fallback wrapper can call native/overlay code and IRQ work; MMIO synchronization includes nested devices. Short static checks are close to clock/calibration cost. That result cannot be reinterpreted as a CPU split of the current1.5-second region.

The successful original-voice residual trial used existing host lifecycle markers and all-process CPU endpoints. It observed1.50998–1.52047 wall seconds and1.53 processCPU seconds from the externally observed `restored` marker to `audio-cleanup`. This locates substantial active CPU work in that region; it does not identify a device or prove that every possible busy-wait has no wall-clock dependency.

The fixed postrestore-counts-v1 trial then observed one completion with no qualifying pending return for the existing70/46 operation. That operation provides no observed fade-wait opportunity in the fixed battle. This says nothing about an internal flag value or all other routes.

## Current four-region result

The independent phase-cpu-v1 fork made five owner-thread CPU clock reads total, at existing validated VM/normal-tail boundaries. It measured:

- Original scene shutdown and return:7.496221ms.
- Nested map setup, before80/0C:1501.994699ms.
-80/0C publication and intervening sound/fade command completion:5.371037ms.
- Remaining cleanup through the normal commit/host release:12.603685ms.

The title scope completed1/1/0; all five semantic events, SFC325/357, one original commit, presentation hold/resume and next prompt completed. All three captured RGB images match the original-voice baseline; source/state/fixture remain unchanged. The measurement is diagnostic only and does not claim a speed improvement.

The first marker precedes the actual backup-restoration callback; it includes that small work rather than being identical to the older externally polled restored timestamp. The final marker follows successful host release. The four source intervals are consecutive and inclusive of ordinary scheduler/runtime/device work. They are not a GPU/CD/software-rendering CPU partition.

## Useful next question

Focus on the nested map setup, not the previously suspected postrestore fade or80/0C readback/publish routine. Static code separates:

1. Initial80/00 and80/01: repeated original54538 decompression, RAM transformation/copy, and GPU uploads.
2. Three81/0D resource requests through loader selector decimal17 (0x11): each original7A/01 waits for real request/service completion, then the completed resource is decompressed before continuing.

This is a loader selector, not an established CD request-type enumeration; earlier shorthand describing it as type17 was imprecise. The measured interval does not yet distinguish these families. A future bounded phase replacement can keep five clocks and no new guest reads: map-call entry,80/01 entry, first resource-request entry, completion of the final resource/decompression block, and80/0C entry. Exact source command/owner/order qualification must precede that implementation. Missing/out-of-order markers must invalidate the diagnostic; no result may substitute for a required resource acknowledgment.

If decompression dominates, investigate its actual source-native execution and exact loop work before changing it. If the resource sequence dominates, inspect original poll/event processing rather than discarding CD input or forcing ready state. Large call counts alone do not justify optimization. Any functional change requires source-equivalence proof and a later diagnostic-off normal/Square comparison.

## Original voice cancellation is a separate design

`original-voice-stop-options.md` identifies real cancellation entry points, but their controller-driven continuation belongs to a different scene lifecycle, and the generic queued cancel has current-slot/count/producer ownership gaps. No source-proven drop-in normal-battle dialogue skip is available from that review. Voice cancellation is not needed to explain the newly isolated map-setup CPU and is not implemented here.

## Existing result sources

- `../visual-skip-component-sampling-v2/native-validation.json`
- `../visual-skip-semantic-residual-v1/phase-timing-validation.json`
- `../visual-skip-postrestore-counts-v1/native-validation.json`
- `../visual-skip-postrestore-phase-cpu-v1/native-validation.json`
- `../visual-skip-postrestore-fade-design-v1/postrestore-overlay-provenance.md`

Original game scripts/images/generated C and private run files remain private. This package contains only authored analysis and hashes.

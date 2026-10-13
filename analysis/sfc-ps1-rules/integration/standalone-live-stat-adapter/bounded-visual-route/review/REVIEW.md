# Phase79 independent finite replay review

## Outcome

**FAILED_CLOSED_FIXED_EXCHANGE_NOT_COMPLETED.** All 8904 independent evidence-reconciliation checks passed in both ordinary Python and `python -O`; the complete reports are byte-identical. A passing evidence review does not mean the fixed exchange passed.

The explicitly bounded `05-map-arrival` boundary at frame 13800 passed. The next, unchanged strict `06-map-menu` boundary stopped at frame 14400. No battle arithmetic, SFC path, guest result write, original resource writer pair, native/resource commit, display result point, or final map return was reached. None of the expected 325/357 results or final resource values is established by this replay.

## Fifth boundary: exact authorized scope

- Exactly 264 pixels / 500 bytes differ inside inclusive x240..273, y0..21.
- Zero pixels or bytes differ outside that fixed box.
- All nine original selected ranges, totaling 207096 bytes, are identical to their unchanged references.
- Every inside difference was independently recomputed from the raw pixels and matched to the receipt, including coordinates, original/actual 16-bit values, and changed-byte counts. All 264 are retained in private `inside-pixel-differences.json` and the private complete review reports.
- The retained image is byte-identical to phase78's rejected fifth-boundary image. Full-image equality is correctly false, while the authorized bounded predicate is true.
- The cause of the localized difference remains unproven. The predicate does not establish full-RAM or general GPU equivalence.

## Sixth boundary: unchanged strict gate

The first failed strict image has 280 changed pixels / 557 bytes within x241..272, y1..18. Actual and reference have 148480 bytes, width 320, height 232 and two stored bytes per pixel. The retained stop screenshot equals this failed screenshot. Its spatial location does not extend the fifth-boundary permission to boundary six. No crop, tolerance, input change, retry, or new execution was introduced by this review.

Terminal PC is `0x800FD058`, CPU cycles 8127288282, frame 14400. Five boundaries and the exact first 46 of 224 controller edges completed; no button remained held. The paused terminal capture retains all 2 MiB RAM, 34 general/HI/LO registers and 32 CP0 registers, with stable PC/cycles before and after read-only capture.

## Prior guards and preservation

- One recorded coldboot launch; all observers armed at reset PC `0xBFC00000`, cycle zero. No snapshot reload, replay restart, or guest writes were performed by this reviewer.
- Exact 208-word owner copy, 512 clear stores, one flush, and heap lifetime checkpoints reconcile. Owner first use was not reached.
- Four GPU-readback preflights remain paired with admissions; all four retain the prior frame/cycle/FIFO values. 47921 admitted DMA transfers reconcile with 56301 register observations and 8380 raw register lines. No unadmitted DMA start remained.
- All 924 frozen paths were independently rehashed unchanged, including all 896 preserved phase78 inventory entries. Media, getter, BIOS, owner/native/resource sources, references, and input plan remain unchanged.
- Current parent authorization and phase78 save/readback receipt were separately pinned and rehashed, because they were intentionally created outside the preparation freeze.

## Independent implementation and artifacts

`verify_run.py` extends the preserved phase78 independent read-only verifier. It parses generated configuration as literals and reads retained evidence; it never imports or executes runner, observer, game, or original guest code. The phase79-specific checks independently reconstruct all pixel/range differences and authority identities. Original-writer checks are present but were not exercised because this run stopped before the battle. The full self-authored verifier is retained here.

Before launch, this reviewer read the actual source diff and independently ran the bounded gate fixture (48 cases / 58 checks) and glue fixture (48 / 685) using in-memory mocks only. No emulator, guest instruction, or filesystem write occurred during those reruns. The private `prelaunch-review.json` records the precise readiness scope.

Main outputs: `aggregate.json`, `independent-review-normal.json`, `independent-review-optimized.json`, `inside-pixel-differences.json`, and the evidence hash inventories. Original run captures and all prior attempts remain in place and unchanged.

## Limits

DMA aggregation preserves counts and first/last samples, not every intermediate payload. Cache synchronization and certain per-word observations are enforced by frozen source but not independently reconstructible from individual log entries. Getter double-read stability is source-enforced; the event retains the agreed value. The retired carrier is reusable after its original-clear checkpoint. There is no independent OS PID receipt in this review. Scope remains one finite fixed exchange on this pinned emulator/getter build, not broader hardware or encounter correctness. No new code/TIM analysis or future gate relaxation was undertaken.

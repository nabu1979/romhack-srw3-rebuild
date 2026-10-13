# Independent phase78 replay review

Status: FAILED_CLOSED_FIXED_EXCHANGE_NOT_COMPLETED. This is a validated negative replay outcome, not a successful battle.

The independently checked terminal is prepared-02, frame 13,800 of 36,900, at the fifth fixed image boundary (05-map-arrival). The unchanged pixel predicate failed after the first four boundary images matched exactly. Terminal PC is 0x800FD058, cycles 7,788,649,496. No owner-access or native semantic rejection preceded it. The full paused 2 MiB RAM, 34 GPR entries, 32 CP0 entries and CH2 capture succeeded with stable PC/cycles.

## Findings

- Exact authorized freeze, getter binary, OpenBIOS, media and observer identities match. All 820 protected files were rehashed unchanged. Historical prepared-01 remains a separately preserved parent-requested stop at frame 3,340, not a game-origin failure.
- All 44 executed controller edges equal the immutable 224-edge plan prefix. Inputs are released at stop. Four boundaries passed; boundary five was attempted but its receipt was correctly not published after the mismatch.
- All 208 ordered owner writes and direction-specific access counters reconcile. The startup copy/cache synchronization/clear/heap checkpoints passed; paused owner bytes still match the 832-byte payload. No live owner read/execute, owner DMA callback, battle calculation or commit occurred. Retired carrier bytes are allowed to be reused; they are not required to stay zero.
- 54 DMA aggregate lines reconcile 46,075 admitted transfers and 54,455 register observations, with 8,380 unaggregated register events and no unadmitted start. All four CH2 readbacks passed their existing bounded preflight: frame 11,876 had F = requested = 54,272 bytes; frames 11,877, 12,640 and 12,920 had F = requested = 44,032 bytes. The full physical destinations exclude the owner and occur after carrier retirement.
- Image difference is exactly 264 of 74,240 stored pixels (0.3556%), 500 bytes, confined to inclusive x240..273, y0..21. The stop image and failed boundary image are identical. The visible change is confined to the upper-edge ship-like sprite; the rest of the map/dialogue framebuffer is byte-identical.
- All nine already-selected reference state ranges, totaling 207,096 bytes, match terminal RAM exactly: the three pointers, main pool, save input/output and three selected result ranges. This is not a claim that all 2 MiB RAM or all GPU state matches.
- Reference row five loaded row four's final.snapshot into a new process and advanced 1,800 frames. This replay continuously advanced from coldboot. A sprite animation-phase difference is consistent with the observed small visual change; causation is unproven. None of the stored intermediate reference captures exactly matches the failed image. No tolerance, reference or gate was changed.
- SFC paths, actual native calls, result stores, original resource commit, HP/EN/ammo writer pairs and display points are all zero. The expected 325/357 results and final map remain unproven.

## Verification and limits

verify_run.py uses explicit conditions/exceptions and does not import or execute game/runner modules. It performs no emulator execution, guest mutation, original-code/TIM analysis, state reload or external write. Normal and optimized Python produced byte-identical reports, with all 8,843 evidence-reconciliation checks passing.

DMA aggregates retain first/last samples and counts; intermediate linked-list bytes/ranges cannot be recreated from raw logs. Copy source reads/cache/clear predicates and two fresh FIFO observations are verified through the frozen source, checkpoints/counters and available byte comparisons, not full per-operation raw traces. A process PID receipt was not captured. The exclusive launch marker, frozen one-Popen/no-restart runner, pre-reset arming, single start state, monotonic events, new-card preparation and reset/reload/resume rejection enforce the limited process-continuity claim; they do not substitute for independent OS PID evidence.

Scope is this single fixed exchange under the selected emulator build, not all hardware/actors or physical PS1 validation. Raw game RAM/register evidence stays in the original private run directory. aggregate.json is a self-authored aggregate suitable for later repository consideration.

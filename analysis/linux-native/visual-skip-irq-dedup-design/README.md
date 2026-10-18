# Same-boundary IRQ reevaluation: static design

Date: 2026-10-18. Design only: no runtime/shard/object changes, no new game run.

## Recommendation

Do not make `fast_none` write the existing last-check PC/cycle, and do not turn a same-PC/same-cycle comparison into an unconditional early return. Those changes are not a local performance cache fix.

The smallest defensible next experiment is a **live no-pending specialization**, while retaining the original common prologue, the complete wait notification, all logical counter increments and the maintenance schedule. A previous same-boundary result can be a routing hint only, never authority to omit current interrupt observation. Its potential saving is small and unmeasured: retaining those operations also retains most of the original fast path. Do not introduce a global invalidation subsystem merely to make a cheap branch disappear.

A stronger, one-consumption dispatch receipt could remove repeated work, but is not implementation-ready. The actual CPS corridor includes callbacks and a dirty-interpreter IRQ pump. A receipt needs the explicit invalidation contract in `contract.md`; the current runtime has no single generation covering all of it. Suppressing the generic wait notification is separately excluded because it changes the wait planner's reset schedule.

## Evidence and limits

The completed host-only IRQ cost run is preserved in `../visual-skip-irq-cost-v1/native-validation.json`:

- Whole quiet interval thread CPU: 6,811,428,894 ns, two clock reads.
- Existing entry counter delta 31,864,090; `fast_none` 27,277,819; `fast_sr` 0.
- Bookkeeping/evaluation 8,457 each; deliveries 4,223.
- Begin 1, normal end 1, cancel 0; present held then resumed; next counterattack prompt; exit 0.

The approximately 85.6% figure is **call frequency**, not time share. These six counters do not identify the number of repeated identical boundaries, nor do they partition every return path. In particular, an in-exception/IEc-clear return can increment entry without incrementing either fast counter or bookkeeping. No speedup can be inferred from this run.

The earlier fixed one-second wall sampler is in `../visual-skip-phase-profile-v1/`. Its static category (74.1% in that one window) includes runtime calls under the static backend tag. It cannot attribute this remainder to game arithmetic or IRQ work.

## Why the existing cache is not written on ordinary fast_none

Local history establishes the sequence, not undocumented intent:

1. Commit `553d9933d15a2398b894297409a490e5ef76cf05` introduced PC/cycle entry deduplication.
2. Commit `fb585541ece8feba9a54327869024977bcbd8380` placed genuine no-pending / SR-disabled returns before the old bookkeeping publication. Its comment explains avoidance of per-block diagnostics and save-state cost in polling loops, with host maintenance retained every 16,384 fast calls.
3. Commit `31015ceab1810c62ed0df09a8ba1759dac7f5aa1` allowed global idle skipping on the fast path. It publishes the old PC/cycle specifically inside the idle-enabled branch, calls the idle detector, and rechecks hardware pending state afterward.

No comment found establishes that failure to update the cache with global idle disabled was an intentional promise to rerun every duplicate; equally, it is not proof that updating it is safe. Current consumers make its meaning observable: save/rewind resume selection, netplay deferred presentation, dirty-interpreter deduplication and restore/scheduler edges all use the same fields. The ordinary fast-none branch deliberately leaves them unchanged in the pinned source, so preserve that behavior in this feature.

## Files

- `contract.md`: exact current ordering, candidate boundaries and invalidation requirements.
- `adversarial-tests.md`: proposed differential tests before any optimization trial; these have not been run.
- `source-proof.json`: file hashes, reviewed ranges and history identifiers.
- `validation.json`: authored file hashes and verification status.

All earlier deliverables remain frozen. This document makes no broader IRQ-equivalence, performance, loaded-animation-branch completeness or audible-cleanup claim.

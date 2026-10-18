# Proposed counterexample and differential test matrix

Design specification only. No optimization test implementation or execution is claimed.

A future fake-host harness should run the pinned original path and the proposed path from identical state, and compare final CPU/IRQ/context fields, old resume latches, both maintenance counters, logical counter deltas, ordered callback trace and unwind outcome. Use synthetic fixtures rather than dynamic guest dumps. The ordinary reference path must run on every refusal without duplicated prologue work.

1. Two exact ordinary fast-none edges: entry and fast-none each advance twice; maintenance advances twice; no old-latch publication with global idle zero. A third edge cannot consume the same receipt.
2. Same CPU and target, hardware IRQ raised between checks: fallback delivers/evaluates exactly as reference. Repeat with masked pending becoming unmasked without a cycle change.
3. Software CAUSE.IP0/IP1 or SR.IM0/IM1 changes at the same cycle: no hardware I_STAT change is needed to invalidate prior no-pending evidence.
4. Deferred local charge or batch with unchanged published counter: flush first, preserve device-service order and any resulting IRQ. Non-null local accumulator and overlay flush callback cannot be treated as an empty fast path without proof.
5. Second check enters or leaves exception state; IEc changes; pending deferred cooperative switch appears. Preserve all original early-return and evaluation choices.
6. Fast-maintenance previous values 16,382, 16,383, 16,384 and UINT32_MAX: matching logical increments, wrapping behavior, and one ordered callback batch only at the original boundary.
7. A request is queued immediately before the second boundary which is maintenance-due: it must be consumed then. Exercise save/load longjmp, rewind, selfcheck, ordinary debug response and settings mutation.
8. A callback reenters an IRQ check or native dispatch, restores a state, exits the scope or never returns. No stale receipt resurrection, double consumption, leaked busy state or native-origin grant.
9. Same CPU pointer/PC/cycle after a guest fiber/TCB switch or state restore: the context generation rejects reuse. CPU pointer changes also reject. Exact virtual aliases reject even where the old cache compares physical identity.
10. Netplay/offline transition, replay, freeze, render-pass mode, global idle zero-to-one, unknown idle mode and precise execution: route through the original path with its original callbacks. Frozen active scope still resets wait evidence.
11. Global idle is enabled and advances an event: its second pending check remains. The new receipt must neither mint nor consume in this mode.
12. Native wait applies compressed cycles: preserve generic duplicate_changed and planner reset. With no application, preserve exact duplicate, invalid safety, differing CPU snapshot and other-PC reset behavior. Neither path may grant generic wait authority.
13. Native bytes/reference/dirty range change while PC/cycle remain equal: retain native validation and interpreter fallback. Code validity does not imply the rest of the corridor is pure.
14. fntrace/mod/translation/HLE callback changes GPR, memory, SR or context while preserving PC/cycle: receipt invalidated before invocation; live IRQ path still observes the resulting state. A callback which returns no change must not silently restore the receipt.
15. Dirty dispatcher executes its periodic pump before redispatch; lockstep/function-entry hooks run; RFE or call-bail unwinds. No prior receipt survives these control effects unless a separately proven corridor explicitly permits them.
16. Positive g_ls_suppress_record: preserve original decrement behavior (or conservatively refuse specialization). Test nested positive values and the zero boundary; do not add a fake matching increment.
17. Generation/serial wrap, process reset, scope cancellation and next-battle begin: no identity reuse, no carryover. Include a stale receipt whose cycle happens to equal the restored cycle.
18. Existing old-cache hit: original early return remains exactly as pinned. New hint cannot update the old PC/cycle or change save/rewind/deferred-present resume selection.
19. New routing hint is stale, mismatched or absent: live no-pending specialization may be attempted only as designed; reference fallback executes once. Counters and callbacks remain identical even if the hint never matches.
20. Async worker configuration: fail closed outside the audited mode. Simulated asynchronous IRQ/configuration changes require synchronization, not only a plain epoch. Thread sanitizer success would be supporting evidence, not proof of all semantic invalidations.

Source/patch gates should additionally prove the original instruction bytes, generated native store/CPS sequence, device order, existing headers/ABI and frozen previous artifacts are unchanged. Rebuild every touched translation unit and review actual O2 control flow. Fixed counts only establish that a branch was exercised; whole-scope or clearly labeled residual wall/CPU timing establishes performance.

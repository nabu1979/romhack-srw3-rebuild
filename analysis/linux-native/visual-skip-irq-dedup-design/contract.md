# Contract and candidate seams

## 1. Operations that remain observable

In the pinned original `runtime/src/interrupts.c`, `psx_check_interrupts` does:

1. Frozen-time early return. Wait-v3 additionally resets its active planner before this return.
2. Flush deferred local/batch cycle charges. This can advance devices and raise an IRQ.
3. Obtain live netplay state. Wait-v3 then sends the ordinary/native-origin wait notification with a live safety predicate.
4. Preserve netplay PC publication and deferred-present handling, including its second netplay gate.
5. Increment entry count.
6. Evaluate the hardware-pending/SR-disabled fast path.
7. Initialize global idle mode if unknown, then obtain the live software-pending predicate.
8. On no exception, no deferred switch, no hardware or software pending: optionally publish old latches and run global idle skipping; recheck hardware pending; increment fast-none and fast-maintenance; possibly run host maintenance; return through the original suppression-counter epilogue.
9. Otherwise retain exception, mid, slow, scheduled-event, delivery and unwind paths.

A future specialization must observe pending state **after** cycle flush and wait processing. Native wait compression may advance the published guest clock. Testing an old pending snapshot before the prologue is insufficient.

Fast maintenance is a wrapping uint32 counter, not a saturated metric. On every 16,384th fast-path call the order is savestate poll, netplay snapshot poll, selfcheck poll, rewind poll, debug-server poll. Savestate/restore can longjmp; debug handling can change CPU or runtime settings. Delaying that boundary changes when a request is consumed. The return macro decrements `g_ls_suppress_record` if positive, including fast returns. Omitting it is not equivalent even when no IRQ is delivered.

The six getter counters mean entry, SR-disabled return, no-pending return, mid/slow bookkeeping, delivery evaluation and delivered IRQ. Existing entry deduplication returns before these increments; newly adding another such return would change their meaning and maintenance cadence. Preserve the pinned semantics rather than rewriting historical counters to conceal omitted calls.

## 2. Minimum live specialization (first choice if an experiment is authorized)

Scope: offline software output-scope path only, ordinary static runtime, global idle already initialized to zero, no exception or pending cooperative switch. Do not enable this for netplay, replay, frozen rendering, precise execution, COSIM or overlay DLL execution. Preserve current feature capabilities and native-origin authority.

Place any specialization inside the IRQ implementation **after the unchanged common prologue**, before choosing the normal fast/mid/slow tail. It must use current plain CPU/IRQ state, with exactly the existing no-pending condition. A shared fast-none finish routine, used by both branches, would own the original increments, maintenance sequence and suppression epilogue. Fallback enters the original tail once without replaying the common prologue or double-counting entry.

An optional exact same-boundary hint may choose this branch, but cannot bypass any live safety predicate. It is not required for correctness; stale hint data must only affect whether the branch is attempted. Preserve the old `psx_interrupts_checked_at_current_cycle` behavior before introducing the new branch. Do not change its public ABI or feed the new hint to dirty-interpreter callers.

This only avoids redundant path selection / wrapper work proved redundant in the final compiled implementation. It does **not** justify dropping cycle flush, native validity checks, generic wait notifications, guest instructions, memory accesses, device service, or any logical maintenance call. It might be neutral or slower after adding gates. Review O2 code before a game trial and reject a design whose guard costs exceed the few branches removed. No useful speedup is established here.

## 3. Stronger single-consumption receipt (not yet approved for implementation)

If future work aims to bypass common-prologue work, use a separate feature-owned receipt, never the old resume latches. Proposed fields are emulation-thread owner, CPUState identity, exact virtual resume target, scope/timeline generation, published cycle, IRQ-check serial and execution-context generation. It records only a completed ordinary fast-none check which performed no maintenance, callback, delivery or unwinding. Do not mint on zero/unknown targets or on a global-idle application.

The only consumer is the matching next dispatcher entry, after all normal native-code validity gates. It clears/consumes the receipt before any call, potential reentry or fallback. A second consumer cannot reuse it. Native-origin permission is still a stack argument and is never carried by the receipt. Exact virtual target equality is intentionally stricter than the original physical-alias cache.

Even a valid receipt is not permission to omit live IRQ state: confirm no frozen time, pending charges, exception, deferred switch, hardware pending, software pending, changed CPU owner/context or changed feature mode. If asynchronous mutation can occur outside the audited emulation-thread safe points, disable this route or supply synchronized invalidation; a plain or volatile epoch alone is not synchronization.

On an eligible repeated logical fast call, still increment entry, fast-none and fast-maintenance exactly once and run the normal return epilogue. If the next maintenance increment would hit the 16,384 boundary (including uint32 wrap), invalidate and run the unmodified path so all callbacks execute at the original boundary. Do not merely move the poll to the next guest block.

### Required invalidations

- Every nonmatching/intervening IRQ check and every consumption, including failed validation. Use a separate check serial; do not infer adjacency from cycle equality.
- Any cycle publication, device service, IRQ raise/ack or mask mutation, software CAUSE/SR mutation, or entry/exit of exception handling.
- Any cooperative/fiber/scheduler context switch, RFE escape, call bail, longjmp, state restore, rewind, cold reset or resume-latch clearing/rearming. The same CPU pointer and cycle can contain another thread's state.
- Any guest instruction or memory/MMIO operation between producer and consumer unless that specific corridor has been proven harmless; any dirty/native handoff, code/reference mutation, overlay load or custom accessor/hook invocation.
- Host command execution, snapshot/selfcheck/rewind maintenance, mod dispatch, translation callbacks, BIOS HLE dispatch, function-entry hooks or a renderer/context transition. A queued TCP request alone is not guest mutation; its original poll boundary must still be honored.
- Scope begin/end/cancel, title-health failure, timeline/epoch change, unsafe capability, reentry or generation/serial overflow. Overflow permanently disables the receipt until a known new context; never accept wrapped identity.

Invalidation must occur **before** callbacks and control transfers which may not return. Do not restore a saved receipt after a callback. TLS separates host threads, not guest fibers; an owner/fiber or explicit context-generation contract is still required. A C++ destructor is not sufficient for the C longjmp paths.

These invalidations are a required design checklist, not an existing API. The pinned runtime has no universal execution/event mutation generation. Installing one only in `psx_irq_raise` misses direct state restore, mask writes, software interrupt writes and context changes. Invalidation cannot be replaced with a guessed time bound.

## 4. Why the current corridor is not automatically eligible

The source-pinned native wait block does end with an IRQ check, writes its next CPS target and returns. The next compiled game entry checks IRQs again. However, the intervening runtime is not simply two adjacent C calls:

- Generated OpenBIOS dispatch runs `psx_rfe_escape_check` on return, handles call-bail/return contracts, then loops through `fntrace_record`, mod functions and optional BIOS HLE hooks.
- `fntrace_record` first calls `mod_runtime_on_dispatch`, may invoke translation logic that repoints guest argument registers, may perform stack-domain RAM reads, and can initialize game-start state. Its name does not imply a pure observer.
- Dirty dispatch wraps native children with lockstep entry/exit and can run its 4096-interpreted-instruction IRQ pump on return. `g_dirty_interp_active` remains set while a native child runs; it is not a backend provenance proof.
- The game dispatcher still performs exact-range native validity before the entry IRQ check. Its successful validation path has no guest execution, but its failure/mismatch counters and fallback must remain. Do not bypass it with a receipt.

Rejecting every hook by name would also reject valid ordinary paths and may produce zero applications; claiming those hooks are pure without auditing their selected modes is worse. A narrow receipt would need an explicit corridor proof, or invalidation at all such entries, with actual eligibility later measured. Neither is completed by the IRQ count run.

## 5. Wait planner is a separate state machine

The frozen wait adapter stores its native observation before applying a compressed prefix. At the following generic boundary, it reconstructs the observation. Equal data preserves evidence; changed data, including a completed wait application, records `duplicate_changed` and resets it. Generic boundaries never plan or apply.

Do not remove this notification just because IRQ pending is unchanged. Saving a new post-application receipt is not the same as preserving the planner's pre-application observation. Removing this reset can change future learning and application scheduling. The first experiment in section 2 must keep the entire wait call and its origin argument unchanged. A later wait-notification shortcut needs its own observational-equivalence proof, including counters if the fixed diagnostic is enabled.

## 6. Host threads and event ownership

Reviewed relevant host paths:

- Debug TCP I/O owns sockets and stages requests. Only its ping fast path answers directly. Other command handlers execute through `debug_server_poll` on the emulation thread. This supports preserving existing maintenance rather than polling the socket on every receipt.
- The SDL audio consumer calls the output resampling bridge and output trace; canonical SPU production remains on the emulation side. It provides no authority to cache guest IRQ state.
- Render/present worker modes are excluded by the software scope capability. Async overlay initialization and optional netplay transports are additional reasons not to generalize an offline receipt.
- Netplay's configured `psx_netplay_active` reads active/session fields; the no-netplay build stub returns zero. Changing the number/order of those calls requires a pinned build and thread-ownership proof, not an assumption that a getter name means pure.

This is a targeted ownership audit, not proof that every runtime global has no cross-thread writer. A broader receipt must explicitly complete that proof. Rechecking live state keeps the minimum specialization within the original runtime's threading assumptions; caching it extends those assumptions.

## 7. Proposed acceptance gate, only after implementation authorization

Use differential fake-host tests from `adversarial-tests.md`, pinned-source restoration checks and the actual O2 compilation. A fixed terminal summary could report candidate, accepted and fallback counts plus two whole-scope CPU clocks. No per-call clocks, raw addresses, guest values or old probe enabling are needed. One normal-control run must still show begin/end without cancel, held/resumed present and the expected completion screen, but that alone cannot prove IRQ equivalence. A paired clean timing comparison would establish only the measured scope/residual interval; do not infer saved time from call counts.

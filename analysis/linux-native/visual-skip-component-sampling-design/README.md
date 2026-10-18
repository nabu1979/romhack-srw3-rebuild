# Proposed low-clock host component sampling

Source review only. No profiler implementation, new binary or additional game
execution is included. Existing wait/combined artifacts stay frozen.

## What the evidence does and does not establish

The v2/v3 host timing trials have approximately one aggregate process CPU second
per observed wall second. The remaining held interval is plausibly CPU work.
The older 24-million-clock profiler perturbed the run and its unclassified time
cannot be assigned to game arithmetic. The earlier static backend category also
includes nested runtime processing. Source alone does not establish which
component dominates.

The next diagnostic should sample fixed host-function invocations rather than
clock every call, sample PCs or query old function/address histograms. Retain
all original game execution, device service, GPU output-state writes and input.

## Four constant categories and exact boundaries

1. sw_draw: gpu_sw_renderer.c, the complete bodies of the nine public functions
   sw_draw_flat_triangle, sw_draw_gouraud_triangle, sw_draw_textured_triangle,
   sw_draw_shaded_textured_triangle, sw_draw_flat_rect, sw_draw_textured_rect,
   sw_draw_textured_rect_scaled, sw_draw_line and sw_draw_shaded_line
   (current source 781–1569). Count function entry and close on every ordinary
   return. This includes native/hires/wide raster work actually performed there.
   Exclude per-pixel operations and setters. Fill, copy, upload and GP0 assembly
   are outside this category, so a small result does not mean all GPU work is
   cheap. Do not record coordinates, pixel counts, opcodes or primitive type.
2. fallback_route: the complete dirty_ram_dispatch body in dirty_ram_interp.c
   (2539–2653), with entry token and its one normal return. It includes compiled
   game/overlay callees and its IRQ pump. This is an inclusive mixed fallback
   route, NOT pure interpreter CPU or interpreter instruction count. Do not use
   g_dirty_interp_active as a timer proxy. The linked interp_run/interp_step are
   stubs and would not measure the real fallback engine.
3. mmio_sync: psx_devices_mmio_sync in the current psx_cycles.c (433–441), entry
   and both normal exits. It includes original batch flush, full device service
   when required, or deadline recomputation when already synchronized. CD, DMA,
   timers, interrupts and SPU may be nested here. Do not split or move them.
4. static_validation: dirty_ram_text_native_ok_ranges_from in current memory.c
   (646–703), entry and every ordinary return. This measures the source-safety
   guard, including original page checks and any memcmp. No range, address,
   length, byte or result value is passed to the profiler. This is meaningful
   dispatch-related host work, but NOT all dispatch overhead.

Avoid a new host wrapper frame around fallback_route: existing native-mixed
routing has host-stack-watermark checks. Insert host-local tokens at the original
body boundaries instead. More generally the patcher must preserve all original
statements, returns, call order and source semantics. New locals and timer calls
can still perturb host performance/stack layout; the fixed functional trial is
required, and this must not be described as a transparent tracing proof.

Pure lookup psx_game_find_entry in generated dispatch is deliberately omitted:
it is tiny, would require another generated TU, and cannot represent total
native dispatch. The four proposed categories avoid changing any guest shard.

## Lifecycle insertion in main.cpp

Use the existing `srw_visual_skip_record(SrwVisualTransition)` entry in
`srw_visual_skip_runtime_host.inc` (line 11), included by main.cpp at line 8758.
Only its existing begin, normal_end and cancel transition labels are passed to
the new host-only sampler. The original transition, counters and audit output
retain their order. Do not pass the lease, epoch, battle, prompt or serial.

The begin event is already after a successful HostOutputScope::begin and the
end/cancel event is after its original cleanup. Therefore the two scope CPU
reads bracket the accepted active interval plus original final cleanup, but
exclude the initial begin catch-up/flush. They are not a separate estimate of
all transition overhead. Sampling is deactivated before terminal formatting;
normal_end is the original lifecycle result, while sampling-validity flags are
separate and must never change the game or scope result. Every existing active
cancel path reaches this transition recorder. Inactive rejected begin attempts
must not activate the sampler or add clocks.

## Frequency and bounded output

Explicit test-only opt-in plus an active owner-thread quiet scope is required.
The selection state is independent host bookkeeping: fixed nonzero per-category
seeds, no guest RNG, input, memory or clock-derived game decisions.

On an unsampled invocation, perform only the active check, bounded host count
increment and countdown decrement. No clock, allocation, lock, guest access,
function-name formatting or log occurs. Refill countdown only when it expires,
using a host-only PRNG and a uniform gap 1..(2N-1), with nominal mean gap N:

- sw_draw N=64
- fallback_route N=1024
- mmio_sync N=4096
- static_validation N=4096

These rates are proposal constants, not dynamically adjusted from guest values.
Cap selected invocations at 4096 per category per scope. At most 32768 invocation
clock reads plus two whole-scope reads occur, compared with roughly 24 million in
the earlier profiler. Stop sampling a capped category but retain its bounded call
count and a truncation flag. A capped sample covers only a prefix of that route;
it must not be extrapolated across the whole scope. This cap is a safety bound,
not a target to fill by repeating trials.

A selected invocation reads CLOCK_THREAD_CPUTIME_ID at entry and ordinary return,
preserving errno. No per-call wall clock is needed. A whole-scope CPU pair gives
context; use the unchanged external host wall/CPU harness for elapsed bounds.
Timing state is owner-thread-local. Other threads do not inherit the active flag.

At scope termination print one fixed-schema host summary only:
normal_end, scope_cpu_ns, and for each of the four constant categories:
calls, selected, completed, incomplete, completed_sample_cpu_ns, sample_max_ns,
truncated, errors; plus total clock_calls. Never print tokens, stack depth,
function names, arguments, opcodes, PC, addresses, memory or input. No per-sample
record or variable-length list is retained.

These are actual CPU durations of selected completed calls. They are inclusive
and overlap, have different selection rates, and are not an exclusive partition.
Do not add them, compute a residual by subtraction, or publish exact CPU shares.
Pseudo-random gaps reduce periodic selection aliasing, but are not proof of an
unbiased full-scope total. Clock cost is part of the samples; report raw values
and a separate pure empty-bracket calibration, never silently subtract it.
Too few samples or durations near that floor are inconclusive. High call count
alone is not a bottleneck and is not permission to remove a guard.

## Nonlocal exits and failure handling

Use bounded profiler-owned tickets with a monotonically changing scope generation;
no C++ RAII, new setjmp/longjmp handler, or guest scheduler hook is required for
the first revision. dirty_ram_dispatch can escape through ReturnFromException;
MMIO device service may also unwind to the scheduler. A normal leave consumes
only its own same-generation ticket. Nested samples are allowed but remain
inclusive. Missing normal returns leave unfinished tickets, never invented time.

At normal end or cancel, discard every unfinished ticket and increment incomplete
for its category. Invalidate that category's full-interval attribution. Do not
close an abandoned invocation using scope-end time. Other completed categories
can remain useful if their own status is clean. A cancelled scope, clock failure,
backward clock, ticket/count overflow or repeated begin cannot produce a valid
normal summary. Late/stale returns after generation change are ignored without
writing into the new interval. Ticket exhaustion stops further selection and
marks the affected category invalid; original execution always continues.

Do not initially hook the known setjmp recovery points (interrupts, traps and
render_pass). If ordinary unwinds invalidate the needed category, return that
limitation before proposing a second, separately reviewed recovery design.
Failing coverage is preferable to attributing unrelated later CPU to a lost call.

## Build and validation boundary

Five existing TUs would change in a NEW private fork:
main.cpp through its host scope include; gpu_sw_renderer.c; dirty_ram_interp.c;
current psx_cycles.c; current memory.c. Add one profiler TU and one C/C++ header.
The current base has 462 objects, so the
expected plan is 5 replacements + 1 addition, 457 reused and 463 linked objects.
No GPU command, SPU, CD, timer, interrupt, wait-plan or generated shard changes.
The exact object map and unchanged existing headers must be checked before build.

Pure tests must cover opt-out zero clocks, selected/unsampled paths, deterministic
selection independent of synthetic arguments, cap/overflow, nesting, stale tokens,
nonlocal-abandonment simulation, cancel/restore, errno and clock failure. Source
reversal must restore all original bodies; all early returns must be covered.
The first fixed ordinary_hits Square trial must retain begin/end/cancel 1/1/0,
present hold/resume, fixed SFC/commit, completed prompt/image and exit 0. Report
measured clock-call count, incomplete/truncation and overhead against current
unprofiled host timing. No new commands beyond the existing normal-control
allowlist are needed.

## How this leads to the next change

Large, adequately sampled sw_draw duration points toward source-level renderer
cost, retaining every canonical VRAM write. Large mmio_sync duration points toward
safe deadline/service bookkeeping, with all original event order retained.
Large static_validation duration motivates an explicit invalidation proof before
any host guard work is amortized; it does not authorize bypassing live code checks.
A large fallback_route value remains mixed and needs a further source-defined
split before claiming interpreter dominance. Invalid, sparse or clock-floor-sized
samples do not justify optimization or a broader observer. The first revision
is only a decision aid and must be approved before implementation/execution.

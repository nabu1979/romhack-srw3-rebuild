# Source-bound CD retry prefix: API and planner prototype

This is a private-use, unconnected prototype. It does not change an existing
runtime, generated shard or binary. No guest trial or speed result is claimed.

## Scope

The source candidate is the quiet retry of the CD library, from the native
FEA1C loop head through the taken FEBE4 backedge. The original path runs
VSync(-1), a RAM-only halfword getter, and RAM status tests. It performs no CD
MMIO or callback when the getter is zero. A taken backedge alone is insufficient:
the callback arm can rejoin it. The future adapter must authenticate the native
image, exact path, memory accessors, four stable loop recurrences and every
intervening boundary before offering a plan.

The exact recurrence is 72 guest instructions, 32 I-cache fetch calls (23
nonconflicting lines), five word stores, three MMIO reads (GPUSTAT once and
Timer1 twice), and 19 actual fast-none checks (14 emitted plus five CPS-entry
checks). The only changing endpoint GPR is V1, equal to the preincrement RAM
retry count. The RAM count increments once. Other GPRs, COP0, timing/load-absorb
state, stack writes and Timer1 sample must be fixed. The time quantum is learned,
not inferred from instruction count.

## New internal APIs

- gpu.c: read poll count/room; checked add strictly below the 1000th read.
- timers.c: read cycles to Timer1's next count, including HBlank fractional
  phase. Sysclock mode leaves no useful skip; legacy counter-read builds reject.
- psx_cycles.c: read the published mask-blind deadline and current sync lag,
  plus watchdog and PC-sample ceilings. It does not re-query device horizons,
  whose SPU query has diagnostic and lazy-configuration side effects.
- interrupts.c: read/guardedly advance exact logical fast-none and maintenance
  counts. It leaves the last-PC/cycle latch unchanged and does not cache an IRQ
  decision. A stale latch at or after the current cycle is rejected.

- cdrom.c: reject unadvertised CD-DA/XA-end/lid/deferred-data/warm-route and
  accelerated consumer-hold transitions; cap pending command, IRQ publication
  and the live data-read countdown directly.
- sio.c: reject already-due active IRQ, shift and ACK countdowns that a
  positive-only horizon would omit.

These APIs are emulation-thread internal, with no new debug command or logger.
The apply functions are not standalone permission to skip code. A connected
adapter must prevalidate all tickets, lease, source and memory before its first
mutation, and must not allow callback/reentry/thread switching between commits.
Checked standalone apply wrappers retain no-change refusal. The native adapter
uses separate internal validated-commit halves after all guards pass; there is
no remaining fallible commit after the first mutation. GPU/IRQ counter commits
precede clock advancement.

For current cycle C, device-synced cycle S and lag L=C-S, an admitted n-loop
prefix with D=n*q uses the original clock/device paths:

1. advance D-L
2. canonical MMIO sync
3. advance L

D must be strictly before every published device/service event and admitted CD transition, Timer1 count,
watchdog and PC sample, and L<q. Profiling hooks, deferred charges, replay,
freeze, conservative mode and scaling reject. GPU poll and IRQ maintenance
counts stop one read/check short of their respective thresholds. The next
original iteration performs all threshold/event processing. CD, DMA, SIO,
Timer, IRQ and SPU processing is neither removed nor reordered.

## Validation

Run `./run_tests.sh` here. O0, O2, NDEBUG, UBSan and ASan pass. Leak checking is
disabled for ASan because LeakSanitizer is unavailable under this environment's
ptrace supervisor; address/undefined checks remain active.

The differential harness compiles the complete pinned original timers.c and
psx_cycles.c with only the added APIs, plus the source-extracted original
GPUSTAT function. Other devices are deterministic stubs. It compares the full
timer snapshot, GPU poll state, clock/sync/deadline state, device advance totals,
logical IRQ counts and unchanged latch against original-loop execution. It
checks masked CD boundary processing, GPU poll-hack off/on, Timer1 ticks,
maintenance rollover, sparse observer boundaries, and no-change rejection.

Separate tests compile the full original cdrom.c and sio.c guard locations and
check quiet/refusal boundaries against synthetic host state with no mutation.
This is not a full real CD/DMA/SIO-state differential. The companion native
adapter supplies original-function recurrence and delivery tests.
The planner uses representative fixed charge offsets in tests; actual quantum,
lag and load-absorb fixed points must be observed and revalidated by the adapter.

The patcher verifies all six original TU hashes. Removing the six additions
and includes byte-restores every input. It produces only an overlay under a new
private output. Existing binary/header/source files are not changed.

Example:

```
python public/visual-skip-cd-wait-v1/prepare_api.py \
 --source-root private/psxrecomp-visual-wait-v3 \
 --output-root private/visual-cd-wait-api-v1 \
 --private-root private
```

## Diagnostic and remaining adapter limits

Fewer host service calls, deadline queries, memory trace records and fetch
helper calls are expected. Their diagnostic histories are not claimed identical.
Logical guest stores/MMIO and maintenance scheduling must be retained. Watch,
record/replay, overlay callbacks, executable/watched stack words and unproven
contexts must reject. No diagnostic ring is fabricated.

Required source pins include both native shards, dispatch, runtime headers,
cache/timing/memory implementations and BOOT instruction signatures. The future
adapter also needs explicit generic-VSync-HLE rejection, authenticated native
backedge delivery, every-boundary invalidation, epoch/lease reset, checked
normal-memory commit and synchronous pre-mutation revalidation. None is
implicitly supplied by the six-TU APIs.

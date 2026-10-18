# Bounded host component sampling, v1

An explicit test-only diagnostic over the frozen combined SFC ordinary_hits /
visual CD-wait-v3 binary. It does not optimize or bypass game work. All original
GPU raster/state updates, native/interpreter execution, code checks, MMIO device
synchronization and scope finalization remain in order. No guest arguments,
addresses, PCs, register/RAM values, input or per-function dynamic records enter
the new API or its output. Old observers/profilers are not enabled or queried.

## Delivered result

One isolated fixed Square battle passed: begin/end/cancel 1/1/0, held presentation
sequence 1 then resumed sequence 2, SFC fixed publications 325/357, original
commit tail once, completed next prompt GM 575/900 and EN 80/80, process exit 0.
The ordinary control allowlist is unchanged. Original state, fixture, binary,
objects and protected source/header hashes remain unchanged.

The new summary completed without errors or unfinished samples. Three categories
hit their selection caps. Consequently **this run does not establish the dominant
CPU component**, and its selected-call times must not be extrapolated into whole-
interval cost or summed into CPU percentages.

| Fixed category | Calls | Selected/completed | Selected CPU ns | Maximum ns | Capped |
|---|---:|---:|---:|---:|---:|
| sw_draw | 409,010 | 4,096 | 8,070,262 | 191,145 | yes |
| fallback_route | 7,262,199 | 4,096 | 7,815,802 | 1,615,786 | yes |
| mmio_sync | 2,866,639 | 701 | 698,481 | 49,524 | no |
| static_validation | 19,789,320 | 4,096 | 2,284,792 | 213,477 | yes |

All incomplete/error counts are zero. There were 25,980 clock reads, within the
32,770 bound. Whole-scope owner-thread CPU was 6.411173325 seconds. The external
unchanged endpoint harness observed 6.435054454–6.435211591 seconds wall and
6.52 seconds aggregate process CPU, including all process threads. Its begin
and end detection use 50/100 ms polling, CPU counters have 10 ms granularity,
and the endpoint extends through resumed presentation.

Prior uninstrumented v3 measured about 6.000 seconds wall / 6.05 process CPU.
This is a single historical comparison, not a paired overhead benchmark. The
rough +0.43 wall / +0.47 CPU difference cannot be assigned wholly to sampling.
No speed improvement is claimed. Any optimization assessment requires a sampler-
off, otherwise matched comparison. The optional feature audit remains enabled
for this lifecycle/presentation verification.

Cap arrival time and call position are deliberately not recorded. A capped
category contains prefix samples of unknown temporal coverage. `valid=1` means
its completed raw samples have no detected timing/ticket fault; it does NOT
cancel `truncated=1` or imply full-interval attribution. `sampling_attribution_clean`
is therefore false in this run. All durations are inclusive; fallback_route
includes native/overlay callees and an IRQ pump and is not interpreter-only CPU.
MMIO may include CD, DMA, timers, interrupts and SPU. Do not sum these categories.

The before image matches the immediately preceding v3 trial exactly. After and
completed images match its stats/menu but differ in the map animation box
(447,265)–(515,337). All three images match the earlier v2-square001 trial exactly.
The process exited normally after the ordinary quit request; its response was
`emu busy or frozen`, so a positive quit acknowledgement is not claimed. SDL
software/dummy drivers were used. Listening and physical-button testing remain
unverified; the one-frame Square was the existing synthetic normal-control input.

## Exact scope and function insertion

The new include is first in five copied translation units. The existing host
record function accepts only its existing begin/normal_end/cancel transition;
no lease or game identity reaches the sampler. The initial clock is after the
accepted begin cleanup/admission audit. The terminal clock is after original
end/cancel cleanup and before terminal formatting. Initial begin catch-up/flush
is outside this interval. Scope timing is not all-transition overhead.

Instrumented functions, each with entry and every ordinary return:
- All nine public software draw bodies: flat/gouraud/textured/shaded-textured
  triangles, flat/textured/scaled-textured rectangles, plain/shaded lines.
  This excludes fill/copy/upload, GP0 assembly, setters and per-pixel hooks.
- dirty_ram_dispatch, including its native-mixed inner call and IRQ pump.
- psx_devices_mmio_sync, including original batch flush, freeze tick early exit,
  service-to-now or deadline recomputation.
- dirty_ram_text_native_ok_ranges_from, including all original live page checks
  and any memcmp. The returned result is never recorded.

The source-pinned brace-aware patcher preserves original statements and returns.
Three early draw returns, one fallback return, one early MMIO return, and six
static-validation returns are covered. Integer return expressions are evaluated
once before sampler leave. There is no new wrapper frame around fallback, no
RAII, no setjmp/longjmp interception and no scheduler recovery hook. Host token
locals/calls still perturb layout and performance; this is not a transparent
trace or cycle-equivalence claim.

## Bounds, tickets and opt-in

Set `PSX_SRW_COMPONENT_SAMPLING=1` explicitly. Other values have zero clocks,
zero summaries and an inactive fast gate. TLS confines measurement to the scope
owner thread. All APIs preserve errno; no allocation or lock occurs per call.
The pure core is compiled once inside component_sampling.cpp.

Four independent fixed-seed host PRNGs choose uniform gaps 1..(2N-1), with mean
N = 64, 1024, 4096, 4096 respectively. No game state or RNG influences selection.
Unselected calls perform an active check, bounded host count and countdown work,
without clocks. Selection stops at 4096 per category; call counts remain bounded.
The maximum is 32,768 invocation clocks plus two whole-scope clocks.

There are 16,384 fixed ticket slots (~147 KiB TLS storage), never reused within a
scope, and a monotonically changing 49-bit generation. Generation exhaustion
fails closed. A normal leave can consume only its own live ticket. Nonlocal
exits and scope termination inside a sampled call leave unfinished tickets;
finish discards those, reports incomplete, and invalidates their category.
It never closes them at scope-end time. Late returns cannot enter a newer scope.
Cancellation/repeated begin, overflow, invalid clock and backward clock mark
invalid results without changing original game/scope behavior. Other clean
categories can remain independently useful after one category's abandonment.

The one terminal line has four fixed category objects and bounded scalar fields
only. No variable list or per-sample record is retained. Clock cost is included
in reported sample durations. The separate 4096 empty-bracket host calibration
read 566,703 ns total (maximum 44,536 ns), with zero failures. This single host
calibration is not subtracted or treated as a constant cost of all runtime clocks.

## Build / reproduction

From repository root:

```sh
public/visual-skip-component-sampling-v1/run_tests.sh
python3 public/visual-skip-component-sampling-v1/prepare.py \
  --output private/visual-component-sampling-v1
python3 public/visual-skip-component-sampling-v1/build_o2.py \
  --prepared private/visual-component-sampling-v1 \
  --output private/visual-component-sampling-native-o2-v1
python3 public/visual-skip-component-sampling-v1/run_trial.py \
  --binary private/visual-component-sampling-native-o2-v1/SRW3_UI_Native_Prototype \
  --run private/visual-component-sampling-square001 --port 4553 --square
```

Outputs must be new absent private paths; choose fresh names/port to repeat.
Prepared files: five copied TUs, copied lifecycle include, two new headers,
pure core source and adapter source. Build replaces main, gpu_sw_renderer,
dirty_ram_interp, psx_cycles and memory; adds component_sampling. It reuses
457 old objects and links 463. Existing headers are retained; only new includes
have precedence. Actual compiler dependency files confirm every changed TU used
the new header, main used the copied lifecycle include, and the adapter used
its pinned pure core. No generated shard was changed.

The original binary SHA is a3cda537b7ccd06b977bc9c5b2e991426185c80befdefd271d464f470658330f.
The new binary SHA is f37b80513b7a2a629f0b6b6db351c09464ed5a159ef876695cda98d68d4528d5.
All older frozen packages remain unchanged. Game images/generated sources stay
private; this package contains authored insertion machinery and result metadata.

## Validation and next decision

Thirteen pure suites pass at O0/O2/NDEBUG/UBSan/ASan. They cover disabled clocks,
exact maximum reads, deterministic independent selection, all ticket/generation
edges, nested/abandoned/stale returns, cancellation, clock failures/rewinds and
counter/sum overflow. ASan uses detect_leaks=0 because LeakSanitizer cannot run
under this environment's ptrace. This does not claim leak checking. Source
pin/reversal/lexical tests and C/C++ ABI/errno/TLS/fixed-summary tests also pass.

Proposed v2, not implemented here: retain all logic, categories and hard caps,
but use fixed mean gaps 256 / 4096 / 4096 / 16384. With this run's counts, nominal
selected counts would be about 1598 / 1773 / 700 / 1208, comfortably below 4096.
These are planning expectations, not guaranteed coverage of another run. The
same fixed battle should be checked once; if any cap or incomplete appears it
must remain explicit. Only the core-containing adapter TU needs replacement;
the five copied/instrumented TUs can be reused because their C header is unchanged.
A complete sparse sample can guide a source-level hypothesis, but inclusive
route timings still cannot identify interpreter-only work or exact CPU shares.

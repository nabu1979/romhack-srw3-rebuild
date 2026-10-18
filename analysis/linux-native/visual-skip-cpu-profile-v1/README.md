# Private host-component CPU diagnostic, revision 1

This is an opt-in diagnostic companion to frozen visual wait-v2. It does not
change admission, wait compression, game code, device clocks, rendering,
CD inputs, SPU voices, or output-scope finalization. It is not an optimization.
No additional license grant is made.

## What is measured

Only the emulation thread owning the accepted host output scope is active in
this profiler. CLOCK_THREAD_CPUTIME_ID measures CPU consumption, not wall time,
blocked waiting, the SDL callback thread, or renderer worker threads.
The start is immediately after quiet becomes true; the end is immediately
before quiet becomes false, after the original output flush. Begin/normal-end/
cancel remain the separate existing lifecycle counters. The initial catch-up
before quiet(true) is excluded; the subsequent entry output flush, exit catch-up
and output flush are included. Reanchor after quiet(false) is excluded.

The fixed summary has exclusive, non-overlapping CPU intervals:

- gpu: the existing gpu_write_gp0 body, including command assembly, software
  rasterization and transfers invoked there. GP1 and unrelated GPU work are
  unclassified. Calls count GP0 writes, not primitives.
- spu: productive spu_catch_up after its original no-work/reentrancy guard.
  Calls count productive catch-ups, not every SPU access. Original render/mix,
  voice/reverb/CD consumption and output-suppression decisions run unchanged.
- cd: the complete original cdrom_advance body. Nested SPU CPU goes to spu.
- audio: the original sdl_audio_pump body. Nested SPU CPU goes to spu.
- unclassified: everything outside those brackets, including generated guest
  execution, interpreter/VM work, DMA/MDEC/SIO/timer/IRQ/scheduler work, host
  maintenance, diagnostics and measurement overhead. This is NOT a VM timing.

GPUSTAT and timers_read entry counts copy no arguments, returned values,
addresses, PC, input values or other guest fields. They indicate polling volume,
not a proven wait instruction or timing cost. No IRQ boundary gets a clock read.

The per-thread stack assigns each interval once, including same-category
recursion. Tickets are never reused across intervals. A bad/abandoned bracket,
clock failure/backward clock, or stack overflow marks valid=0. Do not interpret
that run's attribution. An unfinished GPU bracket is possible after unusual
configured callbacks, fatal halt or a render-pass unwind; it must not silently
be treated as a complete measurement. Closing the scope resets all measurement
stack state. Other threads are inactive and do not mutate the owner's counters.

## Diagnostic cost and interpretation

Every measured visit uses two CPU clock reads. All clocks and component call
counts are reported. There is no sampling, elapsed-time extrapolation or
subtracted overhead estimate. The raw component intervals include some clock
and wrapper cost; the remainder includes other profiler cost. The host-only
empty-wrapper calibration in clock-overhead.log cost about 60.15 ms for 200,000
visits on this executor (about 301 ns per empty visit). This is only an overhead
warning, not a portable correction or a guest benchmark. Millions of cheap CD
visits can distort attribution materially. First examine call/clock counts;
large measured time with tiny empty-wrapper-adjusted scale is inconclusive.
If overhead dominates, narrow the measured work or use a separately reviewed
sampling version rather than treating these raw numbers as product performance.

For valid=1, total_ns equals unclassified_ns plus the four exclusive ns buckets.
Use the largest clearly significant bucket to choose the next source review.
A large remainder plus many timer/GPUSTAT reads is a candidate for another wait
review, not proof that those reads account for the remainder. No GPU/CD/SPU work
may be discarded on the strength of this diagnostic.

## Preparation and isolated build

From the repository root:

```sh
python public/visual-skip-cpu-profile-v1/prepare_profile.py \
  --source-root private/psxrecomp-bullseye \
  --boot private/project/disc/SLPS_025.30 \
  --generated private/project/generated \
  --output-root private/psxrecomp-visual-cpu-profile-v1 --private-root private
```

The output path must be absent. All original component files, the wait-v2 chain,
BOOT/native source and authored dependencies are hash checked. No original is
edited. --overlay-only emits just the required overlay for a source-check build.

Relative to the successful wait-v2 O2 binary, replace these five objects:

```
runtime/src/main.cpp
runtime/src/gpu.c
runtime/src/spu.c
runtime/src/cdrom.c
runtime/src/timers.c
```

Add exactly one new C++17 object:

```
runtime/src/visual_cpu_profile.cpp
```

Use the existing O2 compilation flags/defines, with the new output's runtime
include directory first. The new main also includes the new generated host .inc.
No shared existing struct or ABI declaration changes. The new C/C++ header uses
thread-local storage and is tested in both languages. Reuse all wait-v2
interrupts/cycles/memory/wait-plan/wait-runtime/shard172 and title/bridge objects.
The output runtime.cmake includes the extra profiler TU for a full new build.
Check every reused/changed object hash as in prior isolated builds.

Enable only for the fixed test run:

```sh
PSX_SRW_VISUAL_SCOPE_AUDIT=1 PSX_SRW_VISUAL_CPU_PROFILE=1 <existing test harness>
```

Both values must be exactly `1`. A single fixed `[srw-visual-cpu]` line is printed
at scope release. No accepted scope means no profile line; retain the admission
failure separately. Existing begin/end/cancel, wait applications, held/resumed
composed present queue, expected next prompt and exit status remain acceptance
requirements. Do not compare this diagnostic wall time to an uninstrumented
product as a speed result. A timing-invalid run still preserves original feature
behavior but cannot establish the requested CPU breakdown.

## Existing evidence and remaining acceptance gaps

The parent reported wait-v2 square001: begin1/end1/cancel0, 136356 wait
applications, composed present held then resumed, expected next prompt and
exit0. Existing baseline diagnostic003 and wait-v2 square001 decoded composed
before-present images match pixel-for-pixel (640x480); after-present images also
match. The parent owns the native validation record. This supports those display
boundaries, not complete architectural/RNG state equality or broad branch
coverage. The current title gate remains an experimental fixed-route gate.

For comparison, retain the same copied original state and normal input sequence,
all refused trials, original files/binary hashes, and visible unit/HP/EN/menu
state. Existing normal screens can check subsequent menu control and absence of
skip carryover. Do not bypass the SFC save block to generate a comparison state.

### Audio finalization and untested listening

The unchanged normal-end scope catches SPU up while output is still quiet,
drops its generated output FIFO, then clears the legacy SDL queue or resets the
DRC output bridge under the existing SDL audio lock. It releases quiet and
reanchors host pacing/fade. This prevents already-generated suppressed output
from being drained as a queued burst after release.

Canonical CD/XA input FIFOs and SPU voice/mixer state are intentionally retained;
they belong to the original running guest. They cannot safely be cleared just
to make future sound disappear. The original guest cleanup still executes.
Already submitted OS/device audio is outside a complete zero-latency guarantee.

All cited native trials used SDL_AUDIODRIVER=dummy. There has been no audible
capture or listening verification. An ordinary audible test must still check:
no delayed battle-sound burst, no stuck silence, expected BGM after return,
and restored next-menu sounds. Image equality and the lifecycle counters do not
prove these audible properties.

## Local verification

`sh public/visual-skip-cpu-profile-v1/run_tests.sh`

Pure core and adapter tests cover nesting, recursion, clock failure/backward
clock, missing/stale/misordered tokens, overflow, inactive/other-thread behavior,
exact opt-in, real host-only setjmp/longjmp abandonment, and a fixed output vocabulary. Source checks reverse every wrapper
and insertion to the exact original bodies and preserve all wait-v2 TUs/shards.
No guest process is executed by these tests. Real runtime compilation, link and
fixed-battle profile execution are separate parent-owned validation steps.

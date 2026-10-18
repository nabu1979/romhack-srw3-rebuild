# Remaining visual-skip cost: wall time versus host CPU

## Established result

The CD retry v2 fixed Square run applies34,107 prefixes and preserves the
strict normal visual tail, fixed SFC results/commit, held/resumed presentation,
next prompt and exit0. Active-scope host observations span6.531544s versus the
prior combined6.537253s. These separate single runs show no demonstrated wall
improvement. They have no same-interval child CPU measurement.

Earlier non-SFC wait-v3 measurements had CPU close to wall elapsed, but those
are a different revision/outcome/context. They cannot classify the current
6.53s interval. Application or boundary counts are not CPU proportions.

## Source inspection of the actual linked paths

The new binary reuses main.cpp and audio from visual-wait-v2, as recorded in its
object map. The following inspected code remains in the actual linked binary:

- main.cpp:9149–9153: active visual scope sets skip_pace and returns before normal
  software present and frame pacing. The outer VBlank epilogue at10644 also
  returns on skip_pace before its frame_pacer_wait. The ordinary fixed59.94/60Hz
  frame cap therefore does not remain on this normal active route.
- main.cpp:4274–4402,4851–4875: active audio uses discard_output. Canonical
  spu_catch_up still runs. The path skips SDL queue and DRC fill/backpressure,
  pops/drops produced host output and returns before enqueue/rab_push. The
  callback outputs silence while quiet. Thus normal audio queue pacing is not
  a demonstrated remaining delay.
- srw_visual_skip_runtime_host.inc:134–162: begin/end still do canonical SPU
  catch-up and host queue flush/reset. The SDL queue/bridge lock at these edges
  can wait for the audio thread. There is no proof its duration is zero.
- The held-frame redraw helper can call SDL_RenderPresent while active after
  expose/resize/size-change. It does not rewrite the renderer's vsync setting,
  so an exceptional redraw can block. A steady dummy-window run is not proof
  of all display/back-end behavior. Normal release forces a present after
  reanchoring; the current observed endpoint includes this resumed presentation.
- The capability rejects render/present threads, frame generation,
  interpolation/smooth60, netplay/replay, pause/UI capture and other turbo modes.
  A capability change cancels the scope; it is not permission to bypass those
  modes' waits.
- CD sector/command/IRQ deadlines use guest cycle counts. They must continue to
  execute; they are not host sleep deadlines. The only host_ms call in cdrom.c
  is existing burst accounting, not a rate limiter. ISOReader performs
  synchronous file seek/read (599–708), which can block on storage. No read is
  removed, cached differently or replaced by fabricated data in this proposal.
- The existing debug command safe point locks its host I/O mutex but does not
  wait for a command; the condition-variable response wait is on the I/O
  thread. Maintenance and control polling remain necessary and unchanged.
- Scheduler preemption, file I/O, host locks, audit formatting and actual
  GPU/SPU/CD/guest computation still contribute. Static inspection alone cannot
  partition their elapsed cost.

Independent source review agrees that the ordinary pacer and audio backpressure
are bypassed; the exceptional held-frame redraw and edge locks remain caveats.
No runtime optimization or observation change is included here.

## Smallest next measurement

Use the already-built native-v2 binary, original copied slot7, fixed
ordinary_hits fixture, software SDL dummy, the same one-frame Square and
existing lifecycle audit/control allowlist. Do not rebuild or query a profiler.
Keep the presentation-pending proof and begin1/end1/cancel0, SFC commit/result,
completion image and exit checks.

In a separate harness revision, at the existing begin-observed and normal-end
plus present-resume observation points:

1. Bracket a single read of /proc/<owned-child-PID>/stat with host monotonic time.
2. Parse only fields14/15 (utime/stime), using the final closing parenthesis to
   delimit comm, and sysconf(SC_CLK_TCK). Retain no raw stat line, process name,
   other fields, guest data or PC values.
3. Save only fixed host endpoint times, read-duration bounds, summed CPU ticks,
   clock tick rate and final delta. Reject missing/reused/exited PID or backward
   counters rather than substituting a measurement. The harness owns the live
   Popen process at both reads; it must not search for another process.
4. Report wall elapsed and process user+system CPU for the same observed
   interval. Process CPU sums all child threads, including audio/control work,
   so it may exceed wall and is not emulation-thread CPU alone.

There are two /proc reads and four monotonic calls, no per-call clock and no
new runtime logging. Endpoint detection still has existing50/100ms polling
uncertainty, and release includes the first resumed present. Do not call it the
exact quiet interval. A paired prior-combined run may be useful only after the
new interval is classified; one successful v2 run is sufficient for this split.

Interpretation: CPU approximately equal to elapsed supports an aggregate CPU
work bottleneck for this host trial. CPU materially below elapsed leaves
blocking or scheduler descheduling as candidates; it does not by itself prove
CD, audio or an intentional frame cap. A difference within endpoint/tick
uncertainty is inconclusive. If thread attribution is subsequently required,
first seek approval for the existing two-boundary emulation-thread clock
companion; do not add a high-frequency profiler or dump function/PC samples.

## Next decision after measurement

If aggregate CPU dominates, inspect removable host bookkeeping or a separately
proved recurring native wait, not guest CD/SPU/GPU operations or their clocks.
If substantial non-CPU elapsed remains, narrow the already-identified host
lock/I/O/redraw paths with a separately proposed fixed-category timing scope.
Neither result authorizes widening guards, disabling sampling, changing event
order or dropping device processing. Audible output remains unverified because
these trials use SDL dummy.

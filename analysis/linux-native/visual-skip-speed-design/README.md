# Speed investigation after visual v6

The fixed-state parent trial accepted exactly one begin and one normal end,
with zero cancellations. The existing composed-present request remained pending
for at least 37.168 seconds and completed after normal resume. This establishes
output suppression/resume, not acceptable skip latency or a measured speedup.

The subsequent full-O2 parent trial square009 used a one-frame default-pad
square press and again reached begin1/end1/cancel0 with held presentation and
resume. Its audit observations span 11.020 seconds, while the process CPU-time
observations advance 11.08 seconds. These are polling bounds, not exact event
timestamps, but they identify a CPU-bound remaining wait. The five-frame trial
square008 did not admit a scope; the runtime's pending synthetic-input refusal
is sensitive to that duration. Physical held input does not use that debug gate.

## Source findings

- The active early return precedes normal/manual-turbo/frame-pacer waits.
  Its epilogue also carries skip_pace. Render threading is a refused capability,
  so its outer callback returns immediately in the supported profile.
- Audio sink bypasses host enqueue/backpressure but runs canonical SPU work.
- The current native baseline and replacement objects use Debug with no -O flag.
  Guest CPU execution, software GPU rasterization, SPU sample generation, normal
  device/IRQ processing, and feature validation still consume host CPU time.
   Their individual relative costs have not been measured.
- Existing idle_skip is disabled in this trial. Its implementation compresses
  repeated invariant poll iterations toward guest device deadlines. The extended
  stack-timeout form requires audited sites. Title-specific equivalence and
  profitability are not established by the runtime comment or this inspection.

## Minimal next checks

1. Isolated optimized build, preserving the pinned instruction/state semantics,
   compared against its own same-build no-square baseline. No timing improvement
   is promised before that comparison. Host child CPU time versus wall time can
   distinguish computation from waiting without reading guest state.
2. Statically prove the title's VSync/poll loop shape before a scoped idle-loop
   optimization. Keep real device deadlines, canonical SPU/CD/IRQ work, real
   timeout branches, and the same final registers. Do not enable a generic
   runtime optimization globally merely because a visual lease is active.
3. Reducing script frame counters or skipping whole animation bodies is a
   different semantic change: input, FX RNG, interrupt and voice progression
   can change. It cannot inherit v6's equivalence claim.

## Audio cleanup boundary

spu_catch_up generates every owed sample even when output is suppressed. Each
rendered sample still consumes CD input and advances voice/ADSR/reverb/IRQ state.
Release catches up while quiet, discards SPU output, clears the SDL queue/resets
the DRC output side, then resumes. This prevents old host-output backlog replay.
The CD input FIFO is canonical guest state, not host output. Flushing it or
stopping voices would change that state and needs a separate title semantic
proof; neither is a safe general-purpose residual-audio cleanup. Actual audible
behavior was not established with the dummy audio device.

All v6 files remain unchanged. This directory contains authored analysis only.
The separate wait-v1 implementation now contains the scoped loop planner and
runtime patch recipe. Its unit/fakehost tests do not establish native speed.

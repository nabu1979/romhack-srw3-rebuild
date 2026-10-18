# Existing backend-category query: static review

Reviewed 2026-10-18. No guest process or command was executed for this review.
This is a proposal for one bounded performance classification, not a new observer.

## Recommendation

Before implementing another component profiler, the parent can decide whether to
use the existing fixed-category response once while presentation is demonstrably
held. It can distinguish predominantly interpreted execution from compiled
execution and GP0 work without per-call clock instrumentation. It cannot name a
hot game function or prove that a loop is idle.

The reviewed request shape is `{"id":1,"cmd":"phase_profile","window":1}`.
Do not use the default ten-second window for a scope lasting only several seconds.
The parent owns the actual run and any harness change.

## Exact response contract

The successful JSON contains these eighteen keys and no variable-length records:

`id`, `ok`, `window_s`, `samples`, `interp_samples`, `interp_share`,
`native_samples`, `native_share`, `static_samples`, `static_share`,
`gpu_samples`, `gpu_share`, `other_samples`, `other_share`, `exc_samples`,
`exc_share`, `samples_total`, `interp_total`.

The request's id is echoed, ok is true, and window is clamped to 1..62 seconds.
The six categories are fixed. Exception is an overlapping annotation, not a
sixth partition member. Cumulative totals are process-lifetime host sample counts,
not guest cycle or frame counts. There are no PC, addresses, registers, guest
memory, controller values, function names, guest timestamps, or per-function rows.

## Handler and common dispatch side effects

Source: approved runtime `debug_server.c:15620..15664`.

- Reads existing phase counters and a host `CLOCK_MONOTONIC` timestamp.
- Does not clear counters, enable a sampler, change an environment setting, or
  request a new sample. No guest memory accessor or input getter is called.
- Does not run a guest callback, advance guest time, or change pause/pacing.
- Serializes a bounded response through the existing response buffer. Standard
  host formatting, allocation if needed, socket delivery and synchronization cost
  remain; it is not literally free or free of host writes.
- `process_command` temporarily increments/decrements the ordinary lockstep
  recording-suppression counter around every handler. The getter does no guest
  work inside that interval. The common poll also refreshes its host watchdog.

`phase-profile-source-check.json` proves these handler/dispatch bodies match the
source used by the wait-v3 build plan, not only the original runtime mirror.

## The collection mechanism is broader than this response

At debug-server startup, the original runtime starts a roughly 1 kHz sampler.
Its fixed counters read the existing execution-backend tag. The same pre-existing
thread separately updates native/static function-address histograms. The reviewed
handler does not read those histograms or cause them to be armed. Thus the query
and response path are fixed-category-only, but the underlying original collector
must not be described as collecting only fixed categories.

`phase_hot`, `gcp_ring`, host-PC samples and address/function histograms are out of
this proposal. No such commands or dumps were performed or added. If use of a
collector that also maintains the old histogram is unacceptable, do not query it;
prefer the independent narrow host-component profiler described in README.md.

## Interpretation and an uncontaminated window

- This is wall-time statistical sampling, not emulation-thread CPU accounting.
  Host descheduling and timer cadence can bias it.
- The current partial second is excluded. A one-second result covers the prior
  complete monotonic second. Query at least two seconds after an observed begin,
  and only if the lease is still active before and after the response and the
  present request remains pending. Otherwise label it mixed/unusable.
- Record request/response host monotonic times to bound the selected second.
  Do not assume that the time of sending is the time of handling.
- Existing tags are plain/volatile cross-thread data, not an atomic snapshot.
  The implementation lacks a formal C memory-model consistency guarantee.
  Reject a zero-sample or internally impossible response. Do not present its
  rounded shares as exact or use it as an equivalence/safety proof.
- The backend tag is distinct from `g_dirty_interp_active`, whose wrapper may
  remain set while compiled native callees execute. That wrapper flag was the
  earlier false rejection cause and must not be used as a performance proxy.
- Static/interpreter categories include runtime work performed under their
  caller's tag. GP0 is specially tagged, but CD/SPU/timer/device service generally
  are not separately tagged. A large static share does not mean game arithmetic,
  and a large interpreter share does not establish which script is responsible.

## What the result would decide

- Predominantly interpreter: inspect the already approved static registration /
  compiled-dispatch eligibility path first. Do not bypass dirty/native guards.
- Predominantly static: prioritize source-bound remaining VSync/MMIO wait loops
  or common runtime call overhead, not more empty-reset micro-optimizations.
- Predominantly GP0: use low-frequency completed-command/upload timing to separate
  raster work from per-word staging. Canonical rendering must remain intact.
- Mixed/other or inconsistent: use the independent low-frequency component
  profiler; do not infer a bottleneck from the invalid result.

None of these outcomes by itself authorizes bypassing original guest instructions,
events, GPU work, SPU canonical progress, or CD input.

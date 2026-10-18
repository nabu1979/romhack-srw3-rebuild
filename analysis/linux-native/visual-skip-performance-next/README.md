# Remaining cost: evidence and next measurements

Private source/report only. Frozen earlier revisions are unchanged.

The accepted CPU-profiler trial (visual-cpu-profile-square001) reported valid1,
begin1/end1/cancel0, wait applications136356 and normal exit. It measured:

- total emulation-thread CPU 12.403453473 s
- unclassified 8.757202916 s
- GP0 writes 1.846142315 s / 5,022,275 calls
- productive SPU catch-up 0.404454938 s / 11,010 calls
- CD advance 1.392909599 s / 6,915,639 calls
- audio pump excluding nested SPU 0.002743705 s / 3,184 calls
- GPUSTAT reads 726,680; timer reads 1,455,860
- 23,904,218 clock reads; incomplete0/errors0

These are measured diagnostic intervals, not product performance shares. The
host-only empty-visit calibration cost about 301 ns per two-clock visit. Applying
that rate merely as an illustration to the clock count gives roughly 3.59 s of
potential diagnostic cost. It is NOT a valid correction to subtract from this
run: cache, scheduler, nesting and call-body effects differ. Do not call the
remaining unclassified interval VM time.

The first actionable source issue is independent of that attribution: wait-v2
performs a full ~258-byte Planner reset at every unrelated boundary even when
already empty. The new wait-v3 isolates that host-only redundancy. It preserves
all existing event/guest work and needs only one replacement object.

## What diagnostic OFF actually changes

PSX_SRW_VISUAL_SCOPE_AUDIT unset or 0 does not disable the feature. The active
wait flag is based on the lease transition/generation, independently of the audit
flag. The planner, all proof guards, normal stores and cycle advance are unchanged.

OFF removes the wait-reason/plan-counter increments and authored stderr reports.
It does not remove the native proof/duplicate snapshots, reset calls, applications
counter, the Planner Decision out-write, title admission counter additions, or
host lifecycle/admission counter additions. The latter title/host counts are
much lower frequency. No original runtime observer or debug behavior is changed.

For a product-like comparison, use the existing non-profiler baseline and wait-v2
binaries with both PSX_SRW_VISUAL_SCOPE_AUDIT and PSX_SRW_VISUAL_CPU_PROFILE unset,
all other accepted profile settings identical. Measure an actually observed held
present queue; a request that writes immediately before scope begins is not a
speed result. The parent found the first clean harness staged too early: the
successful fixture took about six seconds from Square to scope begin. Those
initial no-pending trials are unmeasured, not evidence audit OFF broke admission.

If lifecycle visibility is needed without the hot counters, a separate revision
can gate wait-reason/plan counters on a new exact opt-in while retaining the
three existing host transition counts. This should be applied equally to both
comparison revisions; it is not included in wait-v3's one-change equivalence test.

## Lower-overhead component profiler, if still needed

Prefer narrowing bracketed work over periodic one-in-N sampling, which can alias
periodic command patterns. Keep the thread-local exclusive accountant and fixed
labels but change the GPU/CD boundaries in a new separately pinned companion:

- GPU: time completed gp0_execute_command and gp0_commit_cpu_to_vram. These cover
  command execution/rasterization and completed upload commits. Count GP0 words
  only. Polyline work and per-word staging remain unclassified unless separately
  bracketed. Do not label this all GPU CPU.
- CD: time existing actual sector read/decode/delivery and CDDA productive work
  after original due predicates, plus pending-command completion if needed. Count
  all cdrom_advance calls only. Empty countdown/controller checks are unclassified.
  Preserve each existing return and predicate evaluation; add no duplicated guest
  read to decide whether to time.
- Keep productive SPU and host-audio brackets (already low count), and count-only
  GPUSTAT/timer reads. Never time every IRQ edge or log its guest address.

The GPU command/upload and CD productive boundaries need exact-body source
reconstruction and nested/unwind tests before use. Their result would be narrow
work attribution, not a way to omit guest rendering, GPU transfers, SPU voice/CD
input state, or CD events. A large remainder with many MMIO polls motivates a
source-bound wait review; counts alone do not establish that loop's CPU share.

No new guest observation, value/PC logging, GPU/CD/SPU work omission, or old Redux
observer execution is proposed or performed here.

## Subsequent audit-OFF comparison reported by the parent

With the present request moved to seven seconds after Square, both runs actually
observed the held queue and later resumed. From that late staging point to
release, baseline measured 12.637 s wall / 12.79 s child CPU; wait-v2 measured
5.924 s wall / 6.00 s child CPU. Both exited normally and their full composed
before/after images matched. This is one paired remaining-time comparison, not
full scope duration or a population performance estimate. It confirms audit OFF
does not disable the feature. The authoritative record is
../visual-skip-wait-v2/clean-timing-validation.json.

## Subsequent wait-v3 result

The parent reports begin1 / normal_end1 / cancel0, 136356 applications, identical
decision output, identical full before/after images, and exit0. The same late
remaining-time test measured 6.052 s wall / 6.12 s CPU versus wait-v2's 5.924 s /
6.00 s. This single comparison, with possible concurrent compile interference,
does not establish a speed improvement. The idempotent reset is valid but should
not be treated as the principal remaining cost.

The next proposed bounded classifier is reviewed in phase-profile-review.md.
Its source/response checks are static only. No command was executed. It is a
coarse backend hint, not a replacement for CPU accounting or a source proof for
further wait compression.

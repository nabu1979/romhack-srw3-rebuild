# Fixed-category survey of the remaining VSync work

Local private experiment, 2026-10-18. Earlier revisions are frozen.
No new license grant. This companion does not shorten any loop.

## Why these five counters

Earlier CPU instrumentation made almost 24 million clock reads, so its timings
are not product cost shares. The low-frequency IRQ summary showed roughly
32 million entries, but count frequency does not identify CPU cost. The phase
sampler's static category also includes runtime work.

Source review found a concrete residual wait family: three library flag-wait
call blocks repeatedly invoke VSync(-1). A stable negative query performs one
GPUSTAT read and two Timer1 count reads. That shape is compatible with the
previous approximately 726,680 / 1,455,860 read counts. Compatibility is not
attribution. The three selected callers may account for little or none of it.

The title's frame pacing loop is different: its retry includes VSync(0) before
VSync(-1), so it is not a pure negative-query spin.

Counters, collected only during the active quiet interval:

- entry: execution after the successful native slice gate at VSync entry.
- negative: the already-evaluated negative-argument branch in VSync.
- flag_call: entries into the three selected library wait call blocks, including
  their first attempts, not just retry backedges.
- lcf_retry: the existing taken LCF polling backedge.
- timer_retry: the two existing taken unequal-sample backedges combined.

These cover selected native execution only. They are overlapping counts, not a
partition of instructions, wall time, or CPU time. Missing terminal output is
not a zero-count result. No callsite address or guest value is reported.

## Change and invariants

Eight constant-argument calls are inserted: 1 entry, 1 negative, 3 flag call,
1 LCF retry, and 2 timer retry. Existing instructions, conditions, load/store
expressions, cycle accounting and IRQ checks are untouched. Entry and flag-call
notifications follow successful slice checks. The remaining notifications lie
inside existing branch arms and do not reevaluate their conditions.

The reporter owns five thread-local saturating counters. It receives no CPU or
RAM pointer and reads no guest state. It reads no clock. Exact environment opt-in
is checked only at scope begin:

- PSX_SRW_VISUAL_SCOPE_AUDIT=1
- PSX_SRW_VISUAL_WAIT_SURVEY=1

Begin follows quiet activation, close precedes quiet release, and the existing
normal-end/cancel transition emits at most one terminal line. Cancellation,
overflow, invalid category or duplicate begin invalidates the result. Disabled
collection produces no line. errno is preserved at boundary/report calls; the
hot count body uses only integer and array operations.

The patcher verifies all input hashes and anchors before output. Removing tagged
survey lines exactly reconstructs all four changed originals. Generated game
source remains private. The native image registration checks compare guest code
bytes, which the companion never changes.

## Build and test

Prepare:

    python public/visual-skip-wait-survey-v1/prepare_survey.py \
      --output private/visual-wait-survey-prepared-v1

Build:

    python public/visual-skip-wait-survey-v1/build_o2.py \
      --prepared private/visual-wait-survey-prepared-v1 \
      --output private/visual-wait-survey-native-o2-v1

Only main.cpp, generated shards 172 and 174, and the new reporter compile.
The build reuses 457 exact objects from the frozen fixed-GM SFC-owned/visual-v3
binary, replaces 3, adds 1, and links 461. No existing header changes. New include
paths precede the existing pinned runtime. The intentionally changed current
SFC kernel source is not repinned: its exact old snapshot is verified and its
existing object reused. All original source, header, object, state and binary
hashes are checked before and after.

Tests cover source restoration/hash rejection, constant-only hook arguments,
absence of read/clock APIs, lifecycle, cancellation, duplicate begin, invalid
category, saturation, disabled collection, errno and exact fixed output. Pure
and adapter tests run in O0, O2, O2/NDEBUG and UBSan. Independent read-only review
found no blocking defect.

The one-exchange harness reuses the exact frozen normal-control harness with
only the new binary pin and survey environment setting. It sends no new command.
It copies slot7, uses the existing ordinary_hits fixture and ordinary one-frame
Square, demonstrates actual present hold/resume, requires original SFC commit
and exact visual normal tail, captures the completed screen, then quits. The
owned feature's save/rewind blocker remains in effect.

## Candidate after attribution, not yet implemented

The smallest concrete pure negative-query recurrence is the library flag wait
at 80100C64..80100C88, with analogous blocks at 80100B18 and 80100BD4. It reads a
fixed RAM flag and compares elapsed VSync counts with 121. Its caller retry arm
performs no other call or store, but VSync itself does four stack stores and
three or more MMIO reads.

Current wait-v3 cannot safely compress this by lifting its MMIO prohibition:
GPUSTAT increments a retained poll counter and can trigger optional IRQ behavior
at a threshold; Timer1 can change without an armed IRQ; each MMIO read forces
device synchronization; timing/load-absorption and the first sample stack value
must match. Existing IRQ deadline alone is insufficient.

A future separate proof would need a quiet prefix strictly before both the
mask-blind event/service deadline and Timer1's next-count boundary, exact GPU
poll bookkeeping without crossing its threshold, equivalent device sync phase,
all stack values and register/load/cache fixed points, and ordinary terminating
iteration execution. It would require narrow new runtime helpers and review
before connection. No such helper, additional observation or shortening is
included here. GPU commands, SPU state and CD input remain fully processed.

## Completed native result

One fixed ordinary_hits/Square trial passed: begin1, normal_end1, cancel0,
128511 wait-v3 applications, both original SFC publications (3/325 and 2/357),
one original commit completion, actual composed-present hold/resume, next
counterattack prompt, and exit0. Initial and completed full screenshots are
byte-identical to the frozen combined Square baseline. GM shows575/900 HP and
80/80 EN. No additional battle or save followed.

The single terminal row was valid1/normal_end1:

- entry717094
- negative712696
- flag_call0
- lcf_retry0
- timer_retry5500

The three selected flag-wait loops and LCF retry are therefore excluded as the
next shortening target for this observed exchange. Most counted VSync entries
take the negative-query path, but these totals neither identify the responsible
caller nor measure its CPU share. A source review of other negative-query
recurrences is the next step. There is no speed claim from this diagnostic run.

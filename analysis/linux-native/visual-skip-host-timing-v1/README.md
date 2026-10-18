# Binary-unchanged host CPU measurement

One authorized fixed ordinary_hits Square trial used the unchanged CD native-v2
binary, original copied slot7 and original normal-control harness. Two additions
at its existing begin and normal-end/present-resume observation points read the
owned live child process's /proc stat once each. Only utime+stime were retained
in memory. Final artifacts keep their delta, monotonic interval bounds, tick
resolution and read durations. Raw stat, process name and other fields are not
recorded. The original harness's monotonic observations remain unchanged.

The read-count value2 expresses the checked successful control-flow contract,
not a new runtime counter. The first endpoint is in a single begin block; the
second ends with break. Both process-liveness checks must pass. A missing or
backward counter invalidates measurement. The process sums all threads.

The final reduction of absolute host endpoint bookkeeping to delta-only fields
was applied to the saved completed measurement, without another game execution
or any new reading. The authored wrapper now performs that reduction directly.
Independent read-only review checked the two-call path, original source reverse
reconstruction, fixed binary pin and unchanged control allowlist. Pure tests
cover stat names containing parentheses/spaces, malformed counters, backwards
intervals and source reversal. No runtime source or object changed.

## Result

- observed wall5.923514005–5.923799966 seconds
- process CPU5.98 seconds,598 ticks at100Hz
- endpoint read durations63.506us and222.455us
- begin1 / normal_end1 / cancel0; actual present held then resumed
- CD34,082 prefixes; old VSync130,305 applications
- original SFC publications3/325 and2/357; original commit once
- completed next prompt; exit0; original binary/state/fixture unchanged

The trial used one synthetic Square and SDL dummy. No new game command, guest
read or guest-value output was added. Existing fixed result/cleanup audit stays
as in the original harness. The quit response was busy/frozen, followed by exit0;
there was no forced termination and no positive quit acknowledgement is claimed.

CPU is approximately one core's worth over this interval. This supports
aggregate CPU work as the dominant activity in this host trial rather than a
large interval of process-wide I/O or frame/audio waiting. It cannot identify
which thread or component is expensive, rule out overlapping small waits, or
prove that no emulation-thread stall was covered by another busy thread.

Begin/end detection retains the original50/100ms polling uncertainty. The
interval includes resumed presentation after release and is not the exact quiet
interval. CPU has10ms tick granularity and sums all process threads, so it can
exceed wall elapsed. This is one classification run, not a controlled speed
comparison with the prior6.53s run; application counts also differ.

Before image is byte-identical to the v2 Square baseline. Completed stat/menu
regions match; a map-animation region differs. Full images and exact hashes
remain private and native-validation.json records the comparison. Audible
cleanup has not been evaluated with SDL dummy.

## Reproduction

    python3 public/visual-skip-host-timing-v1/test_harness.py
    python3 public/visual-skip-host-timing-v1/run_trial.py \
      --binary private/visual-cd-wait-native-o2-v2/SRW3_UI_Native_Prototype \
      --run private/NEW_ABSENT_RUN --port UNUSED_PORT --square

Both output directory and port must be unused. No binary build is necessary.
See next-step.md for a source-bounded host optimization proposal; it has not been
implemented by this measurement.

# One fixed backend-category sample during visual suppression

2026-10-18. Isolated run `private/visual-phase-fixed001`, original wait-v3 binary,
copied slot7 state, normal one-frame Square. No runtime source was changed.

## Result

- Exactly one `phase_profile` request, `window=1`; exact eighteen-key schema and
  internal count/share consistency passed.
- After observing begin, waited 2.1 seconds. The present sequence remained 1 and
  scope counts remained begin1 / normal_end0 / cancel0 before and after the query.
- The selected completed host-monotonic second was [44255,44256). Begin was
  already observed at 44254.744933332. Request/response were within second44256.
- 919 wall samples: compiled-static681 (74.10%), GP0 GPU173 (18.82%),
  interpreter23 (2.50%), native-overlay0, other42 (4.57%). Exception125 (13.60%)
  overlaps those categories and must not be added to their total.
- Normal end followed: begin1 / normal_end1 / cancel0; held presentation resumed
  sequence1 to2. A later completed presentation advanced it to3.
- Original state and binary hashes stayed unchanged. Process exited0 after one
  quit request with no forced termination. The I/O reply was the existing
  `emu busy or frozen` error, so a successful quit acknowledgment is not claimed.

The before/after-present images are pixel-for-pixel identical to both the earlier
v3 acceptance run and its clean late-stage run. The final screenshot three seconds
after release shows the normal map; this run does not establish arrival at the
next prompt. All screenshot hashes are in native-validation.json; original images
remain in the private run directory.

## Meaning

Interpreter dominance is not supported in this sampled second. The large static
category is **not game arithmetic alone**: the original backend tag remains set
while calling many runtime routines, including CD/SPU/IRQ/device bookkeeping.
Thus this result supports examining compiled/runtime boundary cost before trying
to register more interpreter code. It does not identify an idle guest function.

There were132971 successful wait applications, rather than the prior136356. The
run is neither an identical internal-execution comparison nor a timing benchmark.
The sampler measures one wall-time window, is asynchronously collected without a
formal atomic snapshot, and has host scheduling/cadence limits. Do not interpret
these shares as exact CPU proportions or extrapolate them to the whole battle.

## Scope and preservation

The harness allowed only load, normal press, presented-image requests/sequences,
one fixed phase query and quit. It did not query function-address histograms,
guest-cycle profiles, registers, RAM, input state or GPU values. The existing
sampler's broader internal behavior was reviewed separately in
../visual-skip-performance-next/phase-profile-review.md. No new observer was armed.

Harness: `private/test_visual_phase_fixed_v1.py`. It rejects a second phase
request or unexpected response keys; source and binary identities are pinned;
its complete private control report and runtime log are hashed in the validation.
The run used dummy SDL audio, so audible cleanup remains untested.

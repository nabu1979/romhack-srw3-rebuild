# Optional host admission classification companion

Private local test addition for visual host v4 + game v6 + wait-v1. All prior
artifacts stay unchanged. No third-party license grant is added.

## Scope

The only changed output relative to the hash-checked wait-v1 preparation is
`runtime/src/srw_visual_skip_runtime_host.inc`, included by main.cpp. Recompile
main.cpp using the NEW runtime directory. Reuse the exact prior wait-v1 binary's
other objects, including all game shards, bridge, title decoder, scope, and wait
objects. No shared existing header or C ABI changes. No guard is relaxed.

With `PSX_SRW_VISUAL_SCOPE_AUDIT=1`, one fixed-label line is written when the static
title health callback is first registered, and one line per host begin attempt:

```
[srw-visual-admission] result=ready attempts=0 accepted=0 refused=0
[srw-visual-admission] result=debug_override attempts=1 accepted=0 refused=1
```

Only fixed enum strings and saturating cumulative host event counts appear. No
RAM, PC, input value, timestamp, token, or guest address is emitted. `0`, `01`, and
unset opt-in produce no output. Idempotent registration and active health polling
do not generate admission events. The original begin/end/cancel audit remains.

`ready` proves that a title bridge call registered its static host callback. An
`accepted` or rejection line proves entry into the host begin C ABI. Ready with
no attempt during a completed battle means host begin was not reached. It does
not identify which decoder guard declined the route or prove animation-hook
execution. Absence of ready also does not prove that no machine-code hook ran.

Rejection labels separate renderer/aspect, retained display/resume, render pass,
menu/rewind/pause/UI capture, pending restore guard, dynamic resolution/smooth
frames/interpolation, audio availability/bridge, threading/frame generation/XR,
netplay/replay/headless, other fast-forward/hard-mute, pending debug override,
lease state, title health, reentrancy, and unexpected second begin failure. A
single category is reported according to fixed priority, not all failing guards.
No retry or altered admission timing is introduced.

## Prepare a new private runtime

From repository root:

```
python public/visual-skip-admission-v1/prepare_admission.py \
  --source-root private/psxrecomp-bullseye \
  --boot private/project/disc/SLPS_025.30 \
  --generated private/project/generated \
  --output-root private/psxrecomp-visual-wait-admission-v1 \
  --private-root private
```

`--overlay-only` is available for isolated source checking. Existing destinations
and outputs outside the selected private root are rejected. Authored dependencies,
original runtime, BOOT, and native shard pins are checked before creating output.
Expected instruction bytes are emitted only into private output, as in wait-v1.

The source file main.cpp itself stays byte-identical to wait-v1; it must still be
recompiled because its included host implementation changed. Build with the new
main.cpp path so quoted include resolution selects the new implementation.

## Validation

`sh public/visual-skip-admission-v1/run_tests.sh`

- Exact prior capability function compared against the new implementation across
  1,024 flag combinations, including getter order and number of calls.
- Each input/profile category tested independently.
- Original host lifecycle and DRC tests retained, including no consuming debug
  getters, unchanged override frame state and restore deadlines, rejected begin
  without audio/output effects, canonical catch-up, and exact tail/cancel behavior.
- Every host attempt has exactly one outcome; accepted counts equal actual scopes.
- Output grammar and exact opt-in tested.
- Only the host include differs from prepared wait-v1; originals remain untouched.

The logging adds host diagnostic side effects and small synchronous stderr work
when enabled. It is not a performance comparison mode. No native guest run is
performed by this companion's tests; the parent owns isolated native validation.

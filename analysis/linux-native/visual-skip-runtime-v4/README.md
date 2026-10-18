# Private software-SDL2 visual skip output scope v4

## Result and scope

This is an unconnected runtime patch candidate, not a completed battle-skip feature.
It hides host presentation/audio and removes host pacing while retaining the original
guest execution and canonical SPU advancement. There are no guest address hooks,
CPU/PC writes, HP/EN/result writes, SFC integration changes, new guest loggers, or
changes to the existing save/rewind blocks. No game was run for this deliverable.

The first supported configuration is offline software SDL2, native 4:3, without
render/present threads, frame generation, interpolation, dynamic resolution, XR,
headless, replay, other turbo, or another hard-mute owner. OpenGL/Vulkan/SDL3/web
are rejected, not verified. The patch must be built separately before integration.
New authored files carry no added third-party license grant; copied upstream files
retain their existing notices. The directory name `public` does not publish files.

## v3 title-health safety boundary

v1/v2/v3 sources and binaries are retained separately. v3 adds one required C ABI:
`srw_visual_skip_host_register_title_health(int (*callback)(void))`.

- Registration is emulation-thread only. First nonnull static function is accepted
  while inactive; the same pointer is idempotent. Replacement/unregister is refused.
- The function must remain alive for this static executable's whole process.
  Overlay/DLL title loading is outside the supported profile. Restore/reset/session
  invalidation releases scopes and advances the timeline but retains that function.
- No registration means begin refuses without output effects. Token/capability
  preflight happens before callback evaluation; invalid leases do not invoke it.
- The title callback returns exactly 1 only when all required native ranges still
  match the registered reference and do not overlap an interpreter-owned dirty span.
  It must not write guest state, run guest code, mutate scope APIs, log, throw or reenter.
- The runtime independently invokes it while active at midframe audio-pump and
  VBlank boundaries, including before the VBlank early-out. It does not rely on a
  subsequent title notification. Callback failure or re-entry cancels on the same
  timeline: canonical SPU catchup while quiet, output drop/flush, normal reanchor.
- An inactive boundary never invokes the callback. A successful normal-tail end
  still releases immediately; callback failure is cancellation, never completion.
- Detection occurs at the next host boundary, not at every guest instruction.
  This closes notification-loss leakage without adding dynamic guest observation.

The title-specific callback is in `visual-skip-game-recipe-v4/runtime_bridge.cpp`.
The runtime has no game addresses or source ranges of its own.

## v4 normal-end/cancel separation and opt-in audit

v4 keeps the v3 health boundary and adds exact-token
`srw_visual_skip_host_cancel(epoch,battle,prompt,serial)`. Only a verified original
normal tail may call `host_end`. Title invalidation and failed handshakes call cancel.
Both drain the same hidden interval before release, but their counters are distinct.
Runtime health, capability, pause, reset/restore and session invalidation count as
cancel if and only if a scope was active. Wrong tokens/duplicate calls count nothing.

Set `PSX_SRW_VISUAL_SCOPE_AUDIT=1` for the explicit comparison process only.
Accepted transitions emit one stderr line containing only cumulative `begin`,
`normal_end`, and `cancel`. No token, guest RAM, PC, input, or per-frame data is logged.
The value must be exactly `1`; absent/0/01 are silent. This opt-in is memoized at the
first accepted transition and is not a persistent configuration change. Counters
saturate at uint64 max and remain process-cumulative across timeline changes.

For a one-battle trial, `begin=1 normal_end=1 cancel=0` demonstrates the accepted host
scope reached its trusted normal-tail API. Cancellation is never counted as success.
Combine this with the parent's original result/cleanup/next-prompt comparison; the
three counters alone do not prove gameplay equivalence or performance improvement.

## Prepare a new private source tree

From the project root:

```
python public/visual-skip-runtime-v4/prepare_runtime.py \
  --source-root private/psxrecomp-bullseye \
  --output-root private/psxrecomp-visual-skip-v4
```

The output path must not exist and must be outside the input tree. `--overlay-only`
writes only changed/new files and is **not** a complete build tree. All six baseline
file hashes, two coordinator hashes, and single-occurrence patch anchors are checked
before creating output. All unchanged upstream files are copied with notices intact;
`.git`, `build`, `.build`, and `__pycache__` are omitted. The source is never patched.
The output manifest lists source pins and exact output hashes. Re-running against an
existing output is refused. The approved baseline commit is
`53a057f548cd1f93f1b4d8300caaeded72f4160d`; the enforceable file pins are in
`prepare_runtime.py` and `validation.json`.

Changed baseline files: `runtime/src/main.cpp`, `runtime/runtime.cmake`,
`runtime/src/debug_server.c`, `runtime/include/debug_server.h`.
Added files include `runtime/src/srw_visual_skip_scope.cpp`, the coordinator/host
headers in `runtime/include`, and `runtime/src/srw_visual_skip_runtime_host.inc`.
An isolated relink must compile the new coordinator and the patched debug_server.c,
not just main.cpp, because the non-consuming debug query is a new C symbol.

## Interface and title-side obligations

`srw_visual_skip_host.h` exports C ABI begin/end with the four-part lease
(epoch, battle, prompt, serial), returning 1 only on acceptance, plus active().
Revision 2 also exports read-only `srw_visual_skip_host_timeline_serial()`. It starts
nonzero and increments on every reset/restore/session invalidation even while no
scope is active. Zero means terminal generation exhaustion. The title must read it
at every notification, invalidate all pending input/route/commit state on change,
and use its exact value as Coordinator epoch; host_begin rejects any other epoch.
The existing private v1 source/binary is retained separately.

These are trusted emulation-thread APIs, not arbitrary-thread/debug RPC entrypoints.
The coordinator and host calls must be serialized with no guest re-entry between
preflight and acceptance. The APIs do not identify the guest route themselves.

1. Use the pure Coordinator's valid-release → fresh-square edge and unique context.
   Native PS1 square is active-low bit15; do not pass the game's byte-swapped bank.
   Mismatched raw/mapped generations are invalid. The game command-synthetic field
   is separate from host debug press; explicitly labelled test controller packets
   may be eligible. Physical provenance is not a product requirement.
2. At the already-verified 70/05 admission boundary, after original setup and slice
   check, call Coordinator.can_begin; call host_begin; only then accept Coordinator.begin.
   If host_begin refuses, both guest and output policy remain normal and the pending
   request remains unconsumed. If final coordinator acceptance unexpectedly fails,
   immediately call host_end with the same lease to undo the accepted host scope.
3. Let every original guest animation, drain, cleanup and map transition execute.
4. On the verified same-battle 89/05 normal tail, after target latch/delay slot/cycle
   flush and before its original interrupt check, accept Coordinator.normal_tail and
   immediately host_end with the same lease. Do not defer release to another VBlank.
   That tail is not proof that the outer map/prompt transition has completed.
5. Explicit cancellation can use host_end for an active same-timeline lease. A host
   safety event can already have closed the scope; active()==0/end()==0 then requires
   Coordinator.cancel, not a false claim of normal-tail completion. There is no
   cancellation notification callback or reason-code ABI in this initial version.
6. On restore/reset/session replacement, advance the title epoch and restore the
   coordinator. Automatic host cancellation does not generate title epoch IDs.
   A consumed battle cannot be re-armed; later battles require their own release/edge.

The host lease rejects stale serials/epochs, mismatched end, and duplicate begin.
It does not substitute for the coordinator's battle lifecycle or request eligibility.
It never changes controller mapping, consumes a PS1 button, or synthesizes input.
That title-side boundary remains unconnected and must be validated separately.

## Output and time semantics

- begin catches the SPU up through current guest cycles, then activates output-only
  suppression, drops the SPU host-output ring, and flushes the SDL host queue/DRC.
- During scope, the original midframe and VBlank audio service continues calling
  the ordinary pump with discard_output=true. SPU voice envelopes, decode positions,
  CD/XA contributions and guest-cycle scheduling continue through existing code.
  The existing SPU output predicate is extended, not replaced.
- The SDL callback's atomic quiet flag outputs silence. Under the SDL audio lock,
  DRC stream history/cursors/controller/last output are reset without reallocating,
  touching canonical SPU state, or replacing filter coefficients/configuration.
  Legacy SDL_QueueAudio is cleared using its own queue lock, without nesting locks.
- Normal tail and same-timeline cancellation catch up **while still suppressed**,
  then drop/flush and release. Restore/reset/session destruction use no-catchup
  cancellation so a replaced guest timeline is never advanced by the output cleanup.
- End resets the host pacer anchor/FPS baseline and presentation interpolation
  history, requests a normal refresh, and restores the existing 40 ms audio fade-in.
  There is no extra eight-frame hard-mute hold. Audio already submitted to an OS or
  physical device cannot be recalled; this is not a claim of zero acoustic latency.
- During scope, software VRAM rendering still runs. The last uploaded SDL texture
  stays visible. Normal texture uploads, presents and pacer waits are bypassed.
  Window expose/resize may redraw that same held texture once; such a redraw can
  still wait for vsync. It is not a per-guest-frame swap loop.
- The return is after normal input sampling, mod frame hooks and projection refresh.
  The outer VBlank wrapper and its render_thread_vblank/selfcheck epilogue remain.
  No native VBlank-rate API, disc timing or guest cycle rate is changed.

Guest frames run faster in wall time, so a fixed-duration physical hold can cover
more guest samples. Input repeats, decisions, button-release timing, RNG consumption
and host-clock-derived behavior can therefore differ. This patch does not promise
identical input traces, RNG results, full guest state, or a measured speedup. Matching
guest-frame input and state/cleanup comparisons are necessary for that later claim.
If an unknown input wait is encountered, the title must cancel, not assume completion.

## Exact initial capability and default settings

At the pinned runtime, static initial values of g_turbo_loads_enabled, g_auto_skip_fmv,
g_smooth_60fps, g_render_thread, g_present_thread and g_frame_generation are all zero.
The runtime config defaults for render/present thread, frame generation and auto-skip
are also false. Both the checked `private/project/game.toml` and current
`private/project/build/game.toml` specify software/4:3 and do not opt into those flags.
Persisted settings, environment variables and later trusted mod activation can differ;
these are static file observations, not an observation of the running process.

Turbo-loads is clamped off before mod activation; generic auto-skip is clamped off
when not offered. Fast Loading/CD Speed or Skip FMVs mods may enable them afterward.
The capability deliberately rejects **enabled settings**, even when no load/FMV is
currently active: their active predicates are local frame state, and auto-skip can
inject START/write movie totals before the presentation early-out. The patch does
not disable or restore another owner's feature. Initial trials therefore need both
mod-owned features explicitly off; there is no invented env variable for that.

`software-profile.env.example` gives only supported one-run environment controls.
No file is automatically sourced and no game is launched. Software/4:3 and disabled
mods must still be checked in the actual isolated profile. The ordinary renderer's
vsync setting is preserved; native cadence is never changed.

Additional begin refusals:

- no SDL window/renderer/texture or retained frame; pending forced refresh;
- active render pass, save menu, rewind UI, host pause/UI capture;
- nonzero save-input-guard maximum deadline (conservative pending test, without
  expiring the guard or sampling/opening controllers);
- no audio device, or DRC uninitialized/invalid when not in legacy mode;
- manual held/latched turbo, debug turbo, nonzero mod native-vblank rate;
- non-normal existing audio gate or active turbo audio sink;
- any pending debug input source: P1/P2 override, axis/trigger, host layer, explicit
  pad identity/connection, or scheduled/active input route.

The new debug pending query only reads flags; it never calls the existing frame-
consuming override getters. A simple debug press with default pad identity and no
axes becomes clear after its normal frame countdown expires. Axes/triggers/host
layer/explicit connection or type may remain armed until existing clear_input.
A request from an explicitly labelled debug test packet may begin after that override
expires. The coordinator synthetic field denotes the game command injection field,
not the host source type. The debug-pending host refusal is an initial test-scope
restriction, not a physical-only product requirement. Continuing debug input needs
a separately explicit host test profile; the current revision does not relax it.
During scope capability is rechecked; renderer/video changes, pause, UI, disconnect,
quit, restore, session teardown and newly unsupported state close it fail-open.

`audio_legacy_mode()` internally memoizes its environment value, but the capability
only reaches it with a nonzero SDL audio device. The pinned initialization calls it
before opening that device, so this call does not initialize the cache at admission.
The other capability getters have been inspected for non-consuming read behavior.

## Checks and limits

```
sh public/visual-skip-runtime-v4/run_tests.sh
```

- Five C++ variants (O0, O2, NDEBUG, UBSan, ASan+UBSan): 26,007 checks each, using the
  actual runtime insertion against fake SDL/guest services and the real pinned DRC.
- Opt-in audit process: 20 accepted transition lines ending at 10/3/7, exact three-field
  format; explicit 0 and non-1 are silent. This is a fakehost test, not a game outcome.
- Actual inserted C debug-query body: 41,984 checks, including countdown/index/word
  invariance for every combination of its nine synthetic-source categories.
- Eight Python patch/source tests, both normal and `python -O`: PASS.
- Reject identity/anchor drift before output creation; reject in-place/existing output;
  preserve input files, save/rewind block calls and original guest-affecting ordering.
- Regression checks prohibit consuming debug/guard getters in the capability,
  exercise rejection without side effects, static registration/lifetime, callback loss
  without title notifications, re-entry refusal, same-timeline catchup versus restore
  no-catchup, exact-token end, retained redraw, DRC no-old-PCM, and legacy queue flush.

LeakSanitizer is disabled in this environment and no leak-check success is claimed.
These tests do not compile/link the whole runtime, run SDL hardware threads, execute
any guest, prove gameplay equivalence, prove all battles covered, or measure performance.
Whole-runtime build and later approved native validation belong to the parent task.

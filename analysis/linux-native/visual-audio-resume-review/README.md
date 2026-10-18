# Combined ordinary SFC / Square audio-resume review

2026-10-18. Private review and test documentation; no new license grant.

## Source result

No demonstrated host-queue replay defect was found in the frozen combined
ordinary-hit trial. Normal end and same-timeline cancellation catch up the SPU
while output is still suppressed, discard generated output, clear the host
queue/DRC history, then release quiet and rearm a 40 ms fade-in. This is a
source result, not proof of inaudible transitions or campaign-wide behavior.

Two residual conditions matter:

1. Already-submitted SDL/OS/device audio cannot be recalled by the host queue
   clear. A short pre-scope tail can remain audible. Callback locking also
   cannot recall a buffer already handed downstream.
2. The canonical CD input FIFO is deliberately retained. When SPUCNT bit 15 is
   clear it is not consumed, and incoming CD/XA can accumulate up to 352,800
   stereo frames (8 seconds at 44.1 kHz). Later SPU enable can expose this input
   unless ordinary guest activity resets/consumes it. Equal subsequent producer
   and consumer rates do not, by themselves, eliminate a pre-existing backlog.
   This condition is present in the existing SPU implementation; occurrence in
   the fixed combined trial has not been established. Flushing this guest queue
   just to hide an audible symptom would change canonical state and is not an
   appropriate visual-skip fix.

## Normal-output capture result

The authorized pair completed once each with the unchanged combined binary and
separate copied states. Both exited 0, published SFC damage 325/357, and completed
one original commit. Nine protected input hashes stayed unchanged. Normal scope
counts were 0/0/0; Square counts were 1/1/0 with 130,977 wait applications.

- Normal: the only zero-only run was startup (0.232245 s). Every stereo frame in
  the fixed 20 s after commit was nonzero.
- Square: the long zero-only run lasted 6.733946 s. The conservatively bounded
  hidden interior (6.501587 s) was entirely zero. Output became nonzero about
  0.162698–0.209138 s after the observed end/commit file-position bracket.
  Every following frame through capture end (19.876122 s) was nonzero.
- Fixed post-commit 20 s RMS levels were 3289.98 / 3297.06 signed-16 units for
  normal / Square, with no full-scale samples. Normal had six pre-commit
  full-scale frames, at most two consecutive; Square had none. No sustained
  clipping or later zero-only dropout was measured.

The measured rebuffer interval is consistent with the source's default 180 ms
DRC target; that is an interpretation, not a direct measurement of DRC internals.
Marker positions include polling and file/callback buffering uncertainty. The
rate is interpreted as 44,100 Hz from the unchanged default configuration and
normal disk-driver behavior; device `have.freq` was not queried. These recordings
were numerically analyzed, never listened to. They cannot establish BGM identity,
CD-input freshness, cancellation behavior, or hardware latency.

`capture-results.json` contains measurements; `analyze_capture.py` reproduces
them from the private recordings without running the game. Raw copyrighted game
audio remains private. Both normal quit requests returned the existing busy/
frozen response and were followed by natural exit 0; no forced termination or
retry was used.

## Exact subject and provenance

- Combined binary: `private/owned-visual-native-o2-v1/SRW3_UI_Native_Prototype`,
  SHA-256 `19328a4b0ab3d847d6d7d24ba64b1e14bde0052a67c9deca9db8a8dc721cb9a2`.
- Frozen title source: `private/owned-visual-reproduction-v1`; all 51 entries in
  its existing `source-proof.json` were independently rehashed without edits.
- The combined object map reuses the audio-bearing `main.cpp` object from the
  earlier admission build and labels its source as wait-v2. The reviewed
  wait-v3 `main.cpp` is byte-identical to that wait-v2 source and agrees with the
  combined build-plan hash. Reviewed SPU/CD/SDL wrapper sources also match their
  mapped build-plan sources. Wait-v3 changes the wait-evidence reset only.
- `evidence.json` records selected source/object/binary hashes and cross-checks.
  Current shared resolution-kernel changes are not repinned into this old build.

Paths below prefixed `runtime/` are relative to
`private/psxrecomp-visual-wait-v3/`. The frozen title decoder is the snapshot
under `private/owned-visual-reproduction-v1/public/visual-skip-game-recipe-v6/`.

## Boundary order

`runtime/include/host_output_scope.h:21–49,58–64` and
`runtime/src/srw_visual_skip_runtime_host.inc:133–170,256–291` establish:

| Boundary | Ordered host operations |
| --- | --- |
| Begin | Catch up old ordinary interval; mark active; publish quiet; discard SPU output; clear host queue/DRC |
| Normal end | Catch up the hidden interval while active/quiet; discard SPU output; clear host queue/DRC; clear active/lease; publish quiet=false; reanchor and set fade-in |
| Matching title cancel | Calls the same host-scope end/release sequence, but records cancellation rather than normal completion |
| Same-timeline host cancel | Catch up while quiet, then the same release sequence |
| Reset/restore timeline change | Bump/invalidate host epoch; release without advancing the replaced guest timeline |

Normal title completion validates the original commit tail before `h.end`
(`title_decoder.cpp:196–207`). The combined preparer places the existing SFC
finish guard before that visual notification. Decoder cancellation calls the
matching host cancel and preserves the consumed-battle lock
(`title_decoder.cpp:29–34`). Save/rewind blockers are not relaxed by release.

These methods require the existing serialized, non-reentrant emulation-thread
host contract. No cross-thread transaction claim is made. A title/native guard
failure may resume ordinary output before the original battle finishes, which
is the intended fail-open presentation behavior, not successful normal end.

## The four audio storage layers

### Canonical SPU and CD input

`spu_catch_up` derives samples from guest cycles, renders every owed sample, and
only suppresses the final host enqueue (`runtime/src/spu.c:1478–1497`). Both
audio pump entry points continue catch-up under the active scope
(`runtime/src/main.cpp:4274–4364,4845–4875`). The optimization does not freeze
voices or CD just because host output is hidden.

CD/XA delivery continues in `runtime/src/cdrom.c:1428,1840,3070–3088`.
`spu_cd_audio_push` catches up before enqueuing new frames
(`runtime/src/spu.c:462–486`). With SPU enabled, both render paths pop CD frames
before checking the CD mix-enable bit or applying volume
(`:1124–1129,1157,1185–1194,1270,1325–1338`). Zero volume and SPUCNT bit 0 clear
therefore do not stop FIFO consumption. CD controller mute stops new XA decode
but CDDA continues with zeroed PCM (`cdrom.c:1381–1384,1836–1840`).

SPU-disabled FIFO retention is the conditional exception described above.
`spu_output_flush` clears only the generated host-output FIFO, not CD input,
voices, envelopes, capture, or reverb (`spu.c:1520`). Canonical tails continuing
after a boundary must not automatically be labelled stale host-buffer replay.

### Generated SPU output FIFO

The FIFO has 16,384 stereo frames. During active visual suppression,
`spu_output_suppressed()` causes newly rendered blocks not to enter it; any
already queued output is discarded at begin/end/cancel. The audio pump's sink
branch independently avoids host enqueue and pops/drops generated output.
There is no host backlog retained for later playback in these paths.

### SDL queue / callback DRC

- Legacy push mode calls `SDL_ClearQueuedAudio` without an outer callback lock.
- Default callback mode publishes an atomic quiet flag; while quiet, the callback
  fills silence and returns before `rab_pull`. Boundary reset, under SDL's
  callback lock, clears ring PCM, input/output positions, controller error and
  integral state, gain, priming, and the held last sample. Thus the intentionally
  undrained DRC ring cannot replay across release.
- Reset retains immutable coefficients/configuration and cumulative counters.
  It does not allocate or free the bridge or alter canonical audio.

Sources: `runtime/src/main.cpp:2894–2902`;
`runtime/include/drc_output_reset.h:12–32`;
`runtime/src/psx_sdl_audio.cpp:170–198`.

After reset, DRC waits for its configured target fill before priming
(`runtime/src/recomp_audio_drc.h:267–272,318–367`). The runtime's default target
is 180 ms unless configured otherwise, in addition to callback scheduling and
the 40 ms producer fade. A short post-release silence is consequently expected;
immediate nonzero output is not the acceptance criterion.

### Downstream SDL / OS / device

The installed SDL2 header explicitly limits clearing to data not yet handed to
hardware (`sysroot/usr/include/SDL2/SDL_audio.h:1315–1337`). The runtime wrapper
uses that operation directly. This bounds the source conclusion: zero future
host backlog is not a guarantee of zero latency or no already-submitted tail.

## Coverage limits

Existing runtime unit tests use real DRC code with fake SDL and fake SPU
catch-up (`public/visual-skip-runtime-v4/test_runtime_host.cpp:53–60,155–195`).
They establish operation order, release and buffer reset under that model;
they cannot establish canonical CD draining or real-device output. No such tests
were rerun as part of this read-only audit.

The previously completed combined trials used SDL dummy audio. Their successful
SFC commit and visual lifecycle counts did not demonstrate audio restoration.
Any new disk capture remains a normal-output observation of one fixed synthetic
RNG exchange, not actual listening, hardware latency proof, broad cancellation
coverage, or whole-game audio validation. See `verification-plan.md`.

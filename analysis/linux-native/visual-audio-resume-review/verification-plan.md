# Bounded normal-output verification

## Permitted follow-on capture

The parent authorized one normal and one Square exchange using the existing
combined binary, separate private copies of the original slot, ordinary input,
and SDL disk audio output. No guest logging, SPU-state query, observer, runtime
change, source repin, original-state write, or library installation is allowed.

`private/owned-visual-audio-v1/capture_pair.py` is a separate adaptation of the
copied original trial harness. It runs the pair serially to avoid mutual CPU
contention. The original binary, harness, state, RNG fixture, BOOT, ROM and game
configuration are protected by before/after hashes. Each run directory must be
absent; disk output must never overwrite an existing recording.

Controls are limited to initial copied slot-7 load, one frame of ordinary
confirmation or Square, and quit. Existing lifecycle/publication text is watched
from the normal runtime log. No raw guest commands or new telemetry are enabled.
No screenshots or internal audio-tap dumps are requested by this harness.

## Driver and PCM evidence

The installed official SDL2 library contains the `disk` backend. Its existing
source at `private/bullseye-sdl-src/src/audio/disk/SDL_diskaudio.c:39–55,108–162`
uses `SDL_DISKAUDIOFILE`, writes each normal device buffer, and emits a disk-driver
startup message. The current run must confirm both that message and increasing
nonempty PCM output. Mere environment assignment does not prove driver use.

Use `SDL_AUDIODRIVER=disk`, a unique absolute output filename, and leave
`SDL_DISKAUDIODELAY` unset. The default delay is integer milliseconds derived
from buffer samples/frequency, so file duration and wall time need not coincide
exactly. Do not set a zero delay or claim sample-accurate event timing from wall
timestamps. Keep default DRC mode for comparability; legacy mode is a separate
test not included in this authorization.

The runtime requests stereo `AUDIO_S16SYS`, 1024 frames, initially 44100 Hz.
Settings overrides and driver behavior must be checked before interpreting raw
bytes. Record format/rate assumptions, host byte order and any limitations. This
is headerless PCM; do not label it WAV without writing a correct wrapper.

## Measurements and acceptance

1. Require the frozen binary hash, expected publication pair
   `(direction 0, flags 3, damage 325)` / `(direction 1, flags 2, damage 357)`,
   one original commit completion, normal exit and unchanged protected inputs.
2. Normal control requires lifecycle counts 0/0/0. Square requires begin/end/
   cancel 1/1/0, positive wait applications and original SFC finish before visual
   normal end. Preserve failures; do not silently retry to obtain a clean case.
3. At each observed existing boundary line, record host monotonic time and
   current PCM byte count plus the previous polling observation. File buffering,
   callback scheduling and polling give an uncertainty interval. Treat a wide
   interval as inconclusive rather than assigning an exact sample to a guest
   event. File-position alignment is preferable to wall-clock conversion.
4. Measure zero/nonzero runs and peak/RMS in fixed PCM windows. Exclude boundary
   uncertainty regions when checking the hidden interval. Confirm nonzero normal
   output before/after when available; a wholly silent control is not a useful
   restoration comparison.
5. Observe at least 20 seconds after commit. Check that zero-only suppression
   does not continue indefinitely and note discontinuities, sustained full-scale
   output, or repeated large bursts. Distinguish numerical findings from claims
   about speech/BGM identity; those require further audio review.
6. Compare normal and Square post-commit windows at equivalent lifecycle points,
   allowing DRC rebuffer/fade and different host/visual schedules. Do not demand
   byte equality or infer equal canonical SPU/CD state from different mixed PCM.
   Nonzero resumed PCM alone cannot prove that a retained CD segment is fresh.

The existing internal host tap is unsuitable as a continuous mute recording:
the quiet callback returns before the tap. Disk output observes the ordinary
device buffers, including silence, without adding guest instrumentation.

## Still separate

The current authorization covers normal-end, not a third cancellation run.
Cancellation order is source-reviewed. A later normal-control cancellation test
would need a supported ordinary host event and its own approval; save/rewind
blockers must remain active. Physical-driver tails and actual listening remain
unverified even after successful disk PCM measurement. No canonical CD queue
flush or SPU state mutation is proposed.

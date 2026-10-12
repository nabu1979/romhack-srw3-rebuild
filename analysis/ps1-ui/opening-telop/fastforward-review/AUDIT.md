# Opening fast-forward independent audit

Verdict: **PASS WITH LIMITS** for the eight fixed-input debugger-prototype runs and five comparisons. No additional game execution, original-input modification, or external publication was performed by this reviewer.

## Findings

- R1 (`0x0008`) requests at most one extra inner update. The original task callback still renders once. Natural/default behavior remains 5,495 updates and callbacks. Holding R1 gives the same 5,495 updates in 2,763 callbacks, with cleanup at Vsync 2,905 instead of 5,495. Toggle/release gives 4,896 callbacks and 599 extra updates.
- Natural/default, held, and toggle runs preserve all 5,495 logical visual states, normalized object states, 135,388 sub-VM invocations, and the signal positions. The full active-object/shape configuration order also preserves all 58 changes, including disappearance/reappearance rather than only per-slot shape changes.
- Both START and circle conflicts retain one existing skip match, an unaccelerated 64-update termination interval, the terminal signal 7, one main-VM read, one voice-stop command, and one callback clear followed by the episode-introduction callback. Common pre-skip visual, object, and sub-VM prefixes agree.
- Every callback has one or two logical endpoints and one renderer call. Draw records match the active object indices, order, and logical state. Complete logical, object, sub-VM, Vsync, controller, and terminal records are checked. Sixteen in-memory damaged-evidence cases are rejected after refreshing their hashes, so the checks reach semantic completeness gates.

## CPU and renderer boundary

The redirection goes from the pre-instruction breakpoint at `0x800E9890` to `0x800E97FC`. It does not reenter the callback prologue, palette/setup stage, renderer, or epilogue. The callback's 32-byte stack frame and saved return address at SP+24 remain in place. The entry reloads its volatile inputs, resets s0, and initializes s1 for the observed 16-thread loop. The final inner callee restores its frame and returns through a no-op delay slot. Original branch/load-delay scheduling is retained. SP equality, bounded iteration, control-flow equivalence, and normal cleanup are observed; full GPR and saved-RA snapshots were not logged.

Object offsets +0x0C through +0x15 are shape-materialization cache. Both the object initializer and renderer copy these ten bytes from the shape table; renderer consumers read them after that copy. The update-side palette selection uses the shape ID and shape table directly. Raw A/B object differences are confined to those ten bytes. They are excluded only from logical object equality; this is not a full-pixel equality claim.

## Body-text evidence

All five body blocks, shape IDs 53 through 57, pass wholly inside the 320×232 framebuffer in the held candidate. The five reviewed representatives also fit the conservative central rectangle x=32..287, y=44..195; the broader framebuffer counts are not claimed to measure hardware-scissor visibility. Flags are zero and dimensions are at most 256 pixels wide, selecting the direct-sprite path and unconditional call to the ordering-table insertion helper. Five pre-existing captures were independently viewed; each corresponding body block is visibly present. The captures themselves and their text are not included.

`body-geometry.json` gives dimensions, complete-viewport record counts, representative frame/tick/logical positions, and capture hashes. The reviewed frames are 591, 1,311, 1,791, 2,031, and 2,631. This is bounded representative visual confirmation, not every-frame readability or exhaustive GPU-output verification.

## Limits

- This is debugger-controlled PC redirection, not a permanent PS1/MIPS patch or a hardware-ready hook.
- At most two updates per callback does not mean exactly twice real-time speed: the held run also takes Vsyncs without callbacks.
- BGM API/control state is preserved, but the music's elapsed position and total duration differ. No audio audition, mixed-track assessment, or waveform equivalence was performed.
- Final episode VM/dialog boundaries agree. Full-screen hashes can differ because the background continues animating during the R1-release wait.
- Coverage is this opening, this established executable/scenario revision, this Redux/OpenBIOS configuration, and these input schedules. It is not an all-input, all-episode, or hardware-compatibility result.

## Rechecking

With the eight original private record directories and the established executable/scenario files placed at the runner's documented relative locations, `python -B audit_fastforward.py` recomputes the independent audit. It never launches an emulator. `python -O -B audit_fastforward.py` must produce the same result.

For a checkout containing only the published allowlists, run `python -B verify_public.py` here, then `python -B verify_saved.py` in the producer directory. These verify source/report integrity and saved evidence consistency without private assets. Unit tests run with `python -B -m unittest discover -v` in each directory, also under `-O`. Public-only checks do not regenerate private runtime evidence. `relocation-validation.json` records the isolated allowlist-only checks.

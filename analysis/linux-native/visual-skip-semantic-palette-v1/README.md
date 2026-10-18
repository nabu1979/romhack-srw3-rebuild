# Four-byte palette retiming experiment

This independent fork retains the original E0 operation, all32 E1 calls in
order, the F8 counters, task identities, signal31 acknowledgment, retirement,
original voice producer, original61/09 waits and later resource cleanup. Two
bytes in each privately reconstructed palette copy change literal02→03 and the
loop literal01→EC. The original source assets and all layout/branch offsets are
unchanged. No game bytes are included in this package.

The finite tasks change19/11 ordinary passes to4/4. The four-pass minimum keeps
the selected intro's source4 palette, cleared display flag and F6 waiting
position. See the separate residual package's palette-delay-review.md and
intro-barrier-review.md. The latter closes the distinction between a palette
write and the following terminal interpreter pass. No generic zero-delay
substitution is used: literal00 would wrap to255.

3,126 pure assertions passed, including reconstructed real inputs, exact
four-byte-only deltas, unchanged enqueue/return/body layout, identical ordered
E0/E1 calls and final counters, rejection before change, zero-delay
counterexample, and both task-record orders across the reachable intro states.
The simulation is not a CPU/device equivalence proof. Original CPS/IRQ/device
handling remains in the unchanged runtime and original handlers.

Only semantic_runtime.cpp was recompiled with the sameO2 flags because it is
the sole consumer of the changed private data header.468 objects were reused;
all469 linked. The old binary and original code were retained. All1,224 protected
inputs were rehashed after both trials and matched.

## Native result

The same new binary passed normal thenSquare trials. Normal had no visual scope
or semantic installation. Square had begin1/end1/cancel0, allfive semantic
lifecycle events, presentqueue hold/release, SFC325/357, one original commit,
next prompt and process exit0. The completion image was entirely equal to the
previous semanticSquare image. Normal comparison differed only in the animated
ship; HP/EN/text and menu rectangles matched.

Square measured4.802s wall /4.88s all-thread process CPU, versus the prior
semantic trial4.792s/4.87s. This single comparison does **not demonstrate a speed
improvement**. Wait applications declined96,730→92,252; that is not a CPU share
or proof of a critical-path reduction. Other retained waits may absorb the
removed palette opportunities, but no such attribution is established.

The copied profile still has overlay_cache=false. Original voice settings are
unchanged. Dummy audio leaves listening quality unverified. No full-RAM,
all-device-state, or FX-RNG equality is claimed. Existing quit acknowledgments
can race with exit; process exit0 is the criterion reported separately.

Workspace ENOSPC occurred before theSquare run directory was created, so no
game ran on that failed attempt. A temporary runner changed only the fresh
private output root to a separate/tmp tmpfs; controls, binary, source state,
fixture and profile were otherwise identical. Temporary evidence must be copied
back before the environment is retired. No original data was deleted.

## Reproduction

Run from the project root:

    python3 public/visual-skip-semantic-palette-v1/test_palette.py
    python3 public/visual-skip-semantic-palette-v1/prepare_runtime.py --output private/visual-skip-semantic-palette-prepared-NEW
    python3 public/visual-skip-semantic-palette-v1/build_o2.py --prepared private/visual-skip-semantic-palette-prepared-NEW --output private/visual-skip-semantic-palette-native-NEW
    python3 public/visual-skip-semantic-palette-v1/run_trial.py --binary private/visual-skip-semantic-palette-native-NEW/SRW3_UI_Native_Prototype --run private/visual-semantic-palette-NEW --port UNUSED_PORT --square

The trial pins the tested binary hash. A path-dependent rebuild may require an
explicitly reviewed new hash rather than bypassing identity checks. If the
older O2 object directory has been archived to recover disk space, restore its
exact verified objects to their original paths before a relink. An existing
linked executable does not need the objects to run.

This is an experimental completed test, not an adopted performance improvement.

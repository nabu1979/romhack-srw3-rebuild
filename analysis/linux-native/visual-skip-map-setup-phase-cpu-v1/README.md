# Five-clock map-setup CPU subdivision, v1

This diagnostic-only companion subdivides the original map-reconstruction interval identified by the frozen postrestore-phase-cpu-v1 trial. That earlier run measured about1.502 seconds of emulation-thread CPU between outer map entry and80/0C. The present companion makes a new, separate measurement; it does not reuse those old durations as evidence for its subdivisions.

The functional baseline is the successful original-voice semantic skip. No original instruction, script, resource, functional guard, device processing or scheduling policy is changed. There are no new guest reads, writes, hooks or guest value/PC/address/argument logs. Only existing validated decoder call fields select fixed host categories.

## Four inclusive intervals

1. `initial_map_ns`: outer map-call dispatch to80/01 dispatch. Includes the nested05,80/07 and80/00 initialization.
2. `layout_setup_ns`:80/01 dispatch to the first later81/0D resource-request dispatch. Includes80/01,80/0B, intervening setup, original literal waits and50/00.
3. `resource_sequence_ns`: first later81/0D request dispatch to81/1D dispatch after all three request/readiness/decode/install sequences.
4. `final_map_ns`:81/1D dispatch through inner setup completion and return to the outer80/0C dispatch.

These are inclusive original-route intervals. Device services, dispatch, interrupts, decompression, memory transformations and GPU work occurring inside an interval are all included. They are not exclusive device/function CPU categories, wall times or direct evidence that a wait is removable.

All markers use already captured opcode, subcommand, target, operand, depth and caller-prefix fields. The exact source anchor/dispatch identities and original relative calls are checked privately against the pinned BOOT. The known inner05 dispatch must returnF000 in the same validated call occurrence before the deeper markers qualify. This confirms the causal call without adding a read of the eighth stack word: Call captures only seven words; expected stack[7]=13861 is source-inferred, not directly revalidated at later markers. Existing title/runtime ownership guards remain unchanged.

Recognized candidate operands with wrong qualification invalidate only the diagnostic. Unrelated commands are ignored. Missing, duplicated, reversed or malformed boundaries, an incorrect inner return, failed clocks or decreasing timestamps cannot produce a valid summary. The initial untested private draft ignored malformed candidates; independent review found that malformed-then-valid sequences could appear valid. The final companion invalidates them and includes a regression. Both pre-review private binary/source and the reviewed build remain preserved; only the reviewed private prepared-v2/native-o2-v2 is used for the reported trial.

## Bound and output

Exact `PSX_SRW_MAP_SETUP_PHASE_CPU=1` enables measurement. Accepted scope entry initializes host state and binds the emulation thread without taking a clock. The five ordered markers each attempt at most one CLOCK_THREAD_CPUTIME_ID read. The fifth marker closes the fourth saved interval. The existing qualified normal tail finalizes the summary without a sixth clock. There is no hot-loop clock or polling timer added by this companion.

The fixed terminal output has four nanosecond durations plus `clocks`, `valid`, `incomplete`, `error`. Invalid summaries contain zero durations. Original cancellation produces one incomplete summary without a closing clock. Timeline restore silently discards the old diagnostic. Clock failure stops subsequent reads. The adapter validates timespec sign, nanosecond range and integer overflow, rejects non-owner threads without clock calls, and preserves errno around opt-in, clock and output operations.

These times include emulation-thread CPU only, excluding sleep and other threads. Five clock calls and diagnostic bookkeeping remain in the measurement. Existing external whole-process CPU/wall endpoint readings are separate and keep their polling/tick limitations. No optimization or speed improvement is claimed. Any future optimization needs source-semantic proof and a diagnostic-off matched comparison.

## Validation and reproduction

Stripping the marked host-only additions restores the pinned original header, decoder and bridge byte-for-byte. Guest-access expression sequence is unchanged. Pure tests cover disabled mode, five-read bound, duplicates, missing/out-of-order boundaries, cancellation, restore, clock failures, decreasing values and near-maximum arithmetic. Actual decoder fixtures include causal inner-call success/failure and malformed-then-valid sequences. Unchanged policy behavior is checked against the old decoder. O0, O2, NDEBUG, UBSan and ASan configurations pass. The actual bridge fixture substitutes a synthetic host clock only for the test, exercises exact1/0/01/empty environment settings, other-thread rejection and errno preservation. These tests do not execute a game.

Two O2 translation units, title decoder and runtime bridge, are rebuilt with the new private header first. The other467 of469 baseline objects are reused. The build hash-checks1,158 protected inputs before and after. This inherits the existing compiler/header environment and is not hermetic. Original source, state, binary and input fixture are preserved.

```
python public/visual-skip-map-setup-phase-cpu-v1/prepare.py --output private/visual-skip-map-setup-phase-cpu-prepared-v2
python public/visual-skip-map-setup-phase-cpu-v1/test_prepare.py
python public/visual-skip-map-setup-phase-cpu-v1/test_bridge.py
python public/visual-skip-map-setup-phase-cpu-v1/build_o2.py --prepared private/visual-skip-map-setup-phase-cpu-prepared-v2 --output private/visual-skip-map-setup-phase-cpu-native-o2-v2
python public/visual-skip-map-setup-phase-cpu-v1/run_trial.py --binary private/visual-skip-map-setup-phase-cpu-native-o2-v2/SRW3_UI_Native_Prototype --run private/visual-map-setup-phase-cpu-square001 --port 4560 --square
```

Use fresh absent private output paths. The copied-state trial uses the unchanged ordinary one-frame Square harness and its bounded command allowlist. Original voice/XA settings and the copied overlay_cache=false profile are retained. Audio uses SDL dummy output: original audio-cleanup lifecycle confirmation is possible; actual listening quality is not verified. Game images, raw state and generated game source remain private.

## Fixed native result

The single ordinary Square run completed with scope1/1/0, all five semantic lifecycle events, original SFC325/357, one commit,97,730 existing VSync applications, presentation held at1 then resumed2 and completed3, and normal exit0. All three before/after/completed RGB images equal the frozen voice baseline; all1,158 protected inputs remain unchanged. The quit reply reported busy/frozen, but the process exited0 normally without forced termination.

Valid owner-thread CPU intervals were initial map218.159261ms, layout setup692.693453ms, resource sequence524.441753ms and final map102.093161ms; clocks5, incomplete0, error0. This new run totals1,537.387628ms inside map setup. CPU is distributed among initial/layout reconstruction and the later resource sequences. The source regions include productive work and readiness waits, so this result cannot identify a removable wait or justify dropping either group.

The broader existing endpoint harness measured5.445337873–5.445559217s wall and5.50s all-process-thread CPU. This has50/100ms polling and10ms CPU-tick resolution and includes diagnostic overhead; it is not a diagnostic-off speed comparison. The earlier outer-region run's1.502s is separate evidence, not a sum component or calibration to subtract.

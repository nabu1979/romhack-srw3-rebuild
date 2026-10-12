# Source versions and trial accounting

The private run.json files record exact runner, observer, installer, builder, game/environment, input, and output hashes. Source snapshots for the two early failed trials remain private. No failure was overwritten or counted as an accepted run.

- native-natural-v1: Python's imported END name referred to the callback end instead of the scenario-window end. The original-scene identity gate failed before any RAM patch or native execution. Return code 3; protected inputs unchanged.
- native-natural-v2: The corrected loader installed the then-current callback and six narration bytes. The observer requested register name fp, whereas this Redux exposes s8. It failed at the callback-entry breakpoint, before the first native instruction. Return code 3; protected inputs unchanged.
- Accepted v3: The native guard additionally requires sixteen actually processed thread records, preventing a stale inactive thread15 PC from admitting acceleration. s2 starts at 16 and becomes -1 after the first extra update. The loop preserves dynamic pointer/count reloads. The observer uses s8. Five candidate-only snapshot runs use the same frozen runner, observer, installer and native builder.
- Copied-disc cold boot: Separate run_boot.py and observe_boot.lua load the copied disc through the existing BIOS/startup path. There is no snapshot restoration, executable injection, runtime RAM installation, or debugger CPU/register control. This is one additional representative process, not a repeat of the five snapshot cases.

run_probe.py is retained unchanged as the engine that generated the five saved runs. Its inherited baseline command-line choice was not used and is not a supported native baseline mode: it would still install native code. Use the candidate-only run_native.py interface. Frozen original-code evidence provides the three reused baseline runs; those original runs were not launched again.

Final process accounting: eight new game-process trials, comprising two early failures, five accepted snapshot runs, and one accepted copied-disc cold boot. Host-model cases, callbacks, and logical updates are separate quantities and are not added to prior combat-fixture counts.

# Linux / PortMaster implementation status

Updated 2026-10-18 16:51 UTC. This is an implementation checkpoint, not a completed-port claim.

## What can currently be tried

The private ARM64 PortMaster-shaped startup/control trial is saved in the existing owner Drive folder as `SRW3_UI_native_aarch64_private_trial_20261018.zip` (SHA-256 `155fffab95e253537b84441c26c911d6dc6831fa578f1edb6b479f8a1d18afe6`). It requires the owner's verified UI-integrated CHD. It contains neither full SFC game-rule integration nor the new per-battle Square omission. The saved file was downloaded again and its bytes verified. No public release or PortMaster catalogue submission is planned.

Native Linux x86-64 and ARM64/QEMU have reached the existing UI game and battle/save-load paths. QEMU is an instruction/ABI test, not a handheld performance, controller, display, or CFW compatibility result. Individual device adjustments follow the owner's actual trial rather than blocking initial delivery on an exhaustive device matrix.

## SFC game behavior connected so far

The separate x86-64 experimental runtime owns hit, critical, damage, and RNG for a tightly verified ordered GM/Dra-C profile. A native trial completed two owned exchanges separated by an explicit original-PS1 reference exchange. A second fixture produced an enemy counterkill and completed the original removal/cleanup before the next normal counter-selection prompt. The tested packet/HP/flags/actor-removal and VM-return guards are more specific evidence than a screenshot of another same-named enemy.

A bounded fourth cleanup now completed on x86-64: after the enemy counterkill, one explicit nonlethal PS1 reference encounter returned normally to the map. ARM64/QEMU also completed the first owned exchange and its original cleanup, reached the next normal counter prompt and exited0; later ARM exchanges remain untested.

See `sfc-owned-lethal-trial/native-two-encounter-validation.json`, `sfc-owned-lethal-trial/native-counterkill-validation.json`, and `sfc-owned-lethal-trial/native-terminal-reference-validation.json`. Test seeds are explicit one-time fixtures, not a product campaign seed policy. Reference encounters remain PS1 behavior and are reported as such. Full roster/campaign coverage, all SFC movement/range/resource/status rules, save-state ownership, and status-screen consistency remain incomplete. The PS1 manual per-battle counter choice is the owner's explicit exception to SFC gameplay fidelity.

A separate initial GM saber profile also completed normal weapon selection, source-derived SFC hit/damage, strict original commit/cleanup and next-prompt return on x86-64. Its weapon-specific result context was corrected from static source evidence, preserving the earlier spray profile. See `sfc-gm-saber-trial/native-validation.json`. This remains one bounded encounter, and the menu still displays PS1 stats.

## Square animation omission

A separate experimental runtime accepts a one-frame Square request at the guarded confirmation boundary, holds actual host presentation and audio, executes the original game path, and restores output on normal cleanup. The original prototype took roughly 38 seconds; O2 compilation reduced one earlier run to about 11 seconds. This is not yet a satisfactory omitted-animation experience.

The experimental ordinary secondary-result profile is exactly 0/2/6, with all other result/caller/native/cleanup checks retained. One fixed battle completed admission and normal cleanup. Other normal trials were refused before entry and are retained as excluded results, not counted as supported battles.

The first VSync loop-compression candidate made zero applications. Fixed-category diagnostics identified rejection before its planner: the interpreter wrapper flag can remain set while a nested compiled function executes. A source-pinned native-origin seam now permits only two compiled callsites while retaining generic boundary checks. It made 136,356 applications in a fixed-battle run, completed normal restoration, and exited0. The complete 640x480 composed pre/post images match the diagnostic baseline. Observed active time fell from roughly 14.03 to 8.02 seconds, but one-second polling, concurrent tasks, and diagnostic overhead mean this is preliminary rather than a controlled benchmark. Audible output and full architectural equivalence remain unverified. Eight seconds still falls short of satisfactory omission. See `visual-skip-wait-v2/native-validation.json`.

## Next useful work

1. Expand beyond the accepted GM saber profile toward a source-qualified Gundam player-first encounter, including one-sided/death behavior rather than relaxing fixed enemy-first guards.
2. Identify remaining host CPU costs in the eight-second omitted battle and reduce latency without discarding guest state.
3. Complete ARM64 execution reporting and preserve the existing trial basis.
4. Continue campaign mapping only where actor, weapon, range, resource, and terrain evidence is established.

Original game data, generated game C, binaries, screenshots, and saved states remain private. The old stopped Redux monitoring test has not been resumed. The new runtime still has interpreter fallback; neither complete AOT coverage nor full game completion is claimed.

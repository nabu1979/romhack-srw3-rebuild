# Linux / PortMaster implementation status

Updated 2026-10-18 20:01 UTC. This is an implementation checkpoint, not a completed-port claim.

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

## New integrated and ARM64 checkpoints

The frozen x86-64 combined runtime now runs SFC-owned ordinary hit calculations and scoped Square omission together. Normal and Square trials produced the same two result packets, completed the original commit, returned to the next counter prompt and exited0. Square began/ended once without cancellation, compressed 128,511 waits and resumed normal presentation. The final stats and menu pixels match; the full image differs in the map animation area. Audible output and global FX/state equivalence are not established. See `owned-visual-integration-v1/native-validation.json`. This is still one accepted nonlethal fixed encounter, not campaign support. ARM64/QEMU also completed the same normal and Square trials, each with the next prompt and exit0. The before/completed images in this ARM pair match fully. Square began/ended once without cancellation, compressed 134,091 waits and resumed held then normal presentation. See `owned-visual-arm64-v1/native-validation.json`; physical handheld behavior and speed remain unverified.

The separately optimized ARM64 owned-trial binary now has 457 direct translation units at O2. Official QEMU execution confirmed one owned exchange, one cleanup, the next prompt and exit0. Earlier incomplete/no-audit runs are preserved and distinguished in `sfc-owned-lethal-trial/native-arm64-o2-validation.json`. This is not a controlled performance result or physical-device test.

Normal gameplay produced a stationary Gundam rifle attack against the known enemy at range4 and a start-before-calculation checkpoint. Static producer/commit analysis confirms a one-sided call sequence, no secondary calculation, and one finite-ammo decrement. The authenticated source reader and declared-input arithmetic pass independent tests; the SFC core for that bounded declaration is damage725/hit124. A dedicated current-capture, publication and cleanup runtime now completes that rifle battle on x86-64. Revision3 checks exact original action-flag/map-header transitions through a three-step causal cleanup receipt. The guarded endpoint verifies enemy HP75, player HP1500, rifle ammo9 and unchanged EN, then returns to the map and exits0. Earlier refused trials remain preserved. See `sfc-gundam-rifle-build/native-revision3-validation.json` and `gundam-player-first-contract/`.

Ordinary Save followed by a separate card-only cold CONTINUE now restores the map and a normal unit menu in the rifle runtime. Initial failed fresh-card tests combined a PST containing a cached existing SYS entry with an empty on-disk directory; the corrected test seeds a copy of the existing valid card before restoring the PST. Original cards remain unchanged. This does not establish host SFC RNG persistence or subsequent battle coverage. See `sfc-gundam-rifle-build/cold-card-seeded-validation.json`.

Snapshot work has a pure title codec, strict framing/preflight prototype, and independent MDEC/native-owner staging components. Accepted synthetic shapes and component tests do not prove usable whole-machine checkpoint restore. These optional results are preserved, but snapshot/rewind completion is not a new requirement. Normal in-game memory-card save/load plus SFC RNG continuity is the prioritized save path. Runtime SFC snapshot/rewind blocks remain in place; see `sfc-snapshot-preflight/` and `sfc-owned-checkpoint-stage/`.

A separate x86 host PCM capture confirmed 6.502 seconds of all-zero samples inside the quiet interval and resumed nonzero output about 0.163–0.209 seconds after the observed end boundary, followed by about 20 seconds of continuous output. This is numerical output evidence, not listening or proof that the correct music/voice content resumed. An existing disabled-SPU canonical CD FIFO condition remains outside this result. See `visual-audio-resume-review/capture-results.json`.

The normal-card path now has a tested boot-lifetime RNG candidate and a pure reusable fixed-profile owner. These are not connected to the runtime. The candidate's reserved next-boot seed policy is explicit and does not claim identical original hardware cold-boot timing. Logical PS1 CONTINUE success/cancel boundaries are being established from source before host lifetime integration; generic card-sector reads are not treated as a completed campaign load. See `sfc-card-rng-lifecycle/` and `sfc-reusable-owner/`.

## Next useful work

1. Integrate the proven normal-card path with the boot-lifetime SFC RNG owner, then expand beyond the accepted fixed encounter profiles without relaxing their source-qualified guards.
2. Retain the verified x86/ARM64 SFC/Square behavior while reducing the still-visible omission delay.
3. Prioritize normal in-game memory-card save/load and correct SFC RNG continuation. Complete whole-machine snapshots are not an added trial/completion requirement; unsupported snapshot/rewind paths remain blocked.
4. Continue campaign mapping only where actor, weapon, range, resource, and terrain evidence is established.

Original game data, generated game C, binaries, screenshots, and saved states remain private. The old stopped Redux monitoring test has not been resumed. The new runtime still has interpreter fallback; neither complete AOT coverage nor full game completion is claimed.

## Shared running Session and ordinary card continuity (20:01 UTC)

A new shared Lifetime now owns the one running SFC ring, battle publication and card-operation leases. The fixed initial rifle exchange completed with boot=1, publication=1 and cleanup=1. The second native composition replaced only VM shard122 and added two card bridge translation units (470 linked objects, 467 reused); source and original object hashes stayed unchanged.

In one x86-64 process, normal Save completed twice, then choosing No returned to the title and CONTINUE loaded the campaign into the normal map. The unit menu accepted normal input and the process exited0. Host counts remained boot=1, publication=1, completed battle=1, save=2, load=1. Each card callback internally checked the full ring, boot generation and publication count stayed unchanged. There was no post-admission snapshot restore or seed reinjection. See `sfc-profile-card-build/native-validation.json`. The first Save was followed by Yes while correcting the test controller direction; the second Save preceded the verified No/title/CONTINUE route.

This still uses an explicit one-time test ring and source-qualified initial rifle profile. Platform-entropy production boot, arbitrary encounter/outcome coverage and other weapon adapters are not claimed by this result. `sfc-profile-production-boot-plan/README.md` describes the separate candidate and its durability/error boundaries. No custom RNG bytes are added to original cards.

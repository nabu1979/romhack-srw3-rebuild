# A: current original-PS1 no-animation route

This is a read-only summary after implementation was stopped by owner1792451259.181599. No new method or runtime test is performed for this comparison.

## Control and result ownership

Existing recipe and source proof establish the normal battle sequence:

- Original89/04 calculation wrapper8009426C runs before selection of presentation.
- D0/02 tests original flag ID1 at800B9EFC. The current host module can select the original not-taken BEQ arm800B9F04 once, after an independently authenticated Square confirmation. It does not write the persistent flag, registers, PC, RNG or result values.
- The original true arm calls800C1D34 to clear its transient condition bit. Original F0 chooses the existing common continuation; original89/0A runs. The animation-only sequence is not entered for this selection.
- Shared original processing follows, including finite scenario continuation. Original89/05 commit entry800957A8 and tail80095DA4 still execute.
- Original outer terminal is bytecode08 at11E94 (operand11E95), handled by80069F18. A distinct host watcher accepts its exact return, then waits for a new independent prompt and fresh release/Square edge. The first request cannot authorize another battle.

These addresses identify existing source and hook points, not replacement game data. See ps1-native-no-animation-v1/README.md, ps1-native-binding-v7/POST_COMMIT_EXIT.md and ps1-native-binding-v7/POST_COMMIT_FOLLOWUP.md. The module does not import SFC rules or map-weapon calculation.

## What runtime evidence actually establishes

The fixed first-story trials preserved in ps1-native-route-recipe-v7-replay/FINDINGS.md and run025-027-validation.json qualify a lethal player attack, enemy attack plus critical counterattack, next normal animation, and another separately requested skipped enemy exchange. Authoritative known HP/EN/morale/ammo/damage and removal agree with ordinary comparisons. Continuing both paths removes an earlier timing-dependent enemy EN difference. Map input responds after the skipped sequence.

The timing comparisons include load and120 release frames: player approximately36.87→5.19 seconds and first enemy exchange65.61→14.91 seconds, one sample per route with diagnostics. They are not an exact press latency or handheld prediction.

Individual EXP/funds/death-event fields and every special battle were not exhaustively compared. Preserving the same original shared commit path is structural evidence, not a claim that every downstream field has been independently validated. Full future RNG bitstream equality is also not proven: the current battle's original calculation precedes the presentation choice, while animation/postprocessing may consume other randomness. Dummy audio provides no physical sound-cleanup verification.

## Assessment boundary

A already avoids the ordinary battle-animation route rather than hiding its output. A map-weapon-based alternative therefore needs a demonstrated additional benefit and an exact owner/result/counterattack contract; its name alone does not establish that it is faster or safer. Map-effect cleanup ideas can be considered separately without replacing the normal calculation or commit. Final recommendation awaits the bounded actual map-weapon and SFC debug-skip findings.

The same-binary paired trials were v5-replay for player and v6-replay for enemy. v7 is a post-commit lifetime correction; its first-battle results were regression-compared to those preserved baselines. The two subsequent enemy exchanges and continuation comparisons use v7. Do not relabel all prior normal trials as newly run v7 normal trials.

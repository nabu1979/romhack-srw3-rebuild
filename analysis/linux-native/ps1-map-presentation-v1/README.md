# Bounded MAP result presentation prototype

Owner instruction 1792472741.504889 (2026-10-20) authorizes a small implementation and paired verification following the saved MAP-flow analysis. This is work in progress, not a completed battle-skip release. SFC combat replacement remains paused.

## Single result owner

The adapter holds the existing normal script at operand `80011EEF`, before its canonical `89/05` dispatch receipt. Its nested return slot must be `80011E8A`. During presentation, an explicit native adapter returns zero through the original VM unwind so ordinary renderer task frames can run. After all owned renderer descendants retire, the original `800934F4 -> 800957A8` commit executes once. No MAP calculation (`89/08`), MAP bookkeeping (`89/09`), raw-HP writer (`81/06`), or MAP defeat handler (`89/06`) is invoked by this adapter.

The renderer consumes the original immutable result `+2` damage, not the mutable presentation `+4`. HP, EN, ammunition, morale, experience, funds, defeat and RNG are not written by the display adapter. Normal commit retains these responsibilities.

## First fixture is deliberately narrow

The preserved enemy-turn slot07 fixture produces primary flags3/damage336 and counter flags6/damage489; the counter is critical. The first adapter admits exact flags3/6 and ordinary selected slots1/2, two distinct actors/raw robot rows, positive damage strictly below each recipient's current HP, no substitute target (`actor+8 == FF`), and no linked target (`actor.flags &4 ==0`). The values are observed fixture evidence, not universal side identifiers. This first display uses ordinary damage digits and HP gauges; a critical banner is not yet implemented.

Admission snapshots both result records, actors/action slots, table pointers, actor rows and raw robot rows. These remain unchanged throughout the display lease. Effective maximum HP is obtained by the original renderer's original builder, not guessed from a raw-row field.

## Renderer lease

- Number script closure: MAP_EFF `[133A,13F0)`.
- Gauge closure: `[15B1,1653)`, including the last branch operand.
- Existing native source authentication still covers renderer/palette helpers. Both script closures are authenticated at admission and each presentation tick.
- Admission now requires every renderer pool task to be inactive, at least eight records, no pending tasks, an empty update callback slot and its enable bit clear. Debug task mutation, renderer pause and disabled drawing are rejected.
- The original `8005B130` lifecycle is reproduced: install `8005BE78` only in empty slot `8015BD3C`, and set only `80153350 & 1`. After all owned tasks retire, reproduce `8005B154` by clearing that owned slot/bit, preserving unrelated flags. Foreign active tasks during this lease fail closed.
- Owned roots/descendants are tracked through the native 40-byte task records. A queue count of zero, signal readiness, or a root disappearance alone is not completion.
- Gauge readiness precedes number palette preparation and number enqueue. Original palette restore occurs after number signal0. Both trees must retire, with their active bits and both stream pointers cleared, before entry reuse or lease release. The original ten-tick post-number delay is retained initially.
- Reproduce only the verified display configuration from `81/0B/01/D2/30/02/11` and `81/0F`: digit mode, number palette source/destination and gauge style. Do not replay the enclosing hit/critical effect.
- Current effect entry, style, shared display counters, positioning scratch and owned signal bits are restored only after retirement in the same timeline.
- Unchanged results/raw rows, task ownership, source or timeline failure terminates the isolated trial. It never falls through to normal commit with live presentation tasks, or restores old scratch into a new timeline.

Original asset bytes, generated game C, test RAM, executables, screenshots and savestates remain private. This directory contains authored adapters, reproducible source splices and synthetic tests; no new third-party license grant is made.

## Reproduction and current evidence

Use the existing approved framework revision53a057f and project-local Debian dependencies. Source `dependencies/env.sh`. `prepare.py` invokes the retained pin-checking native-route recipe and emits an additional splice only beneath a fresh `private/` directory. Original splice bytes are recoverable; generated game code is not published.

The new host owner tests passed O2, UBSan and ASan before runtime testing. The inherited binding tests plus the exact nested precommit-boundary tests passed5732 checks. These are host/static-source checks, not game execution.

## Runtime evidence, 2026-10-20

- run032: the first adapter reached its precommit boundary but timed out after3601 ticks. MAP renderer update slot was absent; queueing alone did not start rendering. No commit or successful return was claimed.
- run033: diagnostic save incorrectly requested slot12, outside supported0..11; no state was saved. This was corrected without changing game memory.
- run034: ordinary test-created slot11 showed queue count1, no active tasks and callback slot0. The saved mode49 had no pause20 bit, excluding that alternative explanation.
- run035: original renderer registration lifecycle added. Two side display trees retired in176 ticks/3.469 seconds, then the original canonical commit ran once. Square sample to screenshot return candidate was9.899 seconds, separately from13.255 seconds since load request. The candidate was the subsequent prompt matching known menu/status regions, not a demonstrated manual cursor response.
- run036: same binary, same initial state, identical120 released frames followed by one Circle press. Comparison matched both complete actor/robot/pilot/ammunition-resource rows, HP/EN/level/experience stored value/kills/morale, funds and aggregates, opaque action-resource byte, immutable result flags/damage. Mutable presentation remainder+4 differed as expected and is not part of semantic equality.
- This fixture's final HP was311/564 and immutable damage336/489. There was no defeat. It establishes neither additional recipients/events nor whole-save, subsequent RNG or physical audio equivalence.
- Important failure: screenshots from run035 contain unreadable multi-colour digit/gauge sprites. Required display texture/initialization is still incomplete. This is not a usable result display or completed skip release.
- The subsequent source narrows admission to all renderer tasks inactive and rejects any new foreign active task. Unit verification covers this guard; run035/036 used the preceding registration binary with a saved fixture independently verified to have all tasks inactive.

The test runner separates accepted Square's host monotonic timestamp from load time; screenshot return is sampled at250ms. Broader miss/no-counter/first-hit defeat/guard/zero/special cases remain unverified. No ARM or SFC combat integration was resumed. Next: identify only the missing digit/gauge initialization, repeat the bounded pair, then verify a real next input and other bounded cases.

## Limited metadata recovery and readable display (v3)

The run035 visual failure was traced to omitted original `81/1D/00` metadata-cache restore. That original command copies VRAM `(832,0,86,256)` to RAM `8018701C..80191C1C`, overlapping palette/descriptors and unrelated renderer scratch. The prototype does **not** replay that full copy.

A read-only comparison against decoded original EFFECT.BIN entry B3 confirmed the following in both original slot07 and diagnostic slot11:
- 17 descriptors B5..C5: cache `[7DE6,7ED4)` matches the original converted records,238 bytes, SHA256 `c18461800529b782d06aababafc85430a915cafb8ed20bb663bdc1872cf91570`.
- Bank3 palette source: cache `[64C0,66E0)`,544 bytes, SHA256 `5dcb6442c4b6c803a9476edd123fb495f4c13bd0969d9c8c00a1f44712a48a80`. Bank3 starts at colour60, not the palette-pool base.
- Existing glyph pixels at VRAM `(340,224,24,16)`,768 bytes row-major, SHA256 `4a5bd2664af23511addd29d82b95bb4345884220f76885a01258dfc8898d900f`. Pixels already match and are never rewritten by this prototype.

`MetadataLease` authenticates those cache/pixel hashes and original bank bases before touching RAM. It backs up/restores only RAM `8018EE02..8018EEF0` descriptors, `8018D4DC..8018D6FC` palette source and `8019E000..8019E220` palette shadow. It stages the original 7C/00 palette subset; the game's existing frame uploader transfers the shadow. Existing FD10/F84C helpers copy palette RAM, not directly GPU VRAM. Descriptor/palette-source bytes are checked unchanged throughout the display. After both trees retire, all leased bytes are restored and a normal frame boundary is passed before the single normal commit.

- run038 v3: damage digits and HP gauge render recognizably on the map. `frame-021.png` shows the counter's489 digits at staggered heights and an HP gauge; `frame-014.png` captures the primary336 animation in progress. This retains original jumping digits rather than adding a summary window.
- run039: same v3 binary, same slot07 and release120/Circle1 input. The complete bounded result comparison again matches all six categories in `metadata-battle-comparison.json`: actor/robot/pilot/ammo rows, funds, funds/experience aggregates, action-resource byte, immutable result flags/damage. Final HP311/564; no defeat.
- v3 binary SHA256 `d6f6ff2881def1d30b496cddc459fcff4d3afe5ee041dedaa96d372e49b82f59`.
- Single run038 display interval3.472s/176 ticks; Square-to-next-prompt candidate8.682s; load-request-to-candidate12.037s. Normal run039 load-request-to-candidate49.475s. These are distinct timing boundaries and single trial observations, not a guaranteed speed.
- Metadata admission/corruption refusal/exact whole-RAM restoration tests passed O2, UBSan and ASan using private fixtures. Existing renderer owner tests and5732 binding checks also pass. Runtime v3 includes the all-pool-inactive/foreign-task guards added after v2.

For reproducible private unit inputs, run `metadata_fixture.py` with the existing private slot07 path and `private/map-presentation-20261020/unit` as output, then `run_tests.sh`. The fixture script refuses non-private paths and different existing fixture bytes. No fixture bytes are committed.

run040 repeated the same first display and accepted Circle at the next prompt, entering the next normal battle animation. Subsequent map return is NOT established: its dimensions-only candidate and settled images were black transition frames. The return predicate has been corrected to require visible map content; revalidation is pending. Its first display took4.371s and Square-to-prompt candidate10.615s, showing host timing variability.

Remaining: extend bounded supported cases. Current admission still only accepts the first nonlethal two-hit profile; miss/no-counter/defeat/guard/zero/special cases and physical audio remain unverified. This is not yet a completed or broadly usable skip release.

## Second fixed battle and visible input checks

- v4 admits the existing next nonlethal pair flags3/2 as well as3/6; bit0 is copied from the selected effective weapon record+32 and is not treated as an attack-executed flag. Bit2(hex4) is critical; hit is hex2.
- run041/042 use one v4 binary (`b26fa830aba2522d83fdc4698417e57c3bf0d9a5ff36ae3264db909ed7a9108b`) and identical post-first-battle fixture SHA256 `2866699f6b4c8c6edb85e33f8f7f9182d8544de5cc5dcfc339dbd6c4a75ffb98`, with120 released frames then Circle/Square. Final HP470/229 and all bounded comparison categories match (`second-battle-comparison.json`). Both settled screenshots were opened and show the visible star map, rather than black transitions.
- run042 first visible-map candidate was5.103s after Square, with4.607s/176ticks inside presentation. The visible-map candidate does not establish immediate user control: the enemy phase continues.
- run043 resumes the completed run042 state and waits; the first directional probe overlaps an automatic camera/fade transition, so it is not clean evidence of cursor response.
- run044 resumes the resulting state and waits for stable map visuals. Opened `continue-3.png`, `after-right.png`, and `after-left.png` show the white cursor move with one Right press and return with one Left press. The restored state contains no active native display owner.
- The left/bottom brown missing-background rendering defect is still present. The earlier v7 `run031-native-v7-map-input/after-right.png` shows the same defect. No claim of general rendering correctness is made.

`trial.py` now excludes black transitions and allows an explicit existing private fixture. `map_input_probe.py` records ordinary directional presses and screenshots; its command acceptance alone is not evidence of game response. Evidence images are inspected before claiming response.

## First-hit defeat / no-counter narrow probe (v5)

The existing player fixture produces selected slots3/FB, primary result0A (hex: hit2 + lethal8), counter result0 and counter damage0. This exact combination is admitted as one presentation side, while both actor/raw rows remain protected. The single side additionally requires damage==currentHP, nonzeroHP, distinct valid recipient/attacker rows, and no substitute/link. General no-counter inference from a zero result alone is not made.

The original pure gauge root15B1 supports a zero endpoint: FB0C (80066724) bounds the depletion counter at initial length, including a one-step minimum when rounding gives length0; FB0D and the saturating loop decrement retire after the existing number signal2. No HP writer81/06 or defeat wrapper89/06 is invoked. The normal canonical commit still handles defeat/rewards once.

- v5 binary: `9cdd64e6552ef726da3e9d44bde983746626b66266d5b948d51b93e6e22de80f`.
- run045/046 same binary/player slot06 SHA256 `dac426746dd75505e2ac981c865fb11ca563b8bbab7a1e489bf18e3ddcac355d`, release120 then Square/Circle.
- run045 displays474 and depleted HP gauge, retires in88ticks/2.545s and commits once. Square-to-known-map-region candidate2.935s, load-to-candidate6.413s. Normal load-to-candidate28.605s. Both settled screenshots were opened and show the map with defeated target removed.
- Both give targetHP0, attackerHP3000, money1000→1300, attacker kills10→11, experience stored value500→463, morale100→104. Target morale102, EN and ammo-resource rows match. Immutable result/damage, money and experience aggregates match.
- **Raw full-row mismatch retained and classified:** actor0 byte+3 is normal0B vs skip09. All other captured actor/robot/pilot/ammo bytes match. `lethal-battle-comparison.json` retains actors=false. Static writer and rendering-consumer evidence identifies precisely this row+3 bit1 (word0 bit25) as selected-actor display blink phase, not an action-completed flag. This supports bounded combat-result equality while preserving the raw discrepancy.
- Blink evidence: `80076078` selects the cursor's occupancy actor at80076094..C0. With80152A38+4 bit1 enabled, old selection's bit25 is restored at80076248..64; byte counter+5 divisible by20 triggers bit25 XOR at800762B8..E8, followed by counter increment800762EC..FC (8-bit wrap, not a strictly uniform20-frame period). Renderer80078D28 gates actor collection at80078E38..44 and selected drawing at80078FC8..D4 on `(word0 & 03000000)==03000000`, then queues drawing through800791DC→80109750. Another drawing gate800794F4..79504 uses `(word0 & 1B000000)==03000000`, then80079594. Disabling blinking restores the selected bit at8008C5E8..630. Only this one bit is classified separately; the remaining actor row stays compared. This is static writer/consumer evidence, not runtime identification of the last writer at capture or an exhaustive proof of every consumer.
- A diagnostic logging defect prints `number_root_seen side=1` during the final side counter increment even though only one side was displayed (88ticks, no second enqueue). It is not evidence of a second attack or counter. Functional single-side retirement is covered by the new host tests; the log condition is subsequently restricted to an active display. O2/UBSan/ASan presentation/metadata tests and5732 binding checks pass after this logging-only change; no new game comparison is claimed for that change.

Miss, zero hit, guard and special effects remain outside the admitted profiles. Original MAP wrappers1311/1592 skip numbers/gauge when delta0; miss does not enqueue via89/09. These cases must not be collapsed into a fabricated0 display. Original result flags are hit2, critical4, lethal8 and guard `(flags&30)==20`; bit0 is weapon-derived, and standalone10 is a separate classification field whose general label is not assumed.

## Preserved recovery checkpoint

The private Drive backup `SRW3_private_MAP_display_checkpoints_20261020_0642UTC.zip` preserves v3/v4/v5 binaries, matching initial and completed states, evidence images/logs, notices and restoration instructions. It references verified main `6ec566132b3063a898c0295173d972fa9655ec79`. The new archive is94,420,205 bytes, SHA256 `4271896bb3b022c78454d2c59f2a37f127f8ecb09949361936438ef3b58f5c2f`. The downloaded bytes match, all111 archive entries pass CRC and every manifest payload hash agrees. Original inputs and prior saves/backups remain unchanged. This establishes byte-level restoration material, not execution on a different machine. Required external disc and prior runtime-library backup are identified in the private manifest. No game data or backup payload is committed here.

Unsupported profiles currently keep the original no-animation continuation without the new MAP feedback. Before treating this as general-use software, they need either their own validated display path or a safe original-animation fallback with next-prompt input rearming. A naive `cancel()` at branch time is unsuitable: it clears the current VM return receipt and retains the already-issued input lock. The fixed profiles above remain a bounded prototype.

## Fixed defensive action (v6)

The ordinary menu's Defense selection uses secondary selected action FC, not a counter weapon. Static generated-source evidence:80093BF8 stores FC/FD to8013C0AD;80094590..945CC maps opposing FC to result classification20;80094928..94940 skips an actor's attack calculation for FB/FC/FD; original commit80095A74..95A88 likewise skips weapon consumption for those actions. The primary action remains its selected weapon slot.

- The new narrow admission requires primary slot1, secondaryFC, primary result23, counter result/damage0, and positive nonlethal primary damage. One original number/gauge side is shown. Its renderer is purely numeric/HP feedback; no new Defense text/effect is claimed.
- The display's single-side host contract now accepts positive damage up to currentHP with secondary damage0. The native profile still separately pins lethal damage==HP or defensive damage<HP. Both actors/raw identities and full result publication remain leased unchanged.
- v6 binary SHA256 `2a3d9585a3f57b8397e662042cc60d21292bf63c8e2d3b501ac04c884ed7a4b7`. All existing O2/UBSan/ASan metadata/presentation tests, the new single-positive/no-counter test,5732 binding checks and the native link pass.
- run050 Square and run051 Circle use that same binary and original slot07, release120, three normal Down taps separated by8 frames, Circle to select Defense, release12, then the requested start button. No game memory is written by the test.
- `guard-battle-comparison.json` matches all six bounded categories. Damage168/flags23, defenderHP900→732/EN80, attackerHP800/EN91, unchanged funds1000 and zero reward aggregates, actor/robot/pilot/ammunition rows and morale agree. The two settled screenshots were opened and show the same next prompt. Mutable result+4 differs and remains excluded from immutable result comparison.
- run050 presentation88ticks/1.763s; Square-to-visible-next-prompt candidate2.164s; load-to-candidate8.254s. run051 normal load-to-candidate31.281s. Single host observations, not benchmark guarantees or proof of exact immediate input readiness. Digits are the original staggered jumping animation; sampled still frames do not show every digit at once.
- Attempt history is retained: run047 selected Defense but omitted the second start confirmation, so no battle occurred. run048 completed the normal defensive battle visually, but the runner's old fixture-specific crop comparison prevented automated acceptance/save. run049 corrected that test predicate and captured the baseline. These are operator/test-harness issues, not game crashes or failed damage calculations.

The test runner names future Square timing as `square_sample_to_observed_candidate_seconds`, avoiding an unsupported control-readiness label. Miss/zero/special remain unsupported. Static review found no certified readable MISS/evasion/zero text entry in the existing pure MAP paths; blocked-effect39 is not a substitute for a generic miss label. `FALLBACK_PLAN.md` records the additional contract needed before safely restoring normal animation for unsupported cases while rearming the next Square.

run052 repeated the fixed defensive Square case and then used one more Square at the next prompt in the same process. Audit records input_accept2, calculation2, branch_accept2 and commit_complete2 with token_failure=none. The next battle was outside the narrow MAP profile, so it explicitly logged unsupported_narrow_profile and used the existing no-animation continuation without MAP feedback. Its opened follow-settled screenshot shows the map. This proves next-prompt rearming for this sequence, not second-battle MAP presentation or a same-binary result comparison of that second encounter. Unsupported-profile handling remains a real gap rather than being hidden by the return-candidate detector.

## Assessment checkpoint

See `EVALUATION.md` for the verified coverage, remaining gaps, bounded special-class experiment and recommended next milestone. The default source and local runtime build are restored to verified v6; the unexercised0182 candidate remains private and disabled. The v6 private0711UTC recovery archive was re-downloaded and all bytes/entries verified. Further original-animation fallback state-machine changes have not been started at this evaluation point.

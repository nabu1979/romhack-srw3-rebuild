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

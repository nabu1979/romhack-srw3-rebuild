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
- No pending renderer tasks, no active MAP_EFF stream anywhere in `[801C0000,801D0000)`, safe dynamic-allocation mode, and at least eight free task records are required initially.
- Owned roots/descendants are tracked through the native 40-byte task records. A queue count of zero, signal readiness, or a root disappearance alone is not completion.
- Gauge readiness precedes number palette preparation and number enqueue. Original palette restore occurs after number signal0. Both trees must retire, with their active bits and both stream pointers cleared, before entry reuse or lease release. The original ten-tick post-number delay is retained initially.
- Reproduce only the verified display configuration from `81/0B/01/D2/30/02/11` and `81/0F`: digit mode, number palette source/destination and gauge style. Do not replay the enclosing hit/critical effect.
- Current effect entry, style, shared display counters, positioning scratch and owned signal bits are restored only after retirement in the same timeline.
- Unchanged results/raw rows, task ownership, source or timeline failure terminates the isolated trial. It never falls through to normal commit with live presentation tasks, or restores old scratch into a new timeline.

Original asset bytes, generated game C, test RAM, executables, screenshots and savestates remain private. This directory contains authored adapters, reproducible source splices and synthetic tests; no new third-party license grant is made.

## Reproduction and current evidence

Use the existing approved framework revision53a057f and project-local Debian dependencies. Source `dependencies/env.sh`. `prepare.py` invokes the retained pin-checking native-route recipe and emits an additional splice only beneath a fresh `private/` directory. Original splice bytes are recoverable; generated game code is not published.

The new host owner tests passed O2, UBSan and ASan before runtime testing. The inherited binding tests plus the exact nested precommit-boundary tests passed5732 checks. These are host/static-source checks, not game execution.

Runtime build and the first same-binary normal/Square paired test are pending at this checkpoint. The test runner separates the accepted Square sample's host monotonic timestamp from load time; screenshot-based control return remains sampled at250ms. Actual visible digits/gauge, state equality, one commit, next input, sound and subsequent battle still require verification. Broader miss/no-counter/first-hit defeat/guard/zero/special cases are not claimed supported.

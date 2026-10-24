# B9 continuation base-relative correction v28

Phone evidence identified `b9_capture` failure after a second accepted calculation/branch: known player profile, base depth1, B9 call depth3, shared return identities11E6E/1702E at base/base+1, full source/core pins valid. The prior failure mask `4000c180` contains only bits7,8,14,15,30: enemy-only absolute depth/prefix checks. Raw user log remains private.

## Limited correction

Only `(player52, base1)` and `(enemy51, base6)` are accepted. Caller/shared depth is base+2; callback depth is base+3; nested withdrawal dialogue is base+4. The sealed prefix preserves exactly base+2 entries within the existing capacity8 array. The eight instruction bytes, same RAM owner, epoch/root/token, occurrence/counts, callback code pins, A/B entry/pop addresses, replay return, immediate next-instruction join, original prefix, and exact dialogue return contract remain mandatory. No unconditional unlock or arbitrary-depth permission is added. Cancellation/commit/result/presentation decisions are otherwise unchanged.

The separate Machine withdrawal dialogue guard is corrected to the same known bases and base+4 depth; no other Machine role changes. Its header is unchanged. Binding diagnostic mask bits7/8/14/15/30 now describe known profile/base, base+2 depth, base/base+1 shared slots, and prefix0..base-1. Callback/dialogue slot fields are base-relative. Other v27 diagnostic definitions remain applicable.

## Source basis

The existing shared-script chain already records11E6E at token base and1702E at base+1 (`shared_e8`, `shared_external`). Original native callback helper800B2130 reads VM depth from8013BF98, indexes80150D08 by that depth at800B213C–2148 and increments it at800B216C–2174; it does not require an absolute enemy depth. Existing pinned A/B script entries1637C/163B3, terminal08 at1637F/163D5 and nested dialogue16519 are unchanged. The source/runtime mismatch was in host validation's absolute stack indices, not a new guest script or result modification.

## Focused verification and reproduction

`bash run_focused.sh NEW_OUTPUT_DIRECTORY PRIVATE_SOURCE_RAM` uses only repository-authored code dependencies; the private 2MiB source RAM is read only for existing code-pin validation and is not published. No ROM/instruction payload is embedded in tests. The authored fixture exercises public Binding notifications through original calculation, A/B pushes/pops, nested dialogue, shared join, commit and outer exit for both known profiles. Invalid depth/prefix/lease/return/next instruction and lock retention remain tested. Machine tests separately exercise both dialogue bases and reject unknown base values.

Final O2 warnings-as-errors: Binding2562 and Machine250 assertions passed. The same Binding test against v27 fails at the first player `A push` (exit1). These are synthetic host checks grounded by the phone failure and unchanged original code pins, not a claim that the repaired APK has run on the phone. Independent read-only scope review found no blocker. No APK or external write was performed by this agent. Rebuild all Binding-consuming TUs against the same new header and use this Machine cpp; do not mix the old dedicated dialogue guard.

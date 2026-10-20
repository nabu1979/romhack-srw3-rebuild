# Unsupported-profile fallback contract and implementation history

The current MAP feedback adapter is intentionally limited to the fixed profiles documented in README. It is not a general-use release. Unsupported cases currently retain the existing native no-animation continuation without new MAP feedback.

Returning zero from the generated predicate hook preserves the original latched predicate. Square confirmation does not alter the original animation setting. However, the present native owner accepts only its overridden true arm, so simply canceling ownership is insufficient for a reusable fallback.

## Existing evidence

- `native_binding.cpp`, Binding::branch: sync and testing checks precede branch-view authentication and Machine::choose_true_arm.
- `no_animation.cpp`: the D0 result must currently be selected/branch_consumed; next F0 expects F000 and return operand80011E64.
- Generated source full151,800C1A98..800C1ADC: original animated arm instead returns6002 at operand80011E57; VM advancement reaches80011E59.
- Original route:91/02/00, call800183EC, call8001385E, then89/0A at80011E65.
- Binding::cancel clears current call receipt and invalidates the input adapter. Adapter::invalidate deliberately retains its issued token/lock. A direct cancel during this call would reject the immediate return and leave the next same-root prompt unable to rearm.

## Minimum proposed extension

1. Authenticate the same branch frame and immutable calculated publication. Record an intentional original decision, separately from MAP override, and return zero without clearing token or current call.
2. Accept original D0 return6003. If originalV0=40, retain existingF000 route. If originalV0=0, acceptF0 return6002/operand11E57.
3. During animation, make no game-state intervention. Passively validate timeline/root/token/base-prefix and native dispatch/return pairing. Do not falsely pin external scripts or impose the skip-only shared E8/E7 continuation rules on animation.
4. Reacquire the fixed89/0A join at80011E65 with the same base depth/prefix. Do not claim the original16-byte result publication remains immutable throughout animation.
5. Keep presentation_ready false for this original-route owner. Use the existing original89/05 entry/tail/return proof and outer08/80011E95 exit receipt, then a separately authenticated future prompt to release/rearm.

This requires a new animation-passive/rejoin contract; it is not a one-line guard. Host tests must cover both original setting values, correct and wrong join/depth/prefix, duplicate decision, epoch/root changes, unmatched returns, one original commit, no renderer admission, and later prompt rearm. Then a normal-control runtime comparison must verify an unsupported case and a subsequent supported Square request. No SFC integration or old stopped observer is involved.

## Implementation update, 2026-10-20 09 UTC

Owner1792486693.255139 approved this next step. The preceding text is the pre-implementation plan. The current candidate adds `choose_original`, an explicit original decision and passive-animation phase. Binding passes external provenance only through that phase while retaining epoch/root/token/base prefix and real native dispatch/return pairing. A pinned89/0A at80011E65 and the exact base depth are required to rejoin. The result publication is not frozen across original animation; the join itself uses a freshly captured local publication. Existing shared/commit and outer-exit/future-prompt contracts remain in force. Original-decision owners cannot start MAP presentation.

The bridge selects this path before the original predicate for profiles that do not qualify for numeric MAP feedback. It does not change the original animation preference, state or result values. An original preference that already disables animation remains the original no-animation route.

Host state-machine tests pass3826 assertions in O0/O2/NDEBUG/UBSan/ASan configurations. Binding integration passes6412 checks including both original predicate values, outer completion, next-Square rearm and explicit no-renderer admission. Runtime evidence and remaining gaps are recorded separately; these host checks alone do not establish general game compatibility.

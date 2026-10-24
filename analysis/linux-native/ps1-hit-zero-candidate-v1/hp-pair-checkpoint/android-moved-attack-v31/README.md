# Android moved-attack caller v31

Fixes one source-backed player prompt admission gap. Normal UI reproduction run269 reached the battle-start hit-rate confirmation after movement with the existing player prompt PC 80011DCB / opcode52 / depth1, but return slot 8001128D. The old caller whitelist admitted only 80011375, so Square was rejected before calculation. This reproduction does not claim all possible move/reaction routes are covered.

## Minimal production change

`player_callers.h` is shared by Input admission, Machine receipt admission and the v29 diagnostic mask. It admits exactly two player return slots: 80011375 (stationary demonstrated route) and 8001128D (moved demonstrated route). Player depth remains exactly1. Prompt script, menu, native frame, source proof, input release/edge, epoch/root and complete captured prefix validation remain unchanged. After capture even a switch from one allowed caller to the other is rejected. Enemy route and base-relative B9 lifecycle remain unchanged. No unconditional unlocking, guest result changes, or renderer changes.

Starting files: v29 Binding; v26 Input; v28 Machine. Their headers are copied unchanged and must be used consistently by all consuming TUs. The three cpp files each add the helper include and replace only the caller predicate. Preserve the v30 bridge/presentation/template-repair/generated125 integration. Native source checker and pins are unchanged.

## Source and runtime basis

Original VM05 handler 80069DE0..80069E38 pushes operand+2 and resolves a signed16 relative target. Caller80011372 enters common battle script80011BA5 and returns11375. Caller8001128A enters the same script and returns1128D. The source checker already authenticates the fixed script pages containing both callers, including page11200 (existing pin SHA256 1e52d39da8798053528d0378356beaf67120384e6f5cc1319c2c3d245234aaa2) and11300 (332bc210ae159f4e79a4dfc1a4ba07f5a263bb6b5d466f8b8506e9cb4fd4bbe2). No page or arbitrary caller is newly trusted.

Run269 used ordinary movement, Attack, weapon and target selection; no prefix or result was fabricated. It demonstrated the moved caller and old Square rejection. Local x86 repaired runtime now passes; Android device outcome remains unverified. Existing v30 weapon-menu rendering repair is retained separately.

## Focused host checks

`bash run_focused.sh NEW_OUTPUT_DIRECTORY` uses only repository-authored fixtures/modules and an existing C++ compiler, without game input. O2/warnings-as-errors: 1081 Binding/lifecycle assertions and8 Machine caller assertions pass. The same Binding tests compiled with old v29 Binding/v26 Input/v28 Machine fail with `eligible caller Square accepted`, exit1.

Coverage: both callers, all four stationary/moved successive prompt combinations, full shared/commit/outer-exit cleanup, non-battle menu Square followed by a valid prompt/release, unchanged enemy route, unlisted callers and wrong depth rejection, captured caller mutation rejection, matching diagnostic-mask behavior. This is focused validation, not a new all-mode or campaign claim. Exact root-cause phone confirmation follows the normal integration process.

## Local moved-attack runtime confirmation

Run271 (v31 Square) completed both numeric sides, pool/metadata restoration, original commit and outer exit, then MAP and ordinary Right/Left controls; exit0. Run270 (prior v30 normal) used the same input and produced the same original outcome. Independently comparing both continued endpoint metric documents gives all12 actor/raw records and the other seven non-result aggregate fields equal. Immutable result flags/damage match; result scratch differs and `result_records: false` is retained. See `RUNTIME_SUMMARY.json`. This is a different-binary, observed-outcome comparison, not general RNG/all-RAM equivalence or Android device validation. Detailed inputs, state and individual hashes remain private. No additional runtime was requested.

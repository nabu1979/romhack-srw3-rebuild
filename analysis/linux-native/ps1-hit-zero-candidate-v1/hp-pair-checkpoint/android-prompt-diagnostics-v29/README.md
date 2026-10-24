# Android prompt observation v29

Observation-only successor to v28. This is diagnostic instrumentation, not a skip fix or new permission to accept a prompt. v28 Binding decision code is byte-identical after removal of the diagnostic helper block and its three call sites. Native Input remains v26; Machine remains v28. Existing source, input, prefix, menu, return, lock and cancellation guards are unchanged.

When `PSX_SRW_NATIVE_SKIP_AUDIT=1`, Binding retains one fixed-size, pre-admission VM-dispatch observation. On a rising Square-held edge seen by the existing player52/enemy51 callback it emits one `[srw-prompt-observation]` line containing that dispatch and current values. No per-frame logging, instruction payload, or RAM dump is added. The snapshot is never read by admission logic. Audit disabled leaves the snapshot inert. Diagnostic state adds fields to Binding: rebuild all Binding-header consumers against the same header, not only this cpp.

## Fields and interpretation

- `dispatch` is sampled immediately before the existing await-next-prompt provenance gate. `current` is sampled at the callback. Occurrence/epoch/root identify stale or changed observations.
- `forwarded` records the existing provenance-gate decision (or its current recomputation), **not** successful prompt admission. `full/live/current/active` distinguish overall proof and effective return-stack provenance.
- `phase/profile/exit`, actual PC/op/sub/target/depth, bounded stack prefix 0..5, menu ID, menu10/menu11 closed state and global busy flag identify prompt conditions.
- `kind=notbattleprompt` means the observed address is neither of the two currently supported battle-prompt addresses; it does not establish what screen the user saw. `known_prompt_address` alone is not admission.
- `player_fail` and `enemy_fail` independently mirror the current Input predicates. Bits indicate failed conditions: 0 operand, 1 opcode, 2 subopcode, 3 dispatcher target, 4 exact depth, 5 exact return slot, 6 pinned prompt-script/table fields, 7 menu ID, 8 selected menu closed flag, 9 global busy flag, 10 valid bounded memory reads. Masks describe existing guards; they do not authorize alternatives.
- Callback `current.target` is retained VM call target, not the native callback's transient V0. The dispatch identity is the primary reference.
- `accepted/phase/locked/armed/token` reflect the actual existing decision. Release eligibility remains separately enforced. A recognized later prompt unlocks before release sampling, so phase8 staying unchanged is not explained by release shortage alone.

The phone report confirms attempts both in weapon selection and at the battle-start confirmation screen. Existing v6 log cannot assign each rejected line to one screen. No user-error explanation, alternative caller authorization, or actual root cause is claimed here.

## Minimal validation

Run `bash run_focused.sh NEW_OUTPUT_DIRECTORY` with existing C++ compiler. Repository dependencies only: v26 Input, v28 Machine, v8 receipt, checkpoint SHA helper, native route notification header. No game input is needed. Production guard inverse-removal equality with v28 was checked.

Focused O2 with warnings-as-errors: 245 assertions passed. Tests distinguish valid prompt forwarded/rearmed, nonprompt Square, menu mismatch, and provenance nonforwarding; all four player/enemy transition pairs retain completion through nonprompt Square then accept only a later valid prompt with release/press. Diagnostic code leaves guest memory, authorization state and counters unchanged; repeat polling emits no second edge line. Audit-off storage remains inert.

First test compile failed because the harness attempted copying the noncopyable Adapter and mixed different auto declaration types; the harness was corrected, production guards were not. The failed directory is retained privately. No local gameplay, APK rebuild or phone success is asserted by this checkpoint. Subsequent local reproduction uses this diagnostic separately from v28 baseline/render investigation.

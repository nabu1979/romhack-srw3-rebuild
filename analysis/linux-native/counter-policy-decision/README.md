# SFC counter policy: decision evidence

Date: 2026-10-18. Scope: new bounded static reads of the privately held original SFC ROM; no game/CPU/emulator execution, ROM/save mutation, runtime hook, or GitHub write.

### 2026-10-18 反撃選択の明示例外（本人 message1792322477.214209 / 1792322520.736709）

本人は反撃方式について「ここはPS1のままにしよう」と決定した。**戦闘ごとのPS1手動選択を維持し、SFCの全体4方針へ置換しない。** SFC方式とPS1方式の切替案は採用されていない。能力・成長・射程・消費・戦闘計算等のSFC準拠は引き続き適用する。

本人は理由を「実装が難しいし、指摘してくれた通り検証の範囲が広くなる」と述べた。これは実装・検証負担を踏まえた本人の判断であり、SFC方式が技術的に不可能という結論ではない。選択方式に明示例外があるため、原SFC版と難易度が完全に同一になるとは保証しない。仕様上の保留は解除するが、個々の接続・検証が完成したという意味ではない。

## Confirmed menu labels and behavior

The menu text 003C (CPU 03C3DD, file 01C3DD) contains these four rows in this order. They were visually read from a private, bounded original-font reconstruction; no font, source text bytes, full text table, or image is included here.

| Choice/global low two bits | Actual menu label | Allied status policy | Verified branch behavior |
|---|---|---|---|
| 0 | 必ず反撃せよ! | 00 | Proceed to weapon AI. This label does not prove that an unusable counter weapon is created or that the defense fallback can never occur. |
| 1 | 積極的にいけ! | 40 | Enter automatic defense/evasion choice when core predicted damage >= current HP; otherwise proceed to weapon AI. |
| 2 | 無理はするな! | 80 | Enter automatic defense/evasion choice when current HP <= floor(maximum HP / 2); otherwise proceed to weapon AI. |
| 3 | 必ず回避か防御せよ! | C0 | Enter automatic defense/evasion choice unconditionally. |

These are actual text labels, distinct from the analytical behavior descriptions in the last column. The label text is not an exact specification of every numerical boundary or weapon fallback.

The automatic choice enters evasion if ceil(core predicted damage / 2) >= current HP. Otherwise it enters evasion when raw intuition >= 5 * raw armor, and defense otherwise. Selected defense halves working damage with floor; selected evasion halves the working hit value. These are source-specific rules, not an instruction to infer the same command from PS1 UI state.

## Data flow

- CPU 01C55C/01C56C: queue menu marker text 003F + ($1004 & 3). Marker texts 003F..0042 occupy the same four rows.
- CPU 01C589: the selected choice $0E3C selects explanation text 0045 + choice; texts 0045..0048 support the four meanings.
- Main script file 0065AC..0065DD: opcode32 sub16 displays text003C; choice handling reaches opcode33 sub0B, whose pointer is CPU01DA09 -> 01DD15. No per-battle PS1 selection is used in this path.
- CPU 01DD15..01DD47: replace $1004 low2 with selected $0E3C, convert low2 into bits C0, and write occupied allied slots ($1586,Y != 0, Y=0,2,...,0x26), preserving other $1386,Y bits.
- CPU 00A56C..00A576: actor initialization reads word $1003, shifts twice, masks C0, and stores $1386,X. Since $1004 is the high byte of that word, this is the same global low2 policy.
- CPU 009BAB..009BB1: battle preparation copies the relevant status bits into packed defender state. The policy dispatch at 02D666 reads them as N/V via the word at $0ED5.

Initialization evidence: CPU 01B814..01B84F clears the scenario/state region and assigns $B831 to $1004. Thus this initializer selects choice 1, 積極的にいけ!, corresponding to status policy 40. The startup path is connected statically: reset CPU008038 calls 0085C6; CPU0085C8 puts E033 in the script pointer $92. A bounded decode using operand counts from the original script dispatch table gives the commands at file6033,6034,6036,6039,603B; the last is opcode22, which enters 01B814. The prior commands are synchronous initialization and do not branch to another script. Thus choice1 is the startup default. A fresh-game UI session was not executed, and a resumed save may carry another setting.

## User decision, not an automatic implementation choice

Recommended question: Which control scheme should the port implement while retaining the existing presentation?

1. SFC-faithful automatic response: expose the four global settings above and implement the SFC automatic decision and weapon-selection/fallback behavior. Use the SFC initialized policy (choice 1) for new games if that startup contract is adopted. The PS1 per-battle manual choice would no longer determine the action; how its screen should be presented also needs the user's decision.
2. Existing PS1 per-battle manual response: retain manual attack/defend/evade selection and apply the verified SFC numerical rules to the selected action. This is an explicitly requested hybrid, not a claim of complete SFC behavior. Availability, selected-weapon legality, command precedence, and any effect on AI still need an explicit contract.
3. Selectable modes: offer both as separate modes, with a chosen default and saved setting. This adds UI, persistence, and test scope and must not be silently introduced as the compromise.

Given the user's existing UI plus SFC-gameplay request, option 1 is the closer gameplay interpretation, but the control-scheme conflict makes user choice necessary. Do not delete manual control, retain it as an exception, or introduce dual modes without that choice. Safe preparatory work is to type and test the four SFC policies independently; do not connect a policy to live results yet.

## Provenance and limits

Input: 1,572,864 bytes; SHA-256 1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34. The hash is SHA-256, not SHA-1.

Source reports, read only:
- https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/counter-ai/REPORT_ja.md (blob e831cad3c48ca90f269108ef4466d1e0e182e6b7): numeric policy and defense/evasion branches; explicitly did not establish all UI names.
- https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/name-mapping/REPORT_ja.md (blob 71e73c041c0aa777c1a7dd301a98f9fdf6308983): text resolver and bounded private-font methodology. No old executable or observer was run.

`evidence.json` records selected source-span hashes, labels, default value, and zero execution/write counters. This is static evidence, not a new independent emulator validation or live PS1-policy binding. Actual menu row font decoding was inspected privately; exact runtime glyph-bank/pointer control was not newly proven. No ROM bytes, original font bitmap, full asset table, or copied game code are published.

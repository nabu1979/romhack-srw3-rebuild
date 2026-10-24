# v11 — 元計算receiptによる正・非致死防御の共通表示

v10の正pair consumerに、原計算で反撃を実行しないFC actionの単側数字/HP表示を追加。個別actor/unit/weapon/slot許可表を増やさず、元publication・有効primary slot・正の非致死damage・recipient/alias・所有receiptを共有する。原ゲーム計算・結果・HP・RNGは変更しない。

## 実装境界

- pairはv10どおりflags各2/3/6/7、両正・非致死。有効武器slotを両側解決。
- guardはcounter action FC、primary flags exact22/23/26/27、counter flags/damage=0、0<primary damage<victim HP。FCは非実行actionとして証明し、weapon resolverには渡さない。
- 原89/04の94928..9493CはFB/FC/FDを9510C攻撃計算から除外し、94700/9470Cがdamage/scratchを初期化する。94590/94598→945C4/945CCでFC反応は `(flags & FFCF) | 20`。bit0・critical4は元数字を描く際に再計算しない。
- entry/表示中/復元中の同owner/epoch/token/計算receiptとimmutable入力照合、表示pool/metadata復元後の元commitは維持。旧zero/lethalの許可範囲は変更なし。miss・zero・lethal・特殊・未知missionの一般対応ではない。

## 最小確認

focused O2 21チェックでpair保持・guard4flag集合・zero/lethal/miss/special・counter非zero・FD・active action変異を確認。全旧suiteや全modeを再実行していない。

実ゲームで元135の数字とHPゲージ、pool2560/metadata復元、元commit1を確認。正しい通常controlsで再実行した試行では原damageとHP差・非実行counterのHP/EN/ammo保全、MAP帰還と通常方向入力、exit0まで確認。最初の試行は表示/commit後にlauncher要求のschemaを誤り、最終snapshot前に終了した。これを成功全体に含めず、runtime exit0とharness失敗を分離保持。

新しい通常○対照は追加していない。renderer/原commit不変更と既存guard対照を再利用した最小代表確認で、全guard outcomeの実ゲーム網羅ではない。音・実機未確認は保持。

- [集約runtime](RUNTIME_SUMMARY.json)
- [build](BUILD_SUMMARY.json) / [host](HOST_TEST_SUMMARY.json)
- [元共通receipt/slot実装](../ordinary-pair-v10/README.md)
- [残カテゴリ/完成条件](../COMPLETION_PLAN.md)

## 復元

`build_candidate.py` は検証済みv10 owned-context buildのBinding/Machine/sourceと同一headerを再利用し、bridgeだけ隔離再buildする。private baseline/生成source/元媒体は別途復元が必要。元binaryと入力を保持し、新しい出力先だけへ書く。`run_tests.sh private/<fresh-directory>` はprivate RAM fixtureを使うhost限定検証。本人用packageは作らない。

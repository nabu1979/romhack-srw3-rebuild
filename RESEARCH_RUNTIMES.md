# Android／PortMaster研究

現在の完成品は[8 MiB CHD v1.2](README.md)です。ここは別runtimeの研究結果・再現入口です。APK／PortMasterの追加開発・再配布は停止しています。過去資料の次工程は現在の作業指示ではありません。

## 到達点と残る制約

- Linux x86-64：固定psxrecompとheadless software GPUでタイトル、第1話操作、通常戦闘・MAP復帰、中断保存とcold Continueを確認。未変換RAM/segment aliasのinterpreter fallbackは残ります。[初期実測](analysis/linux-native/X86_RECOMPILE_20261018.md)。
- Android：本人端末のv2で起動と初期skipを確認。その後の□受付不能・FPS低下・ぼやけを受け、v4で戻る／⋮メニューとnearest整数表示を追加。v6は自軍撤退callbackの深さ誤認を修正し、端末ログで3回のskip完了を確認。v7は武器menu背景、v8は移動後攻撃の確認callerを修正しました。[全体](public/android-baseline/README.md)／[v6](public/android-baseline/SKIP_FIX_V6.md)／[v8](public/android-baseline/MOVED_ATTACK_V8.md)。
- v8は同入力の通常○／新版□で結果・資源・MAP復帰・操作・正常終了を限定確認し、署名APK生成・構成を検証しました。Android端末でのv8と音声安定性は未確認です。以後の本筋はCHDへ移りました。
- PortMaster v25：依存5libと初回設定を同梱した本人用ZIP。起動は`SRW3 Skip v25.sh`、本人所有CHDは別途配置し、利用者のコンパイラは不要。28,240,923 bytes。[配布・使い方](analysis/linux-native/checkpoints/portmaster-v25-20261024/README.md)。
- v4試用ZIPの起動は`SRW3 Native Trial.sh`。v17は内部成果の固定保存で、依存同梱インストーラーではありません。旧版の手順・manifestを混用しません。

## PortMaster v25の確認範囲

| 項目 | 確認できたこと | 境界・未確認 |
|---|---|---|
| □省略・MAP結果 | 正/critical、miss、命中0、非反撃/防御、致死・撤退、primary致死時のcounter HP-impact抑止を元計算receiptへ接続。v18–25の限定特殊/link/回復追加も統合 | 半減には実対照。追加link/回復等はsource/host確認までで実入力未取得。未対応分類は元routeへ戻すため全戦闘対応ではない |
| 最終source是正 | 装備list位置と実スロットを分離し、一意のencoded slotを解決。通常positive pairのx86実回帰で元HP結果・復元・commit・MAP操作を確認 | 重複/未解釈条件付きslotは安全側拒否。元計算・結果を変更しない |
| 最終ARM・連続/保存 | 同processで撤退を含む2戦、2commit/1completed→通常中断保存→カードだけの別process Continue→MAP/cursor/menu/取消、両exit0 | QEMU上の代表。永続値一致、退役HP0機ammo再構成1件のraw差は保持。全RAM/RNG・全campaign互換の保証ではない |
| PortMaster配布 | version専用launcher/初回設定・5依存lib・OSS OpenBIOS/notice同梱、旧保存非上書き。no-listener owner版と全44file/CRC/Drive全byte一致 | 実機の速度・音・controller・全CFW互換は未確認。配布owner版は診断版からmainの2callだけを除去、戦闘回帰とowner起動確認は別証拠 |

最終ソースは[skip-final-v25](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/skip-final-v25/README.md)、ARM証拠は[連続・保存/Continue](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/post-v25-arm-regression/README.md)と[build/owner監査](analysis/linux-native/checkpoints/arm64-skip-final-v25-20261024/preparation/README.md)。入力時刻による元結果差、後選択比較、表示scratch/点滅位相の差は既存詳細記録に保持しています。この表は既存host版の検証範囲です。新CHD単体版の実動確認とは分けます。


## 読む順序・復元の入口

| 調べたいこと | 入口 |
|---|---|
| 旧v17と先行版のソース・実ゲーム証拠・制約 | [v17 ARM確認](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/post-v17-arm-regression/README.md) ／ [v17連続・保存/cold回帰](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/post-v17-regression/README.md) ／ [v17 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/primary-lethal-impact-v17/README.md) ／ [v16 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-counterlethal-v16/README.md) ／ [v15 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/generic-continuation-v15/README.md) ／ [v14 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-zero-v14/README.md) ／ [v13 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-outcome-v13/README.md) ／ [v11 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-guard-v11/README.md) ／ [v10 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/ordinary-pair-v10/README.md) ／ [v9証拠](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/positive-pair-v9/README.md) ／ [v8証拠](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/lethal-defense-v8/README.md) ／ [fresh build復元](analysis/linux-native/checkpoints/resume-20261023/build/README.md) |
| 命中0候補全体・原計算と表示の境界 | [候補索引](analysis/linux-native/ps1-hit-zero-candidate-v1/README.md) |
| ARM64の固定工具・全TU build・QEMU・package再現 | [ARM準備・検証README](analysis/linux-native/checkpoints/arm64-v4-20261021/preparation/README.md) |
| 復元に使う保存済みチェックポイント | [v8保存manifest](analysis/linux-native/checkpoints/v8-fallback-20261020/manifest.json) ／ [復元・build検証](analysis/linux-native/checkpoints/build-resumption-20261020/REPORT.md) |
| 自作コード回帰 | [Machine連続回帰](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/b9-continuation-v4/MACHINE_CHAIN_REGRESSION_20261023.json) ／ [Binding復元回帰](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/b9-continuation-v4/BINDING_RECOVERY_20261023.json) |
| UI改善・SFC比較・不採用理由 | [研究結果の索引](RESEARCH_RESULTS.md) |

復元には本人所有の入力媒体と承認済み非公開バックアップが必要です。repoだけでゲームを生成できるとはしていません。古いbackupの実行ファイル・PSTを最新候補のものと取り違えず、manifest/hashと対象versionを照合します。元入力・既存save・旧候補を保持し、新しいbuildと試験は隔離します。

旧v4試用ZIPの起動スクリプトは **`SRW3 Native Trial.sh`**。`srw3/` と同じ階層に展開する試用手順はZIP内の説明を参照してください。初回設定用scriptの直接起動を通常の起動手順とはしません。新しい固定v17は内部成果の版固定保存であり、依存ライブラリを同梱した単独インストーラーではありません。




これらは本人専用の私的試作です。公開リリース・PortMaster公式収録・新規の第三者利用許諾は対象外。既存第三者ソフトのライセンス・権利表示を保全します。配布物の所在は[配布索引](DISTRIBUTION_STATUS.md)を参照してください。

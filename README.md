# SRW3 — Androidネイティブ調整版（開発中）

PS1単品版『第3次スーパーロボット大戦』（SLPS-02530）の内容・既存UI改善を引き継ぎ、**Android APK＋別途UI統合CHD＋外付けゲームパッドで遊べるネイティブ版**を作る非公開プロジェクトです。Linux x86-64とQEMUでの検証は中間段階であり、携帯実機の動作保証ではありません。

## 目的と完成条件

現在の優先目標は、**□単押しで当該戦闘のアニメーションを省略し、正しい結果でMAPへ戻って次の操作・戦闘・保存を続けられること**です。表示を隠した長い待機だけを完成とはしません。元ゲームの計算、資源消費、報酬、結果確定を省略処理が変更・二重適用しないことを確認します。

- 以後の開発基盤はAndroid（arm64-v8a）。APKにゲーム媒体を同梱せず、本人所有の対応UI統合CHDを選択・照合して利用する。外付けゲームパッドを対象とし、画面タッチ操作は今回含めない。
- 固定PortMaster v25は変更せず保持し、最終完了時にPortMaster化を再検討する。利用者側の開発環境構築は不要とする。
- PS1のシナリオ・会話と戦闘ごとの手動反撃選択を維持する。
- SFC戦闘・育成仕様、武器改造除外等の元要件は取消していない。ただし、その実装再開は現在の優先作業ではない。戦闘スキップ後にデータ対応調査と本人の判断へ進む。

要件正本：[Linuxネイティブ移植計画](requirements/LINUX_NATIVE_PORT.md) ／ [戦闘・育成の範囲](analysis/sfc-ps1-rules/integration/COMBAT_PORT_SCOPE.md) ／ [仕様採否原則](requirements/RECONSTRUCTION_PRINCIPLES.md)

## 現在地（2026-10-24）

**固定PortMaster v25を保存した後、本人の追加指示によりAndroid版の実装へ再開しました。** [Androidの構成・実装状況](public/android-baseline/README.md)。署名APK生成・ABI/構造検証済みですが、本人端末でCHD取込後の起動終了が報告されました。限定v2修正を生成し、[起動修正と未確認事項](public/android-baseline/LAUNCH_FIX_V2.md)に記録しています。v2は本人からAndroidで「動作した」と報告を受けました。本人は戦闘省略の初期動作も確認しましたが、途中で□受付不能・フレーム低下・ぼやけを報告しています。[v3の限定修正と未解決事項](public/android-baseline/REARM_PIXELS_V3.md)を参照。保存・長時間安定性の確認完了ではありません。既存v25の確認範囲は下表に保持します。 全戦闘・全campaign・SFC移植を含む案件全体の完成、または携帯実機の動作保証という意味ではありません。

配布物：`agent-work / SRW3_PortMaster_skip_v25_20261024.zip`（28,240,923 bytes）。起動は **`SRW3 Skip v25.sh`**、同階層の `srw3-skip-v25/` にruntime・必要ライブラリ・初回設定を同梱します。利用者側のコンパイラは不要。対応する本人所有CHDは別途配置する形式で、ROM/CHD・retail BIOS・セーブは同梱しません。旧v17/v4と旧保存は保持しています。[配布記録と使い方](analysis/linux-native/checkpoints/portmaster-v25-20261024/README.md)

| 項目 | 確認できたこと | 境界・未確認 |
|---|---|---|
| □省略・MAP結果 | 正/critical、miss、命中0、非反撃/防御、致死・撤退、primary致死時のcounter HP-impact抑止を元計算receiptへ接続。v18–25の限定特殊/link/回復追加も統合 | 半減には実対照。追加link/回復等はsource/host確認までで実入力未取得。未対応分類は元routeへ戻すため全戦闘対応ではない |
| 最終source是正 | 装備list位置と実スロットを分離し、一意のencoded slotを解決。通常positive pairのx86実回帰で元HP結果・復元・commit・MAP操作を確認 | 重複/未解釈条件付きslotは安全側拒否。元計算・結果を変更しない |
| 最終ARM・連続/保存 | 同processで撤退を含む2戦、2commit/1completed→通常中断保存→カードだけの別process Continue→MAP/cursor/menu/取消、両exit0 | QEMU上の代表。永続値一致、退役HP0機ammo再構成1件のraw差は保持。全RAM/RNG・全campaign互換の保証ではない |
| PortMaster配布 | version専用launcher/初回設定・5依存lib・OSS OpenBIOS/notice同梱、旧保存非上書き。no-listener owner版と全44file/CRC/Drive全byte一致 | 実機の速度・音・controller・全CFW互換は未確認。配布owner版は診断版からmainの2callだけを除去、戦闘回帰とowner起動確認は別証拠 |

最終ソースは[skip-final-v25](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/skip-final-v25/README.md)、ARM証拠は[連続・保存/Continue](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/post-v25-arm-regression/README.md)と[build/owner監査](analysis/linux-native/checkpoints/arm64-skip-final-v25-20261024/preparation/README.md)。入力時刻による元結果差、後選択比較、表示scratch/点滅位相の差は既存詳細記録に保持しています。音は後回し、本人へ検証は依頼しません。

## 現在の作業範囲・停止条件

PortMaster v25の配布保存は完了済み。そのコードを保ったAndroid APKを生成済みです。CHD取込・外付け入力・保存経路を実装し、パッケージ検証を完了しましたがAndroid実動は未確認です。保存後は停止します。③全人物/機体/武器・全MAP敵の対応調査、残る特殊/link範囲、SFC仕様移植へは自動再開しません。元要件は取消していません。[完了計画と未確認範囲](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/COMPLETION_PLAN.md)を再開時の入口とします。

**APK化・必要最小限の確認・保存を完了し、停止しました。** スキップ後の改修は本人が検討中であり、次工程・SFC改修・データ棚卸し・PortMaster再調整へ進みません。

全campaign/全CFG/全端末の事前証明を新たな完成条件には追加せず、未対応時の元長アニメfallbackも全skip対応とは数えません。

## 読む順序・復元の入口

| 調べたいこと | 入口 |
|---|---|
| 旧v17と先行版のソース・実ゲーム証拠・制約 | [v17 ARM確認](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/post-v17-arm-regression/README.md) ／ [v17連続・保存/cold回帰](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/post-v17-regression/README.md) ／ [v17 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/primary-lethal-impact-v17/README.md) ／ [v16 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-counterlethal-v16/README.md) ／ [v15 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/generic-continuation-v15/README.md) ／ [v14 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-zero-v14/README.md) ／ [v13 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-outcome-v13/README.md) ／ [v11 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-guard-v11/README.md) ／ [v10 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/ordinary-pair-v10/README.md) ／ [v9証拠](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/positive-pair-v9/README.md) ／ [v8証拠](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/lethal-defense-v8/README.md) ／ [fresh build復元](analysis/linux-native/checkpoints/resume-20261023/build/README.md) |
| 命中0候補全体・原計算と表示の境界 | [候補索引](analysis/linux-native/ps1-hit-zero-candidate-v1/README.md) |
| ARM64の固定工具・全TU build・QEMU・package再現 | [ARM準備・検証README](analysis/linux-native/checkpoints/arm64-v4-20261021/preparation/README.md) |
| 復元に使う保存済みチェックポイント | [v8保存manifest](analysis/linux-native/checkpoints/v8-fallback-20261020/manifest.json) ／ [復元・build検証](analysis/linux-native/checkpoints/build-resumption-20261020/REPORT.md) |
| 今回の自作コード回帰 | [Machine連続回帰](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/b9-continuation-v4/MACHINE_CHAIN_REGRESSION_20261023.json) ／ [Binding復元回帰](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/b9-continuation-v4/BINDING_RECOVERY_20261023.json) |
| UI改善・SFC比較・過去の停止／再開経緯 | [旧README全文と詳細資料への索引](README_HISTORY_20261023.md) |

復元には本人所有の入力媒体と承認済み非公開バックアップが必要です。repoだけでゲームを生成できるとはしていません。古いbackupの実行ファイル・PSTを最新候補のものと取り違えず、manifest/hashと対象versionを照合します。元入力・既存save・旧候補を保持し、新しいbuildと試験は隔離します。

旧v4試用ZIPの起動スクリプトは **`SRW3 Native Trial.sh`**。`srw3/` と同じ階層に展開する試用手順はZIP内の説明を参照してください。初回設定用scriptの直接起動を通常の起動手順とはしません。新しい固定v17は内部成果の版固定保存であり、依存ライブラリを同梱した単独インストーラーではありません。

## 保存・運用上の境界

- repoは非公開。自作ソース・解析・集約検証結果・照合hashを保存する。ROM/CHD/BIN、BIOS、PST、カード、raw RAM、抽出素材、ゲーム由来生成C、private binary/ZIPは含めない。
- 新ソフト導入・権限変更・実機接続等は既存承認範囲を確認して扱う。Android SDK/NDKの規約同意・専用環境への取得は本人承認済み。固定PortMasterのコード・実行条件は変更しない。
- 過去の停止／再開指示は履歴資料として保持する。現作業は本人の2026-10-23の再開・整理・小まめな保存指示に従う。過去の「未確認」と後日の検証結果を混同しない。

# SRW3 — 本人用 Linux / PortMaster 調整版

PS1単品版『第3次スーパーロボット大戦』（SLPS-02530）の内容・既存UI改善を引き継ぎ、**本人がARM64携帯機で遊べるネイティブ版**を作る非公開プロジェクトです。Linux x86-64とQEMUでの検証は中間段階であり、携帯実機の動作保証ではありません。

## 目的と完成条件

現在の優先目標は、**□単押しで当該戦闘のアニメーションを省略し、正しい結果でMAPへ戻って次の操作・戦闘・保存を続けられること**です。表示を隠した長い待機だけを完成とはしません。元ゲームの計算、資源消費、報酬、結果確定を省略処理が変更・二重適用しないことを確認します。

- 本人用PortMaster形式で起動でき、利用者側の開発環境構築を不要にする。全機種・全CFWの事前保証や公式収録は対象外。
- PS1のシナリオ・会話と戦闘ごとの手動反撃選択を維持する。
- SFC戦闘・育成仕様、武器改造除外等の元要件は取消していない。ただし、その実装再開は現在の優先作業ではない。戦闘スキップ後にデータ対応調査と本人の判断へ進む。

要件正本：[Linuxネイティブ移植計画](requirements/LINUX_NATIVE_PORT.md) ／ [戦闘・育成の範囲](analysis/sfc-ps1-rules/integration/COMBAT_PORT_SCOPE.md) ／ [仕様採否原則](requirements/RECONSTRUCTION_PRINCIPLES.md)

## 現在地（2026-10-24）

**戦闘スキップは限定ケースの実装・検証済み。全戦闘対応・実機検証・案件全体の完成ではありません。** 最新作業候補は `numeric-counterlethal-v16` です。評価済み旧版を保持し、未対応は元アニメーションへ戻す安全側の分岐を維持しています。

| 項目 | 確認できたこと | 境界・残り |
|---|---|---|
| □省略・MAP表示 | 通常攻撃＋反撃、先制撃墜、非致死防御の固定ケース。限定pairの命中0/1＋正反撃、描画崩れ修正、表示用pool/metadata復元 | v8で既知2victimの致死防御と実撤退receiptを追加検証。全武器・全致死防御ではなく、未対応分は元アニメへ戻る |
| 次戦・撤退台詞 | x86 v4の観測した敵phaseで元commit11回、GM/Getter撤退後の次□、次player MAPの通常操作 | completed監査は10。全phaseの○対照・全campaign・同epoch第二exact-zeroは未確認 |
| 保存・再開（v4の既存証拠） | x86/ARMでゲーム内中断保存→別processのcold Continue、MAP操作 | 番号付き通常保存ではない。撤退機ammo等の原保存仕様に整合する差は記録を保持 |
| ARM64試用版（v4旧成果） | 全TU新規build、QEMUでHP10/11の○/□比較、中断保存/Continue。本人用ZIPを既存Driveへ保存済み | 携帯実機の起動・操作・性能・音は未確認。QEMU成功を実機成功としない |
| 今回の再開 | v8で既知GM/Hayatoの致死防御を実撤退receiptと照合し数字・空HPゲージ→復元→元commit。GMはMAP操作、Hayatoは次□と第2commit。同一v8の2組○/□で11actor・資源・元flags/damage一致 | 固定2victim/武器。表示scratch差のresult_records=falseを保持。全mission認証・第2commit後の次prompt受付・全RAM/RNG一致は未証明 |

v10で個別weapon許可表に依存しない通常positive pairを共通の元計算receiptへ接続。別slotの両側critical数字・HP表示→復元→元commit→MAP操作を確認。通常対照は元outcomeが異なり、各runの元damage/最終HP対応と資源等の一致を分けて記録。raw差と過去の後選択比較の限界を保持しています。

v11は同じ元計算receiptへ正・非致死防御を共通化。個別武器表なしで数字・HP、復元・元commit・MAP操作を代表確認。v12でFB/FDの正非致死を原action別に実装し、v13でmiss-onlyの省略→元commit→MAP操作まで確認。v14で共通命中0を追加し、正primary→counter命中0の原hit-root・元SE要求・復元・commit・MAP操作を確認。v15で固定caller/pilot列挙を元B9 callbackの有限ABI認証へ替え、原後続完了receiptから単側致死を共通表示。代表撤退台詞→数字/HP0→復元→元commit→MAP操作を確認。v16で反撃側致死を共通化し、元○との同入力対照で原結果/HP/資源一致、復元・commit・MAP操作を確認（異版対照、表示scratch差を保持）。primary致死時のcounter抑止・特殊・外部mission全体の入口/CFG等は残っています。

一般的な○/□同等性、全RAM/RNG不変は未証明です。入力時刻で元結果が分かれた試行、後選択の同結果比較、点滅位相のraw actor差等を隠さず詳細に残しています。音は本人指定で後回し。完成前の新しい本人用packageは作成・更新せず、実機試験を本人へ依頼しない。内部binaryと検証・checkpoint保存は継続する。missの長時間探索とSFC戦闘式移植は再開しません。

## 次に進める作業

1. 通常positive pair・防御・非実行action・missを共通元計算receiptへ接続した。命中0は共通化しcounter-zero代表を確認した。次は[カテゴリ別計画](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/COMPLETION_PLAN.md)の致死/特殊/後続範囲を閉じる。固定個体の追加を完成率にしない。詳細private入力payloadは再提出しない。
2. 限定致死防御の成功を無根拠に一般化せず、表示分類と撤退後続認証の未対応範囲を列挙し、source根拠のある契約へ広げる。新条件は元計算とsource根拠に沿って検証し、flagsや結果を成功させるために書き換えない。
3. 未対応分と[採用前の証拠一覧](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/ADOPTION_EVIDENCE_MATRIX.json)を順に閉じる。実ゲーム第二zero・携帯実機等は証拠が得られるまで未確認のままにする。
4. 残機能実装→必要最低限の代表/重要境界確認→保存を基本とし、検証数を目的化しない。同一試験の全mode反復や毎段階の独立監査を必須にしない。意味ある作業区切りごとに、ソース・結果・残課題・次手を保存し、最新mainとの競合確認とcommit本文読戻しを行う。途中報告やcheckpoint保存だけで作業を完了扱いしない。

## 読む順序・復元の入口

| 調べたいこと | 入口 |
|---|---|
| 最新候補のソース・実ゲーム証拠・制約 | [v16 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-counterlethal-v16/README.md) ／ [v15 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/generic-continuation-v15/README.md) ／ [v14 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-zero-v14/README.md) ／ [v13 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-outcome-v13/README.md) ／ [v11 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-guard-v11/README.md) ／ [v10 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/ordinary-pair-v10/README.md) ／ [v9証拠](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/positive-pair-v9/README.md) ／ [v8証拠](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/lethal-defense-v8/README.md) ／ [fresh build復元](analysis/linux-native/checkpoints/resume-20261023/build/README.md) |
| 命中0候補全体・原計算と表示の境界 | [候補索引](analysis/linux-native/ps1-hit-zero-candidate-v1/README.md) |
| ARM64の固定工具・全TU build・QEMU・package再現 | [ARM準備・検証README](analysis/linux-native/checkpoints/arm64-v4-20261021/preparation/README.md) |
| 復元に使う保存済みチェックポイント | [v8保存manifest](analysis/linux-native/checkpoints/v8-fallback-20261020/manifest.json) ／ [復元・build検証](analysis/linux-native/checkpoints/build-resumption-20261020/REPORT.md) |
| 今回の自作コード回帰 | [Machine連続回帰](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/b9-continuation-v4/MACHINE_CHAIN_REGRESSION_20261023.json) ／ [Binding復元回帰](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/b9-continuation-v4/BINDING_RECOVERY_20261023.json) |
| UI改善・SFC比較・過去の停止／再開経緯 | [旧README全文と詳細資料への索引](README_HISTORY_20261023.md) |

復元には本人所有の入力媒体と承認済み非公開バックアップが必要です。repoだけでゲームを生成できるとはしていません。古いbackupの実行ファイル・PSTを最新候補のものと取り違えず、manifest/hashと対象versionを照合します。元入力・既存save・旧候補を保持し、新しいbuildと試験は隔離します。

本人用ZIPの起動スクリプトは **`SRW3 Native Trial.sh`**。`srw3/` と同じ階層に展開する試用手順はZIP内の説明を参照してください。初回設定用scriptの直接起動を通常の起動手順とはしません。

## 保存・運用上の境界

- repoは非公開。自作ソース・解析・集約検証結果・照合hashを保存する。ROM/CHD/BIN、BIOS、PST、カード、raw RAM、抽出素材、ゲーム由来生成C、private binary/ZIPは含めない。
- 新ソフト導入・権限変更・実機接続等は既存承認範囲を確認して扱う。今回の整理はコードや実行条件を変更しない。
- 過去の停止／再開指示は履歴資料として保持する。現作業は本人の2026-10-23の再開・整理・小まめな保存指示に従う。過去の「未確認」と後日の検証結果を混同しない。

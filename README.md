# SRW3 — 本人用 Linux / PortMaster 調整版

PS1単品版『第3次スーパーロボット大戦』（SLPS-02530）の内容・既存UI改善を引き継ぎ、**本人がARM64携帯機で遊べるネイティブ版**を作る非公開プロジェクトです。Linux x86-64とQEMUでの検証は中間段階であり、携帯実機の動作保証ではありません。

## 目的と完成条件

現在の優先目標は、**□単押しで当該戦闘のアニメーションを省略し、正しい結果でMAPへ戻って次の操作・戦闘・保存を続けられること**です。表示を隠した長い待機だけを完成とはしません。元ゲームの計算、資源消費、報酬、結果確定を省略処理が変更・二重適用しないことを確認します。

- 本人用PortMaster形式で起動でき、利用者側の開発環境構築を不要にする。全機種・全CFWの事前保証や公式収録は対象外。
- PS1のシナリオ・会話と戦闘ごとの手動反撃選択を維持する。
- SFC戦闘・育成仕様、武器改造除外等の元要件は取消していない。ただし、その実装再開は現在の優先作業ではない。戦闘スキップ後にデータ対応調査と本人の判断へ進む。

要件正本：[Linuxネイティブ移植計画](requirements/LINUX_NATIVE_PORT.md) ／ [戦闘・育成の範囲](analysis/sfc-ps1-rules/integration/COMBAT_PORT_SCOPE.md) ／ [仕様採否原則](requirements/RECONSTRUCTION_PRINCIPLES.md)

## 現在地（2026-10-24）

**戦闘スキップは通常の主要結果を共通処理へ接続し、代表動作を確認済み。全戦闘対応・実機検証・案件全体の完成ではありません。** 現在の対応範囲付き固定版は `primary-lethal-impact-v17` です。[版固定成果](analysis/linux-native/checkpoints/arm64-v17-20261024/fixed-artifact/README.md)を既存private Driveへ保存・再取得検証済みです。評価済み旧版を保持し、未対応は元アニメーションへ戻す安全側の分岐を維持しています。

| 項目 | 確認できたこと | 境界・残り |
|---|---|---|
| □省略・MAP結果（v17） | 正/critical、miss、命中0、非反撃/防御、単側致死・反撃致死、primary致死時のcounter HP-impact抑止を共通元計算receiptへ接続。代表表示→pool/metadata復元→原commit→MAP操作 | 特殊/link・未認証recipientは安全側の元route。全weapon/campaign成功ではない。元outcome差・表示scratch差は記録 |
| 連続・撤退（v17） | 同process/reloadなしの2戦、撤退台詞後の次□、2commit/1completed、次player MAPの方向/メニュー操作 | 敵phase途中からの代表継続。旧v4の11commit/10completed証拠は保持するが最新全phase対照ではない |
| 保存・再開（v17） | 新規私的カードに通常UI中断保存→別processの通常cold Continue→MAP方向/メニュー/取消を実行 | 永続値照合：11actor意味的状態・資源一致、撤退HP0機ammo再構成1件でraw差を保持。番号付き通常save・全campaign互換を証明したものではない |
| ARM64（v17） | 全471TU fresh build、ABI/依存監査、QEMUで2戦連続省略→中断保存→別process通常Continue→MAP操作 | 対応範囲付き固定版。実機・速度・音・全戦闘は未確認。旧v4証拠とは別に保存 |

v10で個別weapon許可表に依存しない通常positive pairを共通の元計算receiptへ接続。別slotの両側critical数字・HP表示→復元→元commit→MAP操作を確認。通常対照は元outcomeが異なり、各runの元damage/最終HP対応と資源等の一致を分けて記録。raw差と過去の後選択比較の限界を保持しています。

v11は同じ元計算receiptへ正・非致死防御を共通化。個別武器表なしで数字・HP、復元・元commit・MAP操作を代表確認。v12でFB/FDの正非致死を原action別に実装し、v13でmiss-onlyの省略→元commit→MAP操作まで確認。v14で共通命中0を追加し、正primary→counter命中0の原hit-root・元SE要求・復元・commit・MAP操作を確認。v15で固定caller/pilot列挙を元B9 callbackの有限ABI認証へ替え、原後続完了receiptから単側致死を共通表示。代表撤退台詞→数字/HP0→復元→元commit→MAP操作を確認。v16で反撃側致死を共通化し、元○との同入力対照で原結果/HP/資源一致、復元・commit・MAP操作を確認（異版対照、表示scratch差を保持）。v17でprimary致死時のcounter HP-impact抑止を元commitと同順序で分類し、元counter計算/資源処理は維持。元○対照・HP0表示・復元/commit/MAP操作を確認。特殊/link・未知mission後続は未確認境界として残します。全campaign/全CFGの証明を最低完成条件へ追加せず、最新ARM統合と代表的な連続・保存回帰まで確認しました。

一般的な○/□同等性、全RAM/RNG不変は未証明です。入力時刻で元結果が分かれた試行、後選択の同結果比較、点滅位相のraw actor差等を隠さず詳細に残しています。音は本人指定で後回し。本人の2026-10-24の指示により、現時点の対応範囲付きスキップ版v17を版固定の成果物として保存し、その後に残機能を実装する。本人へ検証は依頼しない。内部binaryと検証・checkpoint保存は継続する。missの長時間探索とSFC戦闘式移植は再開しません。

## 次に進める作業

1. 対応範囲付きスキップ版v17を固定済み。同一ソースのARM64 build、ABI/依存、内部QEMUの必要最小限の代表・連続/保存確認、旧成果を上書きしない版固定/hash manifest付きprivate保存・全byte読戻しまで完了。全戦闘・全project完成とは呼ばず、本人の検証を前提にしない。
2. 固定成果保存後のx86残実装として、[v18の原半減結果表示](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-half-damage-v18/README.md)を追加し、通常対照・復元・元commit・MAP操作を確認した。続く[v19](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-mitigation-v19/README.md)では取消分類と半減zero/致死をsource/host根拠で接続し、既存致死の実回帰を確認した（新組合せのruntimeは未観測）。[v20の直接link resolver](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-recipient-v20/README.md)はoriginal資源ownerとresolved HP受取先を分離してsource/host実装、非link実回帰済み（実link入力は未取得）。[v21](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-recipient-v21/README.md)でhelperのbit4分岐とlink専用の非回復方向guardを追加した（source/host/build、実linkは未観測）。calc/commitが別recipientになる残経路を続ける。無根拠に通常扱いへ混ぜず、機能確定後のARM更新をまとめる。
3. 特殊/link・未認証後続で実際に制約が出た場合は具体的に記録し、全対応としない。一方、全campaign/全CFG/全端末の事前証明を本人の最低完成条件へ追加しない。無表示skipへの仕様変更は採用していない。
4. 残機能実装→必要最低限の代表/重要境界確認→保存を基本とし、検証数を目的化しない。意味ある区切りで最新mainとの競合確認、ソース/集約保存、全本文読戻しを行う。途中報告やcheckpointだけを完成とはしない。

## 読む順序・復元の入口

| 調べたいこと | 入口 |
|---|---|
| 最新固定版のソース・実ゲーム証拠・制約 | [v17 ARM確認](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/post-v17-arm-regression/README.md) ／ [v17連続・保存/cold回帰](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/post-v17-regression/README.md) ／ [v17 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/primary-lethal-impact-v17/README.md) ／ [v16 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-counterlethal-v16/README.md) ／ [v15 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/generic-continuation-v15/README.md) ／ [v14 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-zero-v14/README.md) ／ [v13 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-outcome-v13/README.md) ／ [v11 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/numeric-guard-v11/README.md) ／ [v10 README](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/ordinary-pair-v10/README.md) ／ [v9証拠](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/positive-pair-v9/README.md) ／ [v8証拠](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/lethal-defense-v8/README.md) ／ [fresh build復元](analysis/linux-native/checkpoints/resume-20261023/build/README.md) |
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

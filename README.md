# SRW3 — 8 MiB CHD単体版

PS1単品版『第3次スーパーロボット大戦』（SLPS-02530）のゲームシステムと既存UI改善を維持し、戦闘スキップを追加する非公開プロジェクトです。現在は**8 MiB RAM設定の対応DuckStationで動くCHD単体版**を作成しています。Android／PortMaster成果は保持し、今回のnative CHDは本人から想定どおり動作し、移動後skip・画像乱れ解消も正しく機能したとの報告を得ました。

## 目的と完成条件

現在の優先目標は、**□単押しで当該戦闘のアニメーションを省略し、正しい結果でMAPへ戻って次の操作・戦闘・保存を続けられること**です。表示を隠した長い待機だけを完成とはしません。元ゲームの計算、資源消費、報酬、結果確定を省略処理が変更・二重適用しないことを確認します。

- 今後の開発・配布対象は、8 MiB RAM設定の対応DuckStation向けCHD単体版とする。APK／PortMasterの開発・再配布は行わない。既存ソース・研究・成果物は履歴として保持し、削除しない。
- PS1のシナリオ・会話と戦闘ごとの手動反撃選択を維持する。
- **SFC戦闘・育成移植は全面中止。PS1のゲームシステム（武器改造・ニュータイプ等を含む）を維持する。** 改修は既存演出の保持、戦闘skip不具合修正、修正確認後のカイ・シデンLv1「根性」→「偵察」に限定する。カイの指定変更は実装・媒体整合確認済みで、起動CRC更新版へ同梱・配布済み（実UI未確認）。
- 新規開始直後の世界情勢説明テロップは、対象ナレーションの再生要求を除外し、R1保持中の文字送りを、従来の早送り（通常の2倍）の約3倍へ変更する。通常速度・本文・BGMは変更しない。既存のSTART／○による全文スキップと本文・BGMを保持する。各ステージのタイトルをMAP上に表示する。

要件正本：[現行改修要件](requirements/CURRENT_SCOPE.md)。旧Linux計画・SFC研究・採否原則は履歴として保持し、現在の工程にはしません。

## 現在地（2026-10-25）

**本人確認済みの版を固定：** CHD SHA `498e0a2e112c09813dcdbdab2f1d4d55516ece84f68886d5cca5d0154eafec8e` は「全て想定通り」、移動後の戦闘skipと画像乱れの除去が正しく動作したとの報告あり。全campaign／全分類／音声の個別検証へ一般化しません。旧CHD・4分割・sourceを保持し、カイ・シデンLv1「根性」→「偵察」の1byte変更を別版へ反映し、CHD整合確認まで完了しました。本人指定により単独uploadは行わず、起動CRCの同値高速化と合わせた更新CHDを生成し、同じ非公開Driveへ4分割保存・全byte再取得照合まで完了しました。新CHD SHA `2da43d1b8e6e724a281536e262d132774921f5fb81fb6d98c58093ce7207a71e`。実起動時間・カイ表示は未確認です。元CD/音声ready待ちは削除せず、APKは再buildしません。EXは今回並行着手しません。

**CHD単体版の実装・媒体生成／本人実動確認：** 元VMの計算→無演出分岐→撤退等の後処理→数字/HP表示→元結果確定を接続した32 KiBのMIPSコードを作成。起動wrapperが8 MiBの独立性を復元付きで検査し、通常RAMに読み込んでCRC確認後、CPUで拡張RAMへコピーしてフックを公開します。元heap・MAP_EFFは変更しません。標準2 MiBでは追加skipを有効にせず、通常ゲームへ戻ります。プロローグR1は最大2→6内部更新へ変更しました。最終CHDは347,573,626 bytes。`SRW3_CHD8M_skip_prologue6x_v2.zip.001`〜`.004`の4分割ZIPとして既存非公開Driveへ保存済み。4本の全byte再取得・結合ZIPのCRC・展開CHD hash一致まで確認しました。39sectorの限定差分・元BINへの逆復元一致・CHD verify・再抽出全byte一致を確認しました。モデル・静的確認と媒体整合確認は実ゲーム実行の代用ではありません。[CHD版の手順・対応範囲](analysis/ps1-ui/battle-skip/chd-native-resumption/README.md)。

以下は保持しているAndroid／PortMaster成果です。CHD版へ全機能を移植済みという意味ではありません。

**移動後の攻撃をv8で修正：** 通常UIで□非受理を再現し、確認画面の正規caller認証漏れを是正。同入力の通常○と新版□で元結果・資源を保持し、数字表示→MAP復帰→通常操作→正常終了まで確認しました。署名APK生成・構成検証済み、Drive保存承認待ちです。新指示によりAPK/PortMaster成果を保持し、CHD単体でskipを実装する方法の再検討へ切り替えます。検討後の実装指示を受け、元の計算・結果確定を維持するCHD単体版の配置・読込方式から実装を進めます。旧高RAM配置は再利用せず、**8 MiB RAM設定を有効にした対応DuckStation向け**に追加コードを拡張RAMへ読み込む方式で実装します。CHDだけでRAM設定を有効化するものではありません。追加読込み前に独立したRAM bankを検査し、不成立時はskip用フックを公開せず通常ゲームへ戻す設計です。エミュレータ取得は中止し、媒体の静的・構造・差分・CHD整合確認をこちらで行い、実動確認は本人が行います。完成前に動作検証済みとは表記しません。[v8原因と確認範囲](public/android-baseline/MOVED_ATTACK_V8.md)。v7の背景修復・くっきりした画質を保持。Android端末でのv8確認・音声安定性は未確認です。

**自軍側撤退の不具合を限定修正：** v5ログで、2回目のskipは入力・元計算まで成立する一方、自軍側の撤退callbackを敵側専用の深さ条件で拒否していることを確認しました。Binding/Machineを既知の自軍・敵軍それぞれの相対深さへ是正し、旧版で失敗するfocused試験と新版の有限鎖・重要な拒否条件を確認。v6を生成・構成検証し、旧版を残してDrive保存・全byte読戻し一致を確認しました。その後のv6端末ログで3回のskip完了を確認しましたが、後続の別の再受付問題が残っています。[v6原因と修正範囲](public/android-baseline/SKIP_FIX_V6.md)。音声処理・受入れ済みnearest整数表示は変更しません。武器menuの描画破損は上記v7でローカル再現・修正確認しました。

**Androidの本人報告を受けた不具合修正中です。** v2は本人端末で起動・初期の戦闘省略を確認済みですが、途中の□受付不能・FPS低下・ぼやけが報告されています。未配布v3の限定再受付修正・nearest整数表示を含むv4に、Androidの戻る／右上⋮から「再開・初期画面へ戻る（未保存警告）・ログ保存」へ進む経路を実装しました。F7等のデスクトップ専用案内をAndroidから除去しました。[Android現在地](public/android-baseline/README.md) ／ [v4メニュー設計・限界](public/android-baseline/MENU_V4.md)。v4署名APK生成・構造検証とnavigation gateの18確認は完了、本人承認後に旧版を残してDriveへ保存し、全bytes再取得一致を確認しました。端末実動は未確認です。□とFPSの問題が解消したとはしていません。

既存v25の確認範囲は下表に保持します。全戦闘・全campaignを含む案件全体の完成、または携帯実機の動作保証という意味ではありません。

配布物：`agent-work / SRW3_PortMaster_skip_v25_20261024.zip`（28,240,923 bytes）。起動は **`SRW3 Skip v25.sh`**、同階層の `srw3-skip-v25/` にruntime・必要ライブラリ・初回設定を同梱します。利用者側のコンパイラは不要。対応する本人所有CHDは別途配置する形式で、ROM/CHD・retail BIOS・セーブは同梱しません。旧v17/v4と旧保存は保持しています。[配布記録と使い方](analysis/linux-native/checkpoints/portmaster-v25-20261024/README.md)

| 項目 | 確認できたこと | 境界・未確認 |
|---|---|---|
| □省略・MAP結果 | 正/critical、miss、命中0、非反撃/防御、致死・撤退、primary致死時のcounter HP-impact抑止を元計算receiptへ接続。v18–25の限定特殊/link/回復追加も統合 | 半減には実対照。追加link/回復等はsource/host確認までで実入力未取得。未対応分類は元routeへ戻すため全戦闘対応ではない |
| 最終source是正 | 装備list位置と実スロットを分離し、一意のencoded slotを解決。通常positive pairのx86実回帰で元HP結果・復元・commit・MAP操作を確認 | 重複/未解釈条件付きslotは安全側拒否。元計算・結果を変更しない |
| 最終ARM・連続/保存 | 同processで撤退を含む2戦、2commit/1completed→通常中断保存→カードだけの別process Continue→MAP/cursor/menu/取消、両exit0 | QEMU上の代表。永続値一致、退役HP0機ammo再構成1件のraw差は保持。全RAM/RNG・全campaign互換の保証ではない |
| PortMaster配布 | version専用launcher/初回設定・5依存lib・OSS OpenBIOS/notice同梱、旧保存非上書き。no-listener owner版と全44file/CRC/Drive全byte一致 | 実機の速度・音・controller・全CFW互換は未確認。配布owner版は診断版からmainの2callだけを除去、戦闘回帰とowner起動確認は別証拠 |

最終ソースは[skip-final-v25](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/skip-final-v25/README.md)、ARM証拠は[連続・保存/Continue](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/post-v25-arm-regression/README.md)と[build/owner監査](analysis/linux-native/checkpoints/arm64-skip-final-v25-20261024/preparation/README.md)。入力時刻による元結果差、後選択比較、表示scratch/点滅位相の差は既存詳細記録に保持しています。この表は既存host版の検証範囲です。新CHD単体版の実動確認とは分けます。

## 現在の作業範囲・停止条件

PortMaster v25と既配布Android版を保持します。現在はCHD単体skip版の生成・保存を優先し、実動確認は本人が行います。Android v8を含むAPK／PortMasterの追加開発・再配布は行いません。カイの指定精神変更は[最小patchと媒体検証](analysis/ps1-ui/kai-spirit/README.md)を保存済み。起動CRC更新版へ同梱して配布済みで、単独uploadは行っていません。起動短縮はwrapper CRCの同値最適化に限定して実装・配布済みで、元ゲームのready待ちやPS1システムは変えません。EXはSRW3で本人による良好な実動結果が確認されてからであり、build完了だけでは開始しません。SFC移植とそのための全データ対応調査は中止です。PortMaster再調整・最終再検討は今後の工程に含めません。[現行要件](requirements/CURRENT_SCOPE.md)と[skip計画](analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/COMPLETION_PLAN.md)を参照してください。

全campaign/全CFG/全端末の事前証明を新たな完成条件には追加せず、未対応時の元長アニメfallbackも全skip対応とは数えません。

本人がオリジナル版と比較し、起動から初回メーカーロゴまでの待ち時間も同じだったと確認したため、この待ち時間は完全に調査対象外とします。追加調査・計測版作成は行いません。配布済みKai＋CRC更新版は変更せず保持します。

汎用5 MiB cacheは孤立controllerとモデルを保存した段階で、統合・媒体buildを停止しました。先にユニット選択・曲切替・関連素材の原処理を確認し、既存reuseを維持したうえで、複数asset/曲の常駐管理を含む[8 MiB向け設計比較](analysis/ps1-ui/expanded-ram-cache/BATTLE_IO_REVIEW.md)を提案します。正規化済み複数画像・複数曲sourceをMAP跨ぎで保持する方式を実装し、64 KiB coreへ統合しました。既知P_ROBOT windowの画像と通常音楽recordが対象です。5 MiB共有poolはtyped key・可変extent・使用中pin・LRUを持ち、画像のVRAM配置/packetと音楽のmutable bank header/SPU転送は元処理へ残します。合成A→B→Aで画像出力一致・再展開省略、音楽読込2回・sequence直接参照・失敗時未公開を確認しました。実ゲーム・DMA/SPU・体感速度は未確認です。[画像](analysis/ps1-ui/expanded-ram-cache/image-resident-native/README.md) ／ [共有pool](analysis/ps1-ui/expanded-ram-cache/music-resident-native/shared_pool/README.md) ／ [音楽](analysis/ps1-ui/expanded-ram-cache/music-resident-native/README.md) ／ [64 KiB loader](analysis/ps1-ui/resident-chunk-loader/media/README.md)。新版媒体の整合確認を進めており、Drive保存は承認待ちです。汎用rawcacheの先行統合には戻らず、配布済みCHDは変更しません。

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

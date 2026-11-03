# SRW3 — 完成固定版（8 MiB CHD）

PS1単品版『第3次スーパーロボット大戦』（SLPS-02530）のゲームシステムを維持した改修です。**2026-10-25、本人が確認範囲での正常動作と戦闘スキップの動作を確認し、いったん完成としました。その後のv1.1を経て、2026-11-03にF方式統一のv1.2を本人が完成品として受領しました。旧完成媒体・v1.1も保持し、追加作業は停止しています。**

## 2026-11-03：F方式戦闘処理への統一

2026-11-03、本人から「確認した。完成品として受領するのでrepo更新してね」との報告を受け、v1.2を完成品として受入済みにしました。具体的な試験場面・全MAP／全分類の網羅・Fとのフレーム単位比較や性能測定は報告されていないため、推測しません。コード・配布済みCHD・4分割ZIP・source ZIP・hashは変更せず、追加調査・実装は停止します。

現行完成成果は `SRW3_MOD_v1.2.chd`（347,582,245 bytes、SHA256 `ec062e4f0f8fa2f0b4592221547a59888e05bdfe4f66eb5acb73b1a137309963`）。[実装・確認範囲](analysis/ps1-ui/battle-skip/f-style-unification/README.md)／[本人受入記録](analysis/ps1-ui/battle-skip/f-style-unification/USER_VERIFICATION.json)／[既存配布先・hash](analysis/ps1-ui/battle-skip/f-style-unification/DISTRIBUTION.json)。配布名の`TEST`や同梱説明の試用表記は作成当時のものとして保持します。

## 履歴：MAP開始索引キャッシュ（2026-10-26、v1.1受入済み）

本人の新しい依頼により、**索引キャッシュの再利用範囲と寿命管理だけ**を再開しました。[実装・source検証checkpoint](analysis/ps1-ui/episode-title/index-cache-repeat/README.md)。世代・VM文脈・発行位置・frame receiptを照合し、共通MAP開始blockの再入を安全側で扱います。元完成CHDは保持し、音楽・画像・skip等の別最適化は再開しません。

この追加実装は命令model・元parser差分・独立reviewを通過し、新CHDの媒体整合・再抽出一致も確認済みです。実ゲームで後続全MAPを検証したものではありません。新規private出力は内部名`SRW3MOD.EXE`／外側`SRW3_MOD_v1.1.chd`（SHA256`380300d65bb1a9bcff7daa3ef6ec20adb5ed89e10782ca8ef852bd822979b031`）。本人の保存承認により、4分割ZIPを従来の非公開Driveへ保存・全byte再取得照合済みです（[配布記録](analysis/ps1-ui/episode-title/index-cache-repeat/DISTRIBUTION.json)）。**2026-10-26、v1.1について本人から「動作確認したよ。よくできてる」との報告を受けました。** [本人確認記録](analysis/ps1-ui/episode-title/index-cache-repeat/USER_VERIFICATION.json)。本人が確認した範囲での報告であり、具体的な試験項目・全MAP網羅・実読込回数・待ち時間の測定は未報告です。以下の旧完成固定版も引き続き保持します。

## 旧完成成果（2026-10-25版、保持）

既に配布した次の**同一ファイル**を完成成果として固定します。再build・改名・再配布は行っていません。ファイル名の `diagnostic` は生成時の名称であり、現在は本人が受け入れた完成版です。

- CHD：`SRW3_UI_20261025_CHD8M_image_original_diagnostic_v1.chd`
- サイズ：347,581,003 bytes
- SHA256：`bd84cff4b85d738c3f4a0f4d1400bd7946391bb39bcfba73aca720897a735170`
- 配布：`SRW3_CHD8M_image_original_diagnostic_20261025_v1.zip.001` ～ `.004`（既存の非公開Drive）
- 対象：標準の2 MiBではなく、8 MiB RAM設定を有効にした対応DuckStation。追加コードと音楽データ保持に拡張RAMを使用します。CHDが設定を自動変更するわけではありません。旧版のエミュレーターstateを使わずcold bootします。
- [旧配布物の整理状況（13件削除確認・5件残存、完成版4partは保持）](DISTRIBUTION_STATUS.md)
- [再現recipe・限定差分・媒体検証](analysis/ps1-ui/expanded-ram-cache/image-bypass-diagnostic/README.md)

## 内部起動名の変更履歴（v1.1以降は反映済み）

次にCHDを出力する際は、内部起動ファイル名を `WRAP.EXE` から **`SRW3MOD.EXE`** へ変更します。EXと同じ内部名によるDuckStationの識別ID・ステート復帰先の混同を避けるための出力要件です。

- `SYSTEM.CNF` のBOOT指定と、ディスク内のISOファイル名をともに `SRW3MOD.EXE` へ揃える（ISO版番号の `;1` も照合）。
- 外側のCHD名は従来の命名形式を維持する。
- 次回ビルド時にBOOT指定の解決先・ディレクトリエントリ・媒体整合を検証し、新しい媒体のhashを記録する。
- 旧完成CHD・4分割ZIP・hash・ステートは不変更。新しい限定recipeでは内部名を反映し、指定外側名`SRW3_MOD_v1.1.chd`で別成果を作る。媒体検証／実ゲーム検証の状態は上記checkpointを参照。

## 旧完成版の変更内容（v1.2は上記F方式差分も採用）

この完成CHDに実際に入っている変更です。研究案や未採用の機能は含めません。

| 対象 | 完成版での変更 |
|---|---|
| 新規開始直後のプロローグ | 世界情勢を説明するテロップのナレーションを除外。R1を押している間だけ文字送りを早め、離すと通常速度へ戻る。R1時は通常の最大6内部更新（従来の改修版の早送りに対して約3倍）。本文・BGM・STARTまたは○による全文スキップは維持。 |
| 会話ウィンドウ | 会話フレームを『スーパーロボット大戦F』風の外観へ変更。顔画像と会話本文は維持。 |
| ステージタイトル | 独立したタイトル背景ではなく、マップ上に日本語の話数・タイトルを表示。英語表示とタイトルの読み上げを除外。全文表示の待ちを180更新にし、対象のタイトル前後のフェードを短縮。シナリオ・ユニット配置の順序は変更しない。 |
| 戦闘スキップ | 戦闘開始の確認画面で□を押すと、その戦闘のアニメーションを省略し、マップ上で数字・HPゲージによる結果表示を行う。移動後の攻撃にも対応。戦闘計算・HPへの適用・EN/弾数消費・経験値などの報酬は元処理を使い、結果確定後にマップへ戻る。 |
| カイ・シデンの精神コマンド | Lv1「根性」をLv1「偵察」へ置換。習得Lv、他の精神コマンド、能力値は変更しない。 |
| 読み込み処理 | 対象の音楽データを初回の正常読込後に追加RAMへ保持し、同じデータの再要求時はメモリから元の読込先へ戻す。音楽再生・音源転送・既存の作業メモリ配置は元処理を維持。対象外・容量不足などでは通常読込を使う。加えて、対象のマップ導入処理では索引を再利用し、同じ索引の重複読込を減らす。 |

文字送りの内部更新数は、演出全体の実時間が必ず6倍になるという意味ではありません。タイトル演出の詳細な比較検証と索引再利用の対象は代表的な第1話の経路であり、全話の表示・速度を個別に検証したとはしません。

**変更していないもの：** PS1版の戦闘・育成・機体/武器改造などのゲームシステム、カイの上記1項目以外の能力・精神設定、シナリオ本文。画像の読込・展開・正規化・描画は元経路です。画像を追加RAMから直接描画する機能や、新たな画像キャッシュは完成版に含めません。

技術上は追加コード読込時のCRC検査を同じ検査結果のまま高速化しています。ゲーム本来の起動待ちを削除した変更ではありません。

仕様・実装根拠：[プロローグ早送り](analysis/ps1-ui/opening-telop/chd-six-update/README.md)／[タイトル演出](analysis/ps1-ui/episode-title/native-title-cache-integration/REPORT_ja.md)／[音楽データ再利用](analysis/ps1-ui/expanded-ram-cache/music-chunk-cache-native/README.md)。

## 確認範囲と停止状態

本人から「確認した範囲では正常」「戦闘スキップもちゃんと動作した」との報告を得ました。これを全campaign・全戦闘分類・全端末・音声/速度の個別測定へ一般化しません。媒体のCHD verify・再抽出一致・逆復元・配布4part全byte再取得・結合ZIP CRC・展開CHD hashを確認済みです。

現在の成果を保持し、追加最適化・画像cache・EX・APK・PortMaster作業には進みません。新しい依頼なしに調査や実装を再開しません。起動ロゴまでの待ち時間は本人の原版比較で同等と確認され、完全に調査対象外です。

要件正本：[CURRENT_SCOPE](requirements/CURRENT_SCOPE.md)。

## 本筋と研究履歴

- [CHD skip実装・移植手順](analysis/ps1-ui/battle-skip/chd-native-resumption/README.md)
- [元lowRAMを保持する音楽chunk実装](analysis/ps1-ui/expanded-ram-cache/music-chunk-cache-native/README.md)
- [画像/音楽常駐の過去研究](analysis/ps1-ui/expanded-ram-cache/BATTLE_IO_REVIEW.md)：失敗版・途中案は完成版へ再導入しない。
- [Android／PortMaster研究索引](RESEARCH_RUNTIMES.md)：既存ソース・検証記録を本筋とは分けて保持。
- [以前の研究履歴](README_HISTORY_20261023.md)。SFC仕様移植は中止。過去の工程文言は現在の作業指示ではありません。

repoは非公開。自作ソース・recipe・集約検証・checksumのみを保存し、ROM/CHD/BIN・BIOS・素材・save・raw RAM・秘密鍵はGitへ含めません。既存成果の整理/削除は別の明示承認に従います。

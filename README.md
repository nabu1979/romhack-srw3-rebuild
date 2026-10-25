# SRW3 — 完成固定版（8 MiB CHD）

PS1単品版『第3次スーパーロボット大戦』（SLPS-02530）のゲームシステムを維持した改修です。**2026-10-25、本人が確認範囲での正常動作と戦闘スキップの動作を確認し、いったん完成としました。現在の追加作業は停止しています。**

## 完成成果

既に配布した次の**同一ファイル**を完成成果として固定します。再build・改名・再配布は行っていません。ファイル名の `diagnostic` は生成時の名称であり、現在は本人が受け入れた完成版です。

- CHD：`SRW3_UI_20261025_CHD8M_image_original_diagnostic_v1.chd`
- サイズ：347,581,003 bytes
- SHA256：`bd84cff4b85d738c3f4a0f4d1400bd7946391bb39bcfba73aca720897a735170`
- 配布：`SRW3_CHD8M_image_original_diagnostic_20261025_v1.zip.001` ～ `.004`（既存の非公開Drive）
- 対象：8 MiB RAM設定を有効にした対応DuckStation。CHDが設定を自動変更するわけではありません。旧版のエミュレーターstateを使わずcold bootします。
- [旧配布物の整理状況（13件削除確認・5件残存、完成版4partは保持）](DISTRIBUTION_STATUS.md)
- [再現recipe・限定差分・媒体検証](analysis/ps1-ui/expanded-ram-cache/image-bypass-diagnostic/README.md)

## 含まれる変更

- □による当該戦闘のアニメーション省略、数字/HP表示と元の結果確定・MAP復帰。計算・資源消費・報酬を独自仕様へ変更しません。
- 新規開始直後の世界情勢説明テロップ：対象ナレーション要求を除外し、R1保持中の文字送りは従来早送りの約3倍（通常に対して最大6内部更新）。通常速度・本文・BGM・既存の全文skipを保持。
- 各ステージのタイトル表示など、既存UI変更を保持。
- カイ・シデンのLv1「根性」をLv1「偵察」へ変更。他の精神・習得Lv・能力は不変更。
- 音楽の成功済みraw chunk保持。再利用時も元lowRAM配置・全copy・SDK/SPU経路を維持。
- 起動wrapperの同値CRC高速化。元ゲームのready待ちは削除しません。

**画像は元の読込・展開・正規化・描画経路です。** 問題が出た正規化済み画像の高RAM直接利用は無効。新しい画像raw cache案も未実装のまま停止しています。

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

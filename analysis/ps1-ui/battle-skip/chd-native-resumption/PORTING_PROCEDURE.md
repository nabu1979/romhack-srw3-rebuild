# CHD単体skipの再現・移植手順

この手順は実装とともに更新する。現在はSRW3媒体生成・整合確認までで、EXを実装・検証した記録ではない。EXへの実装はSRW3で本人による良好な実動結果を確認してからであり、SRW3のbuild完了だけでは開始しない。

## 共通に再利用できる工程

1. 元媒体を読み取り専用の入力として固定し、hash・track構成・BOOTを確認する。出力は別version/別pathとし、旧CHD・saveを上書きしない。
2. 元ゲームの入力確認、結果計算、アニメーション選択、共有後処理、結果確定を分離する。計算や資源更新を表示処理へコピーせず、元処理を一回だけ通す。
3. 動画省略中にも元の台詞・撤退・VM call/returnを実行させる。host側監査stateの移植そのものを目的にしない。
4. 常駐核と一時表示コードの所有領域・読込時点・上書き元・callback寿命を確認する。ゼロ埋め、空白、heap縮小だけでは安全な配置の証拠にならない。
5. 数字/HPゲージ等は元部品を利用する。共有task pool・metadata・palette・packet templateを保存/退役/復元してから元commitへ戻る。yield中の再実行で二重commitしない。
6. 原版hash・変更前命令の一致を必須にした自作patch recipeを用意する。生成命令のbranch/jump/delay slot、範囲、ファイル内配置、既存UIとの差分を検査する。
7. ISOの参照方法（名前検索か固定LBAか）を確認してファイルを再配置する。directoryのLBA/size、sector EDC/ECC、track配置を保持・再計算し、別CHDを生成する。
8. CHD verifyと再抽出で生成BIN/BOOT/追加payloadを照合する。原入力不変を再確認し、source commit・工具版・recipe・hashmanifest・未確認事項を一緒に固定する。

## SRW3で固有の前提

- 対象はSLPS-02530の既存UI統合媒体。別版へ無条件適用しない。
- 既知VMの89/04計算、D0/02分岐、共有後処理、89/05 commitを利用する設計。数値アドレス・opcodeの意味はSRW3固有。
- 通常攻撃と移動後攻撃の確認callerは異なる。敵側反応も別経路。共通戦闘画面という見た目だけでは入力hookを同一視しない。
- MAP_EFF読込とVRAM退避・展開は異なる所有期間を持つ。ファイル末尾だけを使えるRAM境界としない。
- 旧高RAM配置は資産読取/stack競合が未解決で廃案。旧TIM readerの拒否された解析は再実行しない。詳細は旧shifted-runtime記録に保持する。
- host版で見つかったwindow背景packetの残留は、元templateの静的部分だけを正しいbuilder境界で再生成する。全GPU状態の巻戻しはしない。

## 拡張RAM方式の追加条件

現行SRW3案は8 MiB RAM設定の対応DuckStationに限定する。CHD内wrapperによる自律loadであり、debugger/web serverのhot reloadを利用者手順にしない。CHDだけでRAM設定を自動変更出来るとはしない。wrapper所有のprobe wordを各bankで検査・完全復元し、通常2 MiBのmirrorを拡張RAMと誤認しない。未成立時は追加codeを読み込まずskip用hookを公開しない。元ゲームの2 MiB配置/heapは維持する。code load後のcache flush、cold bootと旧savestateのRAM量復元に注意する。

## 選択版の再現入口

1. [metadata抽出](display/extract_metadata.py)を、本人所有の対応PSTとfresh private出力に適用する。抽出素材はGitへ保存しない。
2. `python -B analysis/ps1-ui/battle-skip/chd-native-resumption/resident/build_core_8mb.py --boot "$BOOT" --metadata "$METADATA" --out "$FRESH_CORE_DIR"` でcoreとprivate loader-inputを生成する。
3. [media README](media/README.md)の実行手順でfresh BIN/CUEとCHDを作り、verify・再抽出・全byte比較を行う。入力は既知UI版のhash固定、版が違えば停止する。
4. [core集約](resident/CORE_BUILD_SUMMARY.json)・[媒体集約](media/BUILD_SUMMARY.json)とsource hashを対応させる。旧高RAM／2 MiB案を選択版へ混在させない。

## EXで再発見が必要な事項

BOOT/版識別、VM形式、入力/計算/分岐/commitの所在、原結果layout、recipient/特殊効果、資源更新、task/renderer/callbackのABI、CD loaderとoverlay所有領域、全変更前命令と素材rootを独立して調べる。**SRW3のアドレス・hash・script番号・メモリ空間をEXへコピーしてはならない。**

## 現在の工具・確認境界

- 専用フォルダのDebian mame-tools/chdman 0.276、元入力を保持するPython自作recipe。
- 独立エミュレータ取得/構築は停止。こちらで静的・構造・差分・媒体整合を確認し、今回のCHD実動確認は本人が行う。
- 現在はnative runtime未検証。代表的な通常攻撃/移動後攻撃/敵側反応、連続skipと通常戦闘を挟む操作、結果・保存/Continueの実動結果は、取得できた分だけ後から記録する。
- Gitには自作source・手順・検証集計のみ保存。CHD/BIN/BOOT/抽出素材/save/raw state/private binaryは含めない。

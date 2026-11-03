# 戦闘I/Oの解析結果と不採用方式

現在は[音楽raw chunk保持](music-chunk-cache-native/README.md)と[原画像経路](image-bypass-diagnostic/README.md)を採用しています。以下は旧resident設計の比較根拠で、進行中の実装計画ではありません。

## 採用結果と残った限界

正規化画像と音楽source/sequenceの共有5 MiB resident方式は媒体整合を確認して配布しましたが、無音・会話停止、後にはunit statusの遅延・誤表示・敵phase切替停止が報告されました。queue・slotの局所是正と命令モデル一致だけでは端末症状の解消を証明できませんでした。

音楽はdirect pointer・SDK/copy/open/close/poll変更を取り外し、成功読込raw chunkを元lowRAMへ戻す方式へ変更。画像はload/draw・normalizer計9patchを外し、原経路へ戻した媒体を2026-10-25に本人が受け入れました。詳細な原因の単一確定ではありません。失敗版のsourceと試験は保持します。

起動logoまでの待ちは原版でも同等との本人確認により対象外です。以下のsource上の再利用条件は、実操作の読込回数や速度の実測とは区別します。

## 確認できた既存の再利用

| 場面/処理 | 原sourceで確認したこと | 判断 |
|---|---|---|
| 同曲を引き続き要求 | 現在曲と要求曲が一致し、再生stateがreadyなら音楽queue要求5件を省略 | 同曲選択をさらにcacheする変更は不要 |
| 別曲A→B→A | 現在曲/sequence/bank handleを入れ替える。Aへ戻るとraw chunk readを再投入する経路 | 過去曲を追加RAMへ保持する余地 |
| 顔・機体のロードと表示 | 数値IDで非同期loadする段階と、既存RAM pointerを渡してCDなしで表示する段階がある | 継続表示は既にreuse。毎frame読込みという前提は誤り |
| 別unitへ切替えた後の画像 | 原builderは渡された素材を展開・上書き変換する。複数世代の不変素材管理は今回の有限枝では確認していない | 複数asset resident設計を検討。ただしpointerだけ差替えは不十分 |

これらはsource上の条件付き経路であり、本人の1操作ごとの実read回数・待ち時間は未測定。全戦闘/全画面の呼出頻度、最も遅い処理を確定したとはしない。

## 音楽の境界

`800DC1E4..800DC1FC`、`800DC280..800DC29C`、`800DBDB8..800DBDD8` は現在曲 `801565F8` とready state `801565FB==0x81` を確認して要求を省く。別曲の場合、`800DC2D4` からqueueへ進み、`800555D4→800571FC→8005730C` が `F_BGM.BIN` の必要chunkを通常readへ投入する。

旧sequence/bank handleは `80055778..800557F8` で停止・closeされ、新曲へ置換される。sequenceは `80055828..80055840` で既存RAMへcopy、bankは `800FC08C/800FC84C` へ渡される。この有限経路では複数曲residentの検索はない。したがってA→B→Aは有力な再read削減対象だが、SPU転送や曲の停止/開始まで全部不要になるわけではない。

`F_BGM.BIN` 全体15,893,336 Bは追加RAMより大きい。全曲常駐ではなく、直近・頻用の複数曲に必要なsequence/bank sourceを保持する設計が候補。主RAMが8 MiBになってもSPUの512 KiBは増えない。

## 画像の境界

`80098FCC` 系のロード枝（operand+1==0）は機体/pilotから数値IDを得て `8006F434` / `8006EAC8` へflag80で渡す。表示枝（operand+1==1）は既存buffer pointer `8011E10C/8011E104` を渡す。顔の `8006ECCC/8006EE30` と機体 `8006F544` はRAM pointerの場合CDを省略し、数値indexの場合だけreadへ進む。

`8007375C` はformatに応じて展開または直接処理し、その後descriptor・画素・paletteを入力へ上書き変換する。pixel相対offsetは `80073C20..80073C38` でbaseから解決されるため、拡張RAMに置く設計は可能性がある。ただし加工済みbufferを元builderへ反復投入すると二重加工になる恐れがあり、そのままのpointer差替えは提案しない。機体RAM pointer枝は `8006F628` で直前機体IDのcontextから配置補正も得るため、素材ID/contextを一緒に切替える必要がある。

原P_FACE 367,441 B＋P_ROBOT 565,131 B＝932,572 B（約0.89 MiB）はarchive合計で、展開・正規化後総量ではない。今回素材decode/全catalog展開はしておらず、常駐可能な全件数は未確定。

## 比較する実装方式

| 方式 | 省けるもの | 残るもの/リスク |
|---|---|---|
| 既存のまま | 同曲ready、同bufferの継続表示は既に省略 | 別曲/別素材へ切替えた後の再利用は限定的 |
| 共通raw read cache | 同一sector範囲のCD再read | 展開・変換・SPU/VRAM転送は残る。保存済みcontrollerだけではworker接続未完成 |
| **複数画像の正規化済みresident管理** | 再readに加えてLZ展開・descriptor/画素/palette再変換 | 非破壊upload経路、ID/context、VRAM owner管理が必要。総展開量は未測定 |
| **複数曲のsource/sequence resident管理** | A→B→A等の再read、設計次第で中間copy | SPU容量/handle寿命、bank共有・転送・再生状態を別管理する必要 |


## 旧resident設計で重要だった依存条件

- 不変payloadと配置依存descriptorを分け、asset ID、媒体版、format、正規化段階を照合する。原builderは上書き変換を行うため二重加工を避ける。
- 追加RAMでもSPUは512 KiBのまま。sequence/bankはSDKがsource pointerを保持するため、upload完了だけでは解放できない。
- 実装時は使用中entryのpin、close完了、世代、容量不足時fallbackが必要。共有5 MiBという上限は全画像常駐可能の証明ではない。
- `932,572 B`はP_FACE＋P_ROBOTのarchive合計であり、展開・正規化後の総量ではない。
- 機体の原RAM pointer枝は直前IDの配置contextも参照する。素材pointerだけ差し替えて同じ表示になるとは限らない。
- sequence `80055CD0→800F1E6C`、`800F1E74→800F3F8C`、`800F4050/800F41B8/800F41D0/800F41D4`は元pointerと再生位置を保持。bank `800FC08C→800FC46C→800FC590`もheader pointerを保持する。
- sequence close `800F1808→800F168C`はhandle/voiceをclearし、限定読取ではsourceをfreeしない。bank close `800FBC8C→800FBD0C`はhandle印とSPU allocationを解放する。
- 正規化の不変側はdescriptor相対offset/寸法、幅、4bpp nibble、palette endian/bit15/先頭色0。動的側はVRAM矩形、UV/CLUT、XY、表示枠、ID配置補正（`80073950..80073A84`、`8007884C/80078884`対`80073AC8..80073C38`、`8006F628..8006F6B8`）。

[機体resident](image-resident-native/README.md)／[顔resident](face-resident-native/README.md)／[共有pool](music-resident-native/shared_pool/README.md)／[音楽resident](music-resident-native/README.md)には当時の実装契約と検証を残します。これらを現在の採用方式と混同しません。

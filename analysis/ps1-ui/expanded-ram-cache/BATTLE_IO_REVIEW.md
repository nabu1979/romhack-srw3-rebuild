# 戦闘関連I/O：現行処理と8 MiB向け設計比較

## 現在地（配布後の回帰修正）

本書の設計を受け、既知unit windowの機体・顔の正規化画像と通常曲source/sequenceの共有5 MiB resident方式を実装した。BGM曲替/stop/resetの既知3close通知まで含む最終v2を生成・媒体整合確認・非公開4分割保存・全byte再取得照合済み。配布後、本人から初回ロゴから無音・1話会話が進まないとの報告を受けた。本人指定の全画面方針を維持し、音楽ジョブの完了とslot再利用を切り離す局所是正を実装した。元音楽stageを接続した命令モデルでheader保持・open呼出・queue排出を確認し、v3媒体を生成・verify・再抽出全byte照合し、非公開Driveの4分割も全byte再取得/再結合確認した。端末上の原因確定・修復成功・速度改善はまだ主張しない。実装正本は[機体](image-resident-native/README.md)・[顔](face-resident-native/README.md)・[共有pool](music-resident-native/shared_pool/README.md)・[音楽](music-resident-native/README.md)。以下の比較/提案は採用判断の記録として保持し、現在の未着手状態を意味しない。

## 設計時の判断

汎用raw cacheの統合・媒体buildは停止した。`cd-cache-native/` は孤立controllerと命令モデルだけで、配布CHDには入っていない。ここではユニット選択・関連画面・戦闘時の既存再利用を先に確認し、追加RAMで処理方式そのものを変える候補を比較する。正規化画像と曲sourceの常駐設計が承認され、画像A→B→Aを最初の単位として隔離実装を開始した。音楽は画像の確認後に進む。汎用rawcache統合は再開しない。

原2 MiBの制約下で成立する処理を「悪い実装」とは扱わない。一方、原処理だから必ず残すとも扱わず、同じゲーム結果・表示・音声を維持して除ける再読込み・再展開・再変換を対象にする。既に合理的な再利用は変更しない。起動からメーカーlogoまでの待ちは原版比較により完全に対象外。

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

## 推奨する次の判断

単に汎用cacheを先に完成させるのでなく、**ユニット選択で使う複数の顔・機体素材を正規化済みで保持し、ID/contextとともに直接切替える設計**を第一候補として比較する。画像は既にRAM pointerで表示する入口があり、CD待ち以外の反復加工も減らせる。初回は要求時だけ準備し、起動時全件先読みはしない。

音楽は同曲guardを保持し、**別曲へ替えた後に戻る場合**の複数source保持を次候補にする。全曲常駐やSPU増量を前提にしない。raw cacheは共通fallback/低変更量の代案として残すが、全ての結論をcacheに収束させない。

次実装を選ぶ際の最小確認は、同一素材/曲への戻りで原出力が一致すること、変換二重適用がないこと、使用中entryを追い出さないこと、容量不足で元経路へ戻れること、戦闘skip・通常操作・保存を維持すること。短縮秒数・効果順位はまだ実測値として提示しない。以下の常駐方式で実装を進める。

## 常駐管理の実装方針（進行中）

- **単位**：任意の256 KiB sector枠でなく、画像assetまたは曲sourceの実サイズを持つentryとする。媒体版・asset種別/ID・元範囲・format・正規化段階・長さを識別し、誤版や二重変換を拒否する。
- **容量**：追加RAMのうち初期上限5 MiBを共有poolとし、既存skip core・管理情報・一時処理用の余裕を別に残す。画像用/曲用を先に固定分割せず、実サイズと使用状況で配分する。932,572 Bは圧縮archive量なので、全画像常駐可能という容量証明にはしない。
- **初回**：要求されたassetだけ元の読込み/処理で準備する。正規化完了後の不変payloadを保持し、失敗/途中状態は公開しない。起動時一括先読みはしない。
- **再選択**：不変payloadは再変換せず、選択ID・配置context・転送先を正規に切り替える。VRAM/SPUへの必要転送とゲームの完了通知を一回だけ行う。
- **寿命**：描画/upload/CD/SPU処理が参照中のentryをpinし、完了後に解放可能にする。画面/MAP切替で無条件全破棄せず、同一媒体の不変entryは保持。古い/使われないentryから追い出し、必要なら頻度を減衰付きで加味する。
- **不成立時**：大きすぎるasset、未対応format、owner不一致、容量不足は元処理へ戻す。既存データやゲームsaveを書き換えて成立させない。

最小の次実装単位は画像の二つの既知assetをA→B→Aと切り替え、Aの再選択でCD/LZ/不変変換を呼ばず同じ描画用payloadと正しいID/contextへ戻ることを確認するもの。生のVRAM画面や動的menu packetをcacheせず、配置依存descriptorと不変素材を分ける。続いて同じ所有権管理で音楽sourceのA→B→Aを扱う。これは実装の入口案であり、現在の配布物には追加していない。

画像の分離は限定源でさらに具体化できる。不変側はdescriptor相対offset/寸法のbyte順、format由来の幅、4bpp画素nibble順、palette endian/bit15/先頭色0の正規化。切替時に作る側はVRAM矩形、UV/CLUT、画面XY、表示枠descriptor、機体ID由来配置補正である（`80073950..80073A84`、`8007884C/80078884` 対 `80073AC8..80073C38`、`8006F628..8006F6B8`）。完成済み描画packetのcacheではなく、**正規化pixel/palette＋相対offset/寸法＋asset ID**を保持し、配置計算・LoadImage・packet作成を選択時に行う設計とする。

音楽sequenceの直接切替にもsource根拠がある。`80055CD0→800F1E6C` は既存sequenceのpointerを渡し、`800F1E74→800F3F8C`、`800F4050` と `800F41B8/800F41D0/800F41D4` がsequence objectへ元pointerと開始/繰返し位置を保存する。SDKが全sequenceを内部複製する契約ではないため、曲別のsequenceを追加RAMへ保持し、open時のpointerを切替える構成が候補になる。**再生handleが参照するentryはclose完了まで固定し、追出し禁止**とする。原の単一RAMbufferへの再copyを減らす余地があり、単なるCD sector cacheとは別の改善である。SPU音色bankの容量・転送・handle管理は別に残るため、主RAM常駐だけで全音声切替処理を省略するとはしない。

bankも `800FC08C→800FC46C→800FC590` が入力header pointerをhandle表へ保持するので、upload後すぐsourceを追い出す設計は採らない。元sequence close `800F1808→800F168C` はhandle/voice状態をclearし、限定読取ではsource本体をfreeしない。bank close `800FBC8C→800FBD0C` はhandle印とSPU allocationを解放する。初版候補は曲sourceをMAP跨ぎで保持し、active sequence/bankをpinしつつ、旧handle stop/close→新open/upload/startを維持する方式。bank parseがsource内を書き換える範囲、absolute pointerと実使用サイズは実装前の限定確認事項として残す。全曲SPU常駐やhandleの無制限温存は提案に含めない。

# F風・上下顔付き会話枠のRAM表示試作

## 結果

**対象の1場面では表示試作が成立。原版の自然cold bootから既存loaderを使い、F参照の上下枠を描画し、顔交代と両枠close＋120 VSyncまでbaselineと一致した。**

ただし、これは**旧palette bank7を条件付きで置き換えるscript-assisted RAM injection**である。disc常設patch、恒久的な空きslotの確保、全画面対応、実機・他変更との統合回帰の成功ではない。

## 試作の変更範囲

- 原EXE・disc・既存cardは変更しない。既存Redux/OpenBIOSを使用し、runごとに専用cardを新規コピー。PC/GPR変更、code patch、snapshot復元、未知領域の確保、推測のVRAM直接更新、新installなし。
- 起動phaseのatlas loader（f1664）はそのまま通す。対象sceneの2回目（f5660）の自然post-decode `8006A354`で、元loader所有buffer `801D0000`に限定注入する。
- 展開長17,252 bytes、176 palette words、pixel start `801D0364`、補助512 bytesは元通り。zero slot259..281の23 tilesと旧bank7の32 bytesだけを候補に変える。実差分は764 bytes。元の全nonzero tiles、選択外489 tiles、他10 palette banksは不変。
- 自然変換後f5668、元LoadImageが元rectangle `(960,256,64 words,112 rows)`へuploadする。0..447全448 tilesの転送bytesは候補からの期待値と一致。最初の起動phase uploadはbaselineと同一。
- mapは自然post-decode `80070740`で、現在template4/5、resource0、引数pointer、原点 `(0,19)/(0,1)`、元656-byte decoded内容、layerの加算値0を確認してから、元bufferのcell部分640 bytesだけをremap。headerと他template/resourceには書かない。対象16回、書込み合計11,004 bytes。
- raw bank7はbit15を立てず通常map経路を保つ。bank8以上を使うextra-map経路や描画gateは変更していない。

この候補の圧縮atlasは4,354 bytesで、元recordの境界内budget3,936 bytesに対し**418 bytes超過**。容量評価のbank11追加案（417 bytes超過）とは別の数値である。今回のRAM注入は、その固定容量問題を解いたことを意味しない。

## 同一入力のbaseline/candidate比較

原版cold bootの入力は両側同一。START f3900..3930 / f4500..4530、CIRCLE f5400..5430。既存到達経路に合わせSTART f8430..8445、f8700から150frames毎にCIRCLEを15frames押す。両枠closeで入力を止める。

- 上template5→下template4→顔交代を経て、両側ともf10202で両枠close。f10322で終了、close後120 VSync。
- 入力・台詞VM fetch/return・音/music・資源解決・顔setup・GPU転送の10,091 eventsが、seqを除き一致。
- 34,760描画primitiveを比較。24,520は完全一致。残る10,240も枠のUV/CLUTだけが違い、座標・寸法・色・描画順・呼出し元・packet addressは同じ。他primitive差分0。
- 117 captureでfont raster同一、bank7以外のpalette arena全体同一。顔40×40の画素差0、active枠の外側の画素差0。上下の顔座標 `(8,20)/(8,164)`、両double buffer、CLUT row490/491は維持。
- 上下同時表示の89 captureで、各枠の外周opaque **5,882 pixelsがF参照期待値に一致、mismatch0**。各6透明pixelsは背景依存のため除外。代表f8880・f9540・f10200。
- 非対象mapのslot259..281 / bank7参照は観測0。bank7使用sprite10,240件は枠UV/CLUT差分件数と一致。観測した範囲に競合はない。

元font bank3・顔のpalette/primitive/表示位置を保持し、元文字と台詞経路を変更せずに枠だけを描けることを、この1場面で確認した。

## 寿命と失敗境界

atlas loaderはcold boot中に2回ある。初回の境界確認1対は「1回だけ」のobserver guardによりf5660で停止した。ゲームの起動失敗と混同しない。この失敗traceと当時のobserverをprivate保存し、元入力不変を確認した。その後、起動phaseを通過して対象sceneのdecodeに1回だけ注入する形へ直し、上記の1対を実行した。**emulator開始は合計4回（guard停止2＋成功2）**。

closeは可視flagを解除し、mapは残る。今回、素材を手動復元していない。GPU消費や共有ownerの解放を推測せず、両枠close後120framesで実験を終える。選択zero slotsとduplicate bank7の恒久free所有権、他phase/全話/全画面の競合回避、native実装の取得・解放方式は未立証。

GPU観測は既知LoadImage/StoreImage/MoveImageおよびAddPrim経路。全raw GPU/DMA writerの網羅とは主張しない。117 captureの非対象画素不変はsampled evidenceである。

## 再計算と公開境界

- `python -B analyze_runtime.py BASELINE_PRIVATE_DIR CANDIDATE_PRIVATE_DIR --output NEW_JSON`
- 同じ引数で`-O`解析も同一JSON。通常/`-O`のsynthetic・入力形状・出力拒否testsは各9件合格。
- 公開runner/observerは成功runに使ったものとbyte同一。各runの元入力hashを事前/事後に照合した。
- 公開候補はこのreport、自作runner/observer/解析/tests、単一数値/hash evidence、manifest/checksumのみ。
- 原EXE/disc、展開素材、palette/map配列、台詞、画面、RAM、card、event列、primitive列、起動失敗rawはprivateに保持し、公開物に含めない。

`run_runtime.py`の再実行には既存の固定private入力配置と、容量検査で生成済みのhash固定素材が必要。新規install・原本patch・配布用ROM生成を行うtoolではない。

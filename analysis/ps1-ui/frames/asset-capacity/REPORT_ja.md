# 会話枠2 assetの容量・契約検査

## 判定

**測定した固定配置はin-place不成立。mapは収まるが、atlasは417 bytes超過する。さらにbank11のraw mapは既存の通常map経路を保たない。** 圧縮容量と所有権・表示経路を別々に判定した。原EXEを変更せず、game run・install・GitHub/Drive書込みはしていない。

候補はFの23 tileを第3次loaderの転送範囲内のzero slot259..281へ置き、元の全nonzero tileと11 palette bankを同indexで維持、Fの1 bankを末尾bank11へ追加するもの。選択23 slots以外の489 tilesと512-byte補助領域も不変。zero slots自体の736 bytesは変更するため、「元atlasの全byte不変」とは主張しない。

## 元record境界と最短圧縮

| 対象 | 元stream | 自作encoder | 元境界内budget | 判定 |
|---|---:|---:|---:|---|
| 元atlasを同一出力に再圧縮 | 3,932 | 3,887 | 3,936 | 49 bytes余る |
| F23tile＋bank11追加atlas | ― | 4,353 | 3,936 | **417 bytes超過** |
| F23tile＋既存bank7置換atlas | ― | 4,354 | 3,936 | **418 bytes超過** |
| 元resource0 map | 174 | 174 | 174 | 同長 |
| F remap map、bank11/7/5各案 | ― | 各87 | 174 | 各87 bytes余る |

- atlas headerは`8003703C`、streamは`80037040..80037F9C`。その後4 zero bytes、次の独立font pointerが`80037FA0`、font dataは`80037FA4`。したがって隣の構造を侵さない最大spanはheader込み3,940 bytes、streamは3,936 bytes。これは隣接境界からの上限で、長さ付きallocator metadataを発見した意味ではない。実消費3,932 bytesだけを厳守すれば超過は421 bytesになる。
- resource0 headerは`8004DFA4`、streamは`8004DFA8..8004E056`。次resource headerが直ちに`8004E056`から始まる。paddingなし、header込み178 bytes。
- map側の87 bytes余剰は離れたrecordにある。atlasの超過を自動で吸収しない。
- encoderはliteral、短距離2..5、長距離3..9、拡張長2..256、終端を実装。offset windowは256/8,192 bytes。各位置の距離class別最長一致を求め、全有効長とcontrol残bitの8状態を最短parseする。したがって**この同一decoded出力**を別のparseでさらに417 bytes縮める余地はない。
- tile順・配置の全組合せを最適化した証拠ではない。他配置を含む普遍的不可能性は主張しない。この固定候補を使うならatlas再配置とpointer変更、または別素材upload等の設計が要る。新loaderが必ず必要とは限らない。

全7出力について既存独立reviewerの別decoderで完全roundtripし、消費長も一致。原atlas/mapは同decoderで元streamを再照合した。privateにのみ試作asset byteを置き、ROMは生成していない。

## Palette / rendererの契約

- loader `8006A360..3A8`はheaderの16-bit palette word数を読み、変換loopはword数、透明化loopはword数÷16、copyはword数×2 bytes。11 bank固定のloop上限はない。176→192 wordsはこの処理の表現範囲内。
- destinationは`*8013BD24 + 0x1200`、初期baseは`8019C000`。元copyはoffset`1200..135F`、追加後は`1200..137F`。row489の末尾`1400`より手前で、直後の既知loader writeは`1400`から。通常の16KiB palette uploadとfadeの先頭8KiB copybackもbank11の範囲を含む。**backing内に収まることとbank11の専有権は別**。
- 32-byte palette増加はpixel startを`801D0364`→`801D0384`へずらす。tile converterは固定32KiBを読み/copybackするため、終端も`801D8364`→`801D8384`へ伸びる。この追加末尾32 bytesのownerは未立証。元decoder自体にもoutput上限はないため、headerの表現範囲だけで安全としない。
- rendererのCLUT tableは16 handlesだが、F5 map copy `80070844..864`はcell bit15で通常mapと追加mapを分ける。bank11はbit15が1なのでlayer+`1130`側へ書かれる。
- 既存initial、可視f480/f1680、finalの4 captureを再読。両layerの追加map pointerはそれぞれ`801EF740`/`801EEE80`、追加map描画gate（layer+`1138` bit2）は全て0。`800713B4..3C4`はgate0なら追加map描画をskipする。単なるbank11追加/remapで元会話表示を維持するとは言えない。
- 代案の「logical bank5〜7のhandleをphysical bank11へ向ける限定変更」は旧physical11 banksを残せるが、handle共有consumerの確認と変更が必要。「追加map gateを有効化」は描画順・文字/旧mapとの重なりが未検証。「既存duplicate bank7をF色に変更」は元11bank保持条件を満たさず、圧縮も418 bytes超過。どれも採用済みではない。

## 共有・consumer条件

- 259..281は71 static resource mapのunion外、元zero、loader所有0..447内。既知直接spriteのtile223とも離れている。ただし動的writer、他phase、直接sprite全経路を網羅しておらず、永久freeとはしない。
- template pointer table `80034048..800341F4`の107 entry（最初の参照先直前まで）と参照先範囲を限定走査。literal byte pattern `F5 00`はtemplate4/5の2件のみ。この2件は既存検査でもopcodeと確認済み。他templateにresource0の固定consumerは今回発見しなかった。
- `F5 FF`という動的resource候補も1件ある。これは全opcode parserではなく限定pattern scan。table外script・動的引数・直接callを排除していないため、**resource0 global差替えの排他性は未証明**。template4/5限定dispatchとglobal map差替えは別案として扱う。

## 再現・公開範囲

`python -B inspect_capacity.py THIRD_EXE F_EXE --independent-review REVIEW_BOUNDARIES_PY --existing-trace EXISTING_TRACE_DIR --output NEW_JSON`

独立decoderは既存`review-title-frames/review_boundaries.py`のhash固定版を渡す。任意で`--private-artifacts NEW_PRIVATE_DIRECTORY`を指定すると、原/候補decoded・compressedをfresh private directoryへ出す。既存ファイルには上書きしない。

通常/`-O`で数値/hash JSONはbyte一致。synthetic 9 testsが各合格し、二値列長0..8の511件は独立token graphによる最小byte数と一致、最長一致の別走査、control境界、重複copy、距離256/8,192、長さ256、入力不正、出力上限、identity、出力aliasを検査した。

公開候補はmanifestの自作source/tests・数値/hash evidence・本reportだけ。元asset、palette/map配列、試作byte、RAM、画像、台詞は含めない。所有権、全話、移植成功、実機や統合回帰の合格報告ではない。

# 上下の顔付き会話枠: 共有と寿命の限定確認

## 判定

**恒久的な同index tile・bank0上書きは除外する。専用slotの所有権も、安全な退避/復元hookも未立証。今回は実装へ進めるための具体的な未解明境界までを確定した。**

対象は第3次PS1単品版のtemplate4/5のみ。原版の既存自然到達snapshotから、使い捨てcardで1本だけ観測した。上枠→下枠→顔交代→両枠が閉じる、まで正常到達。CPU/RAM patchはなく、原disc・snapshot・旧cardのhashは不変。Fはstatic参照のみ。新しい場面の操作、全atlas移植、ROM改造はしていない。

## 接続できる最小単位

視覚資源の最小候補は、**Fの23 tiles（736 bytes）＋1 CLUT bank（16 words/32 bytes）＋40×8 remap（640 bytes、元形式なら16-byte header付き656 bytes）**。template4/5への限定dispatchと寿命管理が別に要る。単にresource0全体を入れ替えても、呼出し元の限定にはならない。

- template4/5の配置・制御30 bytesは両版で同一。顔/文字座標や台詞を変更する必要はない。
- interpreter `80071720` → F5 `8007043C` → resource解決 `80070724..738` → map copy `800707F8..880` が選択的なmap接続候補。
- 元セルにlayer field `UI+0x1134`のlow16が加算されるため、raw mapのremapだけで全経路のbank選択を決め打ちしない。
- runtimeで上下が同時に表示される。片方が閉じた時点で共有素材を復元すると他方が壊れる。両layerと残存描画queueの寿命が必要。

### A. 専用resource/割当を追加する案

mapの局所dispatch、loader `8006A324`、共通CLUT table `UI+0x244`は接続点になる。しかし現在のtexture page・palette arenaは固定配置であり、**容量を広げればよいheap allocatorは同定されていない**。追加tile/CLUTの所有、VRAM page選択、毎更新palette転送、fade backing storeとの整合を先に設計する必要がある。23 tileと1 bankの空きを今回証明したわけではない。

### B. 会話scopeで退避・差替え・復元する案

最初のtemplate4/5表示前に必要資源を保持し、両枠の非表示とGPU queueの消費を確認後に戻す候補。元atlas/CLUTには他利用者がいるので、そのscope中の同時利用者を排除できることが前提となる。VRAMだけでなくpalette RAMとfade用の退避元を扱う必要がある。今回のtraceは原版の寿命観測であり、**安全な取得点・解放点を実装可能なhookとして確定していない**。全atlas退避/上書きを推奨する結論ではない。

## 容量・共有・owner

- 圧縮atlas record `8003703C`を一時buffer `801D0000`へ展開。格納は512 tiles、176 palette words（11 banks）、512-byte補助領域。
- loaderの実転送はVRAM `(960,256,64 words,112 rows)`、14,336 bytes、**tile0..447**。格納512個を全部転送しない。rendererは8-bit UVであり、low12だから4096独立slotsあるとは解釈できない。
- palette pointerのEXE初期値は `*8013BD24=8019C000`。loaderは `base+0x1200`へ176 wordsをコピーする。今回の実測も `8019D200`。確保/解放APIと全phaseのpointer ownerは未同定。
- UI initializer `80086F78`（別phase同型 `800A5E04`）は共通CLUT tableに16 banks（VRAM row489）を設定する。上下別のtableではない。
- font画素は別bufferだが、font spriteは**同じrow489のbank3 / CLUT 0x7A43**を使う。原命令 `80086FF4..80087010` → `8008715C..168`, `800871A4..1B0`。mapにbank3参照がないことは空きの証拠にならない。
- portraitは別row490/491。40×40、下 `(8,164), CLUT 0x7A80`、上 `(8,20), CLUT 0x7AC0`を両double bufferで実測。
- 71 static table entries（70 unique records、63/69 alias）について、Fの23 tilesの**各々**に他entryの参照がある。別命題として、他70 entriesの**各々**もF23tile集合と交差し、bank0をnonzero tileで使う。
- F tile23個すべてが第3次同index画素と相違。全透明/skip tile0の例外なし。F tile16/23の透明pixelは各3、他21tileは64/64 nonzero。第3次同index23個は64/64 nonzero。

| F tile | 他entry / unique record | F nonzero pixels / 64 |
|---:|---:|---:|
| 1 | 65 / 64 | 64 |
| 2, 3, 4 | 各69 / 68 | 各64 |
| 5 | 32 / 32 | 64 |
| 6, 7 | 各68 / 67 | 各64 |
| 8 | 70 / 69 | 64 |
| 9 | 33 / 33 | 64 |
| 10, 36 | 各69 / 68 | 各64 |
| 11, 12 | 各23 / 23 | 各64 |
| 14, 15 | 各24 / 24 | 各64 |
| 16 | 23 / 23 | 61 |
| 17, 20, 21, 28 | 各1 / 1 | 各64 |
| 18 | 6 / 6 | 64 |
| 19 | 22 / 22 | 64 |
| 23 | 1 / 1 | 61 |

このtable外の動的map・直接sprite・overlayは網羅していない。原画素がzeroのslotも永久freeとは扱わない。

## 1本のruntimeで確定した寿命

- snapshot後f413で上template5、f468で下template4。activeをVSyncで初観測したのはそれぞれf414/f469。
- 16回のresource0 map copy、10回のportrait setup。下のportrait CLUTはsample間で5 hash、上は2 hash。a3は再使用buffer pointerなのでcharacter IDとして数えない。private画像も顔交代と両枠closeを目視した。
- face変更中も枠mapと、sampleした元176-word paletteは一致。閉じる処理はf1801/1802でlayer表示flagを解除し、map内容は残す。素材の解放/復元は観測しない。
- 通常描画の `80068E64` → LoadImageは `(0,480,256,32)`をpalette RAM `8019C000`から反復転送する。全体で1,656回、上枠可視期間1,388 VSync中1,364回。**VRAMだけのCLUT変更は次の共通転送で上書きされる**。全VSync転送という意味ではない。
- 前後fadeはrow489にも書く。`800E5938..5944`と`800E57DC..57E8`は `801DE000..801E0000`からpalette arenaへ8KiBをcopy backし、`800E7E44`は256 halfwordsずつ変換する。現在のpalette行だけを一度変更しても寿命は完結しない。
- atlas0..447へのLoadImage/StoreImage/MoveImageと初期loader呼出しはこの区間で0。**初期uploadはsnapshot以前であり、cold bootを実測した証拠ではない**。
- close後120 VSyncだけ観測。f1911に別caller `8008BBA0`から `(960,368,64,16)`へ転送。これは同pageのtile448..511相当であり、atlas格納末尾がzeroでも別ownerが使う具体例。
- f1922で終了。GPU API3箇所のtraceであり、任意のraw GPU/DMA writerを網羅した主張はしない。次場面の操作・新runはなし。

## 再計算・公開範囲

`python -B inspect_lifetime.py THIRD_EXE F_EXE PRIVATE_TRACE_DIR --output NEW_JSON`

通常/`-O`で同一結果。`python -B [-O] -m unittest discover -s . -p 'test_*.py'`は各9 tests。identity拒否、短い入力、不正back-reference、上限、出力alias/上書き拒否、geometry、runner入力範囲を確認した。既存初期検査も再計算し320 map cells、176 palette words、5,888外周pixel一致。

同梱observerは実行したものとbyte同一。runnerは実行後に固定入力hashと固定scheduleの拒否gateを追加した配布版で、追加版のemulator再実行はしていない。実行済みrunnerはprivateに残す。observer自身のcontroller scheduleはtraceに記録され、run.jsonのactions=[]はCLI追加actionがないことを示す。

公開は自作observer/runner/解析/tests、単一数値/hash結果、本report、manifest/checksumだけ。元EXE・展開素材・palette値配列・map配列・台詞・画像・RAM・snapshot・card・event列は含めない。移植成功、全話、実機、他変更との統合回帰は未検証。

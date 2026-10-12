# PS1 第3次 → F: 顔付き会話フレームの限定同定

## 結果

**上下の顔付き会話枠は、同じ40×8タイルのresource 0を異なる位置へ配置する構成。Fも対応templateが同一で、枠・顔・文字の配置契約を保った選択移植が有力になった。** まだ改造・F実行・移植試験はしていない。

第3次の原枠をEXE内resourceとpaletteからメモリ内で再構成した結果、既存map会話captureの外周不透明5,888画素がRGB555で完全一致した。既存RAMの枠320セルとpalette176 wordsも一致。単に似た画像や文字列を見つけた段階ではない。

## 確定した代表2 templateと素材

- 第3次: SLPS-02530、EXE SHA-256 `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。
- F: SLPS-01727、EXE SHA-256 `8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d`。既存確認済み入力と再照合された復元物を使用。
- 第3次template 4/5: `80035370` / `8003538E`。対応するFは `80034F0B` / `80034F29`。それぞれ30-byteの制御templateが完全一致し、台詞本文ではない。
- 枠の原点はtile `(0,19)` / `(0,1)`、pixel `(0,152)` / `(0,8)`。いずれも320×64。文字開始はtile `(7,20)` / `(7,2)`、pixel `(56,160)` / `(56,16)`。
- 共通resource 0の自己相対tableは第3次 `80036EA8`、F `80036A18`。圧縮recordは第3次 `8004DFA4`、F `8004D8B4`。各record+4から展開すると656 bytes、16-byte headerの後ろに40×8の16-bit tilemap。
- 第3次map会話のRAM `801545F8` にある320セルがresource 0と完全一致。上ブリーフィングは既存run03 frame600を目視し、同じ大きさ・上配置を確認した。上側handlerの新規実行traceまでは採っていない。

素材はtilemapだけでは完結しない。`bk01` atlasの圧縮recordは第3次 `8003703C`、F `80036BAC`。第3次は176 palette words、Fは80。両者とも512-byte補助領域と16,384-byteの4bppタイル画素を持つ。初期loaderは共通のVRAM転送矩形 `(960,256,64 words,112 rows)` を設定する。

## Fとの差と優先候補

1. **resource 0＋Fが実際に使うtile/CLUTの選択移植**
   - 枠mapは320セル中290セルが異なる。
   - Fは23種類のtile、palette bank 0を使用。第3次は57種類、bank 0/2/4。
   - Fが参照する23 tileの同index画素は第3次と23/23不一致。Fが使う16色indexのうち透過slot 0以外の15色もすべて不一致。
   - よって既存第3次atlas/CLUTを残してmapだけを置く方法ではFの絵柄を再現しない。選択tileとpaletteを対応付ける必要がある。
   - 未使用slot、他画面の同index参照、palette共有は未調査。元atlas全体の上書きや「23 tile分が空いている」との判断はしない。
2. **共通window描画への接続**
   - 描画の共通性は同定済み。今回の実素材一致は顔付き会話2 templateに限定。
   - 他の通常menu等も同じresource 0を使うとは未確定。共用atlas/CLUTの利用者を追加確認してから適用範囲を増やす。
3. **個別枠**
   - 戦闘専用枠、intermission、機体/人物能力、選択肢・確認枠の個別素材/所有者は未同定。全画面探索は行っていない。

## 接続制約

- 共通template interpreter `80071720` → F5 handler `8007043C` → resource解決/展開 `80070724..80070738` → tilemap copy `800707F8..80070880`。
- `8007124C` は40×28のtilemapを8×8 spriteへ組み立てる。cellのlow12がtile index、high4がpalette bank。`8006E41C` が2 layerを描画queueへ接続する。UI base `80153798`、layer stride `0xED4`、内部map offset `0x870`。
- 第3次の既存会話RAMには顔spriteが別にあり、座標 `(8,164)`、40×40、CLUT `0x7A80`。枠atlasのpalette tableとは別参照。`80074818` → `8006EAC8` は顔と会話を接続する優先観測候補だが、新しい実行traceでcaller引数は未観測。
- 上側の顔座標 `(8,20)` は同じsetupの静的候補。下側の `(8,164)` ほど強い当該captureの実測証拠はない。
- 原font pointerは既存RAMで `80037FA4`、文字raster bufferは `801D4A80`。字体と台詞は置換対象に含めない。frame用tile/CLUTが他のiconと共用かは未検証。
- 枠mapの展開temporaryは `801C0000`、atlas初期展開temporaryは `801D0000`、palette copy先は動的base+`0x1200`（今回 `8019D200`）。これらを新規常駐用の空きRAMとは扱わない。既存phase/save関連観測にも重複域の別使用がある。
- 座標、文字clip/描画順、透過slot 0、paletteのbit15処理、double-buffer選択、load直後のtexture再転送を保つ必要がある。同寸法でもload寿命・他画面副作用の互換性合格にはならない。

## 次に必要な最小観測

代表範囲を広げず、原第3次の上会話開始→顔交代→下会話開始→閉じる、の1往復でよい。

1. `80074818` / `8006EAC8` の引数、template index、選択layerを記録し、顔と文字原点を確定する。
2. `8006A324` / `80070738` / `8007124C` の到達と、対象VRAM upload・CLUT・sprite送出を観測。map開始/閉じる境界を含め再loadと再使用を確認する。
3. F側の同じ代表顔付き会話で枠の見た目、透過、顔/文字との重なりを確認する。現時点のFはstatic比較のみ。
4. 選択移植の前に、23 tileとbank0を既存領域へそのまま上書きせずに済む割当、または限定scopeでの切替/復元方法を決める。その後に既存UIとの共有範囲を調べる。

今回の終了点は原素材・描画方式・候補と制約の同定。ROM変更、新規game実行、本人save変更、新install、GitHub変更は行っていない。

## 再現と公開範囲

`inspect_frames.py THIRD_EXE F_EXE EXISTING_RAM EXISTING_PIXELS --output NEW_JSON`。
入力4点をhash/size固定し、展開input/output量を制限。出力は新規fileのみ、同path/symlink/hardlinkの原入力aliasを拒否し、出力前に入力不変を再確認する。

`python -B -m unittest discover -s . -p 'test_*.py'` と `python -B -O -m unittest discover -s . -p 'test_*.py'` は各7 tests合格。literal/終端、短い入力、無効back-reference、量の上限、入力違い、output alias、既存output上書き拒否、pixel差検出を含む。

公開allowlistは自作source、検査結果の数値/hash、この説明と出典だけ。原EXE、展開atlas/tilemap/palette、画面、台詞、RAM、save、私的pathは含めない。

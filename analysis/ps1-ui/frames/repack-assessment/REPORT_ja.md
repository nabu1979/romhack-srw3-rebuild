# 元UI pool内の再圧縮・再配置

## 判定

**resource0をF版へ置換する固定候補なら、同じ外側範囲内へ収まり67 bytes残る。元resource0も保持する通常record形式では111 bytes不足する。** 静的な容量成立だけで、常設・native移植の成功判定ではない。

- 全70 unique mapを同decoded byteへ再圧縮：315 bytes削減
- resource16/17は元のheader込み88 bytesが完全一致。最短圧縮後の同一record85 bytesを1件へまとめる：85 bytes削減
- resource0の元stream174 bytesをF remap87 bytesへ置換：87 bytes削減
- 合計487 bytes削減。F atlasのstream4,354 bytesとfont pointer alignmentにより必要な増加は420 bytes。差し引き67 bytes
- 元resource0の178-byte recordも追加保持すると、67−178＝−111 bytes。条件付き表示に必要なfallbackを自動的に維持できた、とは言えない

## 厳格な境界

元atlas header `8003703C`から、最終map stream終端exclusive `800506EF`まで104,115 bytesだけを使用。最後の1-byte zero paddingは使わず、次の独立pointer `800506F0 → 800506F4`も不変とする。後者のloaderは`8006AF34/38`。

元fontは `80037FA4..8004DFA4` の90,112 bytes（`0x16000`）を全て保持。glyph32-byte strideなら2,816 slots相当だが、rendererにindex上限checkはなく、この数を全callerの安全な文字数とはみなさない。glyph index×32の参照は`8006F7C0..7C8`、fontを保持するUI+`0x24`は`80086FC8`/`800A5E54`で設定される。

map tableは`80036EA8..80036FC4`の71 entries。70 unique recordsは全て隙間なく接続。既存63/69 aliasを維持し、新たに16/17を同じrecordへ向ける。原最終record70は`80050663`、stream136 bytes、終端`800506EF`。未知gapや末尾外を空きと数えていない。

## 試作配置と更新項目

- atlas header：`8003703C`を維持
- atlas stream：`80037040..80038142`（4,354 bytes）、その後2-byte alignment
- font pointer word：旧`80037FA0` → 新`80038144`
- word内のfont pointer値：旧`80037FA4` → 新`80038148`
- rawfont：`80038148..8004E148`、90,112 bytes完全一致
- maps：`8004E148..800506AC`、69 unique records
- 残り`800506AC..800506EF`の67 bytesは原位置のbyteをそのまま残す。一般的なfree領域とは認定しない

atlas pointer `80037038`とそのloaderは変更不要。font word移動は低16bitのsigned境界を跨ぐため、`80086F94/98`と`800A5E20/24`の両LUI/LW pairを更新する。上位即値は`8003→8004`、LW即値は`7FA0→8144`（signed −`7EBC`）。lowだけの変更は誤った住所を読む。ORIの非符号付き連結とは別計算で検査した。

map tableの71解決結果を作り直し、実値が変わる70 wordsを更新する。index44だけ新旧targetが偶然一致。各wordは `new record address − entry address`。table自身とabsolute anchor `80036EA4`は不変。

全入力hash、元所有subranges、全71 table旧→新解決表、4 code word更新、signed carry負対照は`relocation_recipe.json`に固定。lowだけを変えた負対照は`80028144`を指し、正解より`0x10000`小さい。private試作はasset poolだけと数値のrelocation plan。ROM全体、table/codeの実patch、常設版は生成していない。pool SHA-256は `ff45ce1ef138ca3e56510ddb9a2eaaa5711044ec698382835d5f397fa01c32d8`。

## decoded保持と限界

元nonzero tiles、選択259..281以外の489 tiles、font全byte、resource1..70の全decoded byte、atlas補助領域とbank7以外のpaletteを保持。F23 tilesは元zero slots259..281へ追加し、bank7とresource0は変更する。元atlas全byteや元11 palette banksを保持する候補ではない。

元70 unique map、再圧縮map、候補71 logical maps、元/候補atlasを独立decoderでも照合。候補のresource0のみF版、それ以外の70 logical entriesは元decoded出力と完全一致。通常/`-O`でevidence、private pool、pointer planがbyte一致。synthetic10 testsは両modeで合格。

原画像の限定走査では、同registerを上書きするまでの12/64命令windowで、atlas・次構造・map table・font2件の計5 LUI/load pairsを検出。外側のabsolute-pointer byte patternも照合した。control-flow解析、外部overlay、特殊な計算参照の網羅証明ではない。dedupはresource17のpointer identityも変える。住所変更consumerの安全性、resource0排他性、bank7/zero tileの寿命、conditional dispatch、bounded実行比較は次条件として残る。

## 追加のprefix確認（今回不採用・未実装）

F5既知経路ではresolver `800697BC..7F4`はself-relative table wordだけを読み、`80070734`が無条件に4を加え、`80070738`からdecoder `80054538`へstreamを渡す。decoder全文は入力より前を読まず、物理prefix `sc01`も検査しない。後段が読むdecoded map headerは別物。

この限定経路だけなら各table targetを`stream start−4`へ向け、物理prefixを前stream末尾と重ねる配置は理論上矛盾しない。元/F両resource0を含む70 streamsで最初のprefixだけ残すなら最大276 bytes減り、111-byte不足に対して165 bytes残る計算。ただし既存probeの全record `sc01`契約を壊し、未知consumer/format互換は未立証。**prefix削除やこの案のcandidate生成は行っていない。** 他領域探索へは広げない。

## 再現・公開範囲

`python -B assess_repack.py THIRD_EXE F_EXE --codec-source ../asset-capacity/codec.py --independent-review REVIEW_BOUNDARIES_PY --output NEW_JSON [--private-artifacts NEW_PRIVATE_DIR]`

`python -B inspect_references.py THIRD_EXE --output NEW_REFERENCE_JSON`

`python -B -m unittest discover -s . -p test_repack.py`

codecと独立decoderはhash固定。出力はfresh fileのみ。原EXE・入力sourceの不変を照合する。公開対象は自作source/tests、少量の住所・数値・hash、report、manifestだけ。asset、font/glyph、palette/map配列、private pool、画像、台詞は含めない。game run、install、外部書込み、原本変更なし。

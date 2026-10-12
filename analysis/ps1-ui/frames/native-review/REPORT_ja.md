# F風会話枠 native候補の独立監査

## 結論

**限定合格。** 固定した1候補EXE/BINと、既存の自然cold boot 1 runについて、変換内容・記録済み表示・比較条件を独立に再検証した。新game run、原本変更、外部送信は行っていない。導入テロップnativeとは未統合であり、他場面・実機・全consumerの安全性を示すものではない。

native/RAM先行成功candidate間の全119 sampled capture（定期採取117＋initial/final、8,834,560画素）と全34,760 primitiveは完全一致。元F EXEから直接再展開した全active 182枠の不透明外周1,070,524画素も不一致0。1枚の良好captureだけで全体を合格にはしていない。

## 独立性と固定入力

- `audit_native.py` はnative builder/analyzer/encoderをimportしない。別のbounded LZ decoder、元Fからのtile/palette再構成、whole EXE/table/画素/trace比較で判定した。
- `audit_disc.py` はproducer helperをimportせず、全raw sector比較、bitwise EDC、GF(256) Reed–Solomonの2 syndromeで検査する。
- 最終producer sourceをchecksum manifestで固定した後、producer解析・final-source reconstructionも通常／`-O`で再実行。公開evidenceと一致した。ただし独立判定の代用にはしていない。
- native側1,958入力fileを前後hash照合し不変。disc側7入力も変化なし。privateデータへの監査書込みなし。
- 固定producer checksum manifest SHA-256: `960916b3a404446e33f6f6aa3eb07e477c12a78c670944f4ca3dee1ca646cdf6`
- 候補EXE: `b47a154ec02b8098fee1c12a8982e4f25ebfe7d4b0344168c55e97504dcb07c4`
- 候補BIN: `fb54a8bb0980ef589ee3bbb5fcebd6e630ddcada051e0bc1f16ae227ded76160`

## 既存形式の変換

固定relocation recipeを原EXE／F原本と照合した。EXEは1,230,848 bytesのまま、PS-X EXE headerも不変。変更69,682 bytesは所有済みpool、相対tableの70 word、font loadの4命令の範囲だけに収まる。

- rawfont 90,112 bytesを全比較。不一致0。pointer slot `80038144`、font先頭 `80038148`
- 2組のLUI/LWについて符号付き下位即値のcarryを再計算し、slotへの実効住所を確認
- 全71 logical mapを実際の新EXE pointerからdecode。resource1〜70のdecoded bytesは原版と同一
- resource16/17は元decoded内容が完全同一のdedup、63/69は既存aliasを保持。69 unique recordは連続し、終端 `800506AC`
- 元Fの23 tileを259〜281へ移しbank7を置換するatlas／resource0を原本から独立再構成し、新EXEのdecoded内容と一致
- 元から非zeroだったtile、選択外489 tile、他palette／auxは保持。pool末尾67 bytes、owner外EXE byteは不変

## private BIN／sector

全246,255 raw sectors、各disc 579,191,760 bytesを照合。変更は実EXE差分から算出した49 sectorsだけ。ISOのSLPS_025.30（LBA230042、601 sectors）から復元した全EXEがstandalone候補と一致する。

変更内訳はpayload 69,682、EDC 195、ECC P 7,815、ECC Q 4,813 bytes。header／subheaderは差0。変更49 sectorsの原／候補双方、計98 sectorsについてEDCと13,524 RS codewordsを独立検証した。未変更sectorはraw byte全一致であり、disc全sectorを新規mastering検査したとは主張しない。

ISO 25 entries／24 filesとextent、他file、CUEは不変。pregap150 sectors、audio13,500 sectorsも全一致。EXEはlogical block境界で終わるため実file paddingは0 bytes。padding検出器は別のsynthetic短縮extent負対照で検証した。

## 自然cold bootと限定表示

固定runnerはprivate CUEを`-iso`で起動し、`-no-fastboot`を使用。`-exec`はread-only Lua観測用で、外部game EXEの差込みではない。observerはconst RAM pointer、read API、breakpoint/VSync観測とpad操作を用いる。固定sourceとrun記録を照合し、外部EXE・snapshot復元・PC/GPR/RAM注入がない構成を確認した。

EXE entry時保存のpayload 1,228,800 bytesがdisc候補と全一致。atlasは自然decode 2回、自然GPU upload 2回とも独立再構成atlasと一致。rawfontはinitial/final RAM内でも90,112 bytes一致。resource0自然decode16回と実layer mapコピーが候補と一致する。観測された非target map decodeは0件であり、未観測consumerの安全性を示さない。

upper/lower・顔進行後、両枠closeはf10202、finalはf10322。120 VSyncの閉状態を確認し、close後の押下はない。10回のportrait setupを観測した。

原版比較では24,520 primitiveが完全同一、残り10,240件は会話枠spriteのUV/CLUT部分のみ変更。nativeとRAM先行candidateは全34,760件がframe、caller、pointer、length、payloadまで一致する。

## 顔・文字・周辺画素

全119組にhard gateを適用した。active顔矩形291,200画素、active枠外画素、face primitive、bank7外paletteは差0。

文字は以下を別々に確認した。

1. rawfont90,112 bytesが原版と一致
2. bank3文字sprite 5,348件が原版とframe／pointer／全payload一致
3. active会話内の文字領域（顔を除く）で、原版・nativeのどちらかがbank3非zero色を持つ画素を双方向抽出し、182,005画素が完全一致
4. U+28先captureの8192-byte bufferは全119組一致。ただし**62組は全zero、57組はnonzero**。zero組の一致だけを文字描画保持の証拠とはしない

3は色に基づく実画素比較であり、OCRや全画素へのglyph意味付けではない。変化した文字色／追加文字色を片側だけ見逃さないよう双方向で分類した。

## event差と正規化

10,091 selected control eventsでは、font／compressed-recordの名前付き住所変換とcontrollerの非同期PC sampleを分離した後、指示frame、VM、BGM、pad、state、資源／transferの各記録fieldは一致する。controller PC差は8件であり、その詳細は`audit.json`に保存した。

さらに11,806 common recordsを全比較。VSync callbackが採取したPC差は合計685件（controller 8、state_change 673、progress 3、map_change 1）。全体には12種類のPC住所が現れる。controller f8715は`800FCE70 → 800FCFD4`で、controllerの多くは`800FD010 ↔ 800FD058`。**命令単位lockstepや全PC一致は主張しない。** 上記4種のcallbackの`pc`だけを除外し、その他field差は0だった。同期breakpointのPCは比較対象のまま。

native専用16件のmap検証、3件のmenu観測、observer開始メタをcommon集合から除外。atlas観測のkind／loader／pixelbase、注入版のchanged_bytes／write_bytesは明示した観測メタとして扱う。font／record以外の同じ数値を無差別に置換していない。

## 負対照と再実行

独立native側23件とdisc側9件、計32件の決定的負対照を各モードで検出。顔・外周・文字の1画素破壊、良好1枚＋破壊118枚、1pointer、owner外1byte、signed carry欠落（recipeも同時改変）、VM差、同期PC差、未宣言sector、payload／header／EDC／P／Q破壊等を含む。変異rawはmemory内だけで作成した。

独立synthetic12 testsは通常／`-O`とも合格。独立native/disc evidenceは通常／`-O`でbyte一致。固定producerの18 synthetic tests、9実データ負対照、再解析／再構成も再実行して合格。producerの一時test先だけをmemory内でreview privateへ切り替え、source自体は変更していない。

再現例（出力は未存在のreview/private内の名前を使う）：

- `python -B frames/native-review/public/audit_native.py --output frames/native-review/private/recheck-native.json`
- `python -B frames/native-review/public/audit_disc.py --output frames/native-review/private/recheck-disc.json`
- `python -B frames/native-review/public/test_audit.py`

## 未証明の範囲

menu f4800／5355／5390はnative候補側3枚だけの観測。原版とのmatched visual比較はない。このmenu窓の既知AddPrim hook観測は0件であり、それを「bank7参照が安全」とする証拠にはしない。resource0／bank7は起動直後からglobal変更で、RAM案の条件付き適用とは異なる。

全scene、長期lifetime、未hookのGPU/DMA writer、skip経路、実機、導入テロップnative統合は未証明。結論は保存された1cold bootの固定候補に限定する。publicには自作監査source、数値、住所、hash、reportのみ。ROM、EXE、差分raw、画素、font、map、palette、RAM、trace、memory cardは含めない。

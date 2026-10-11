# SFC 第3次: 保存・作業・表示levelと成長stepの接続

## 結論

今回確認した有効な未フラグのlevel経路では、次の値は同じで、**±1変換はない**。

```text
通常保存payloadのlevel
  = roster level byte ($10EE + 2*r)
  = 一時level byte (DP $13)
  = 成長増分のstep数 (DP $06)
  = working level byte ($1587 + slot_offset)
  = UIの「レベル」欄の表示値
```

原命令をつないだ小さなbsnes試験は8/8件一致。raw1は表示「1」で、成長stepも1。SFCのbaseはこのconsumer上ではstep0の値であり、表示level1の能力は最初の増分を加えた値になる。

したがって、PS1側の成長が「明示level Lに対しL−1回」を使うという別の証拠と比較する場合、**SFCの表示levelを一律にL+1へ変換してはいけない**。同じ表示level Lを対応させた上で、baseの意味と増分列の開始位置を合わせる必要がある。

## 入力と範囲

対象ROM: 1,572,864 byte、SHA-256 `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`。以下はこのrevision専用。元ROM・既存成果は変更していない。

- 独立実行したraw値: 0,1,2,9,10,50,98,99
- 0は「加算なし」の人工境界。通常プレイでlevel0が成立するという主張ではない
- UI modelの検証domainは2桁に収まる0〜99。この試験だけでゲーム全体の最高levelを証明しない
- SRAMの保存／読込みは静的consumer確認。実セーブ処理は実行していない
- 経験値の獲得・level up・全シナリオ初期化・全プレイには拡張していない

## 1. 通常保存payloadとroster

CPU `$00B0F8–00B137` は、CPU `$00B138` の24bit pointer tableから保存先を選ぶ。確認した3pointerは `$700329/$700620/$700917`。

M8のcopy loop `$00B119–00B12F` は、WRAM `$001000+X` の1byteをそのまま保存先+Xへ書き、Xが02F5hになるまで進む。payloadは `$1000..$12F4` の02F5h bytes。その後にchecksumを書き込む。levelに対する加減算はない。

逆方向のCPU `$00B141–00B16F` は同じpointer tableから選び、保存先+Yのbyteを `$001000+X` へ無変換copyする。

roster entryはword `$10ED+2*r`。low byteがpilot ID、high byte `$10EE+2*r` がこの経路のlevelを含む。従って通常slot内の対応位置は `slot_base + EEh + 2*r`。r=0では `$700417/$70070E/$700A05`。

working `$1587` はこの通常payloadの範囲外。ただし別の大型snapshot consumer `$00B07F/$00B0A9` は `$1000..$1D05` をcopyし、rosterとworkingの両方を含む。「workingは一切保存されない」という一般化はしない。

## 2. roster → 成長caller → working

CPU `$00A547–00A589`:

|CPU|原処理|意味|
|---|---|---|
|00A547|LDA $10ED,Y|rosterのpilot/level word|
|00A54A|STA $12|DP12=pilot、DP13=level|
|00A551|JSL $00A6BE|5能力の成長dispatch|
|00A585|LDA $12|同じpilot/level word|
|00A587|STA $1586,X|working1586=pilot、1587=level|

成長dispatchのCPU `$00A6C9–00A6CE` は `LDA $13; AND #$00FF; STA $06`。減算も増算も挟まない。各能力を処理する `$00A669` はこのstep数を使い、0なら加算なし、1なら最初の上位nibble増分を1つ加える。既存の[成長資料](../REPORT_ja.md)・[独立実行](../core-runtime/REPORT_ja.md)を再利用した。

### roster high byteのbit7に注意

CPU `$01AAC0–01AAC5` はこのbyteへAND7Fh、`$01AAE4–01AAE9` はORA80hを行う。bit7には別flag用途があり、今回は名称を付けない。

有効候補を作る経路では `$01F8FE` のroster word取得後、`$01F901 BEQ` / `$01F903 BMI` が空・bit7付きのentryを除外する。採用indexはWRAM `$7F7C00` を介し、選択されたwordが `$01FA11–01FA19` でworkingと成長入力へ渡る。この別経路にもlevelの±1変換はない。

従って任意の保存byteを「level129」などとして成長tableへ渡してよいという意味ではない。今回のmodelは未フラグの0〜99だけを受け付け、flag付きbyteや2桁外の入力を拒否する。bit7の全寿命や場面ごとの用途は追っていない。

## 3. working level → 表示数字

pilot詳細producer CPU `$01CB09` の中で、`$01CB23` は `LDA $1587,Y`、`$01CB26` は `JSL $00AB8B`。直読したM8 level値をそのまま十進変換器へ渡す。

`$00AB8B–00ABC8` は100と10の反復減算で桁を作り、先頭に桁数、その後に30h〜39hの数字glyphをqueueへ積む。`$00ABB3 INC A` は桁数を作る操作であり、入力levelへの+1ではない。独立実行でもこの区別を検査した。

既存の[名前/UI template接続](../name-mapping/REPORT_ja.md)により、script file `$0066F8` の `32 24 1A 7A 00` はpilot詳細producerとtext007Aを結ぶ。templateはfile `$01D005`。

- file `$01D0FC`: `DB C8 DA` = 原fontで「レベル」
- file `$01D100`: `F5 82` = 2列の数値表示consumer
- F5 handler CPU `$00CE9F` はqueueの桁数から必要な空白数を作る
- 数字fetch CPU `$00CD9E` は空白glyph00h、続いてqueue上の数字glyphを返す

原fontのレベル表記と0〜9を少量表示して視認した。raw1のglyph列は `[00,31]`（空白＋1）、raw10は `[31,30]`、raw99は `[39,39]`。数字の形そのものにもlevel+1の置換はない。

これはUI consumerの数字列までの限定実行であり、全画面・PPU表示を操作した観測ではない。font画像や元のfont byteは公開しない。

## 4. アムロ3の小例

pilot3の原名前同定は[名前資料](../name-mapping/REPORT_ja.md)で確認済み。ここでは同じrecord file `$020182` と成長descriptorを読む。

|raw / 表示 / step|操縦|命中|攻撃|反応|SP|
|---:|---:|---:|---:|---:|---:|
|0（人工境界）|35|56|16|60|70|
|1|36|59|18|62|72|
|2|38|61|21|63|74|
|10|49|84|39|77|90|
|99|198|255|244|255|255|

baseをB、nibble増分をg0,g1,…とすると、今回のSFC consumerは概念的に `SFC(L)=min(255, B+sum(g0..g[L-1]))`。L=0では和は0。native PS1の「base＋L−1回」という計算器へ接続する際は、この基準位置の違いを明示する必要がある。表示levelや保存levelの番号が1つ異なるという意味ではない。本成果は接続証拠であり、PS1の改造実装は含まない。

## 5. 独立実行・再現

`build_and_run.py` はprivate ROM copyへ自作bootstrapと明示したsinkだけを置く。

1. synthetic roster wordへpilot3とraw levelを設定
2. 原 `$00A547..A589` により5能力の成長を実行し、working levelをcopy
3. 原 `$01CB23..CB29` から十進queue生成
4. 実templateのF582 operandを原 `$00CE9F` に渡す
5. 原 `$00CD9E` を2回呼び、最終数字glyph列を捕捉

原growth routine、caller、queue、F5、数字fetchの各spanは元ROMとSHA-256一致。停止点はworking copy直後、UI decimal呼出直後、F5のtext loop復帰先。対象span内の命令は変更していない。

8入力でworking level、growth steps、5能力、数字queue、2glyph、read/write pointerの14項目を照合し、全件一致。`bsnes_results.json` にexpected/actual、出力列名、hash、patch範囲を保存。7つのPython testも成功。

```sh
python level_evidence.py --rom /path/to/owned.sfc --output evidence.json
python build_and_run.py --rom /path/to/owned.sfc --frontend /path/to/approved/game-probe --work-dir /path/to/private-level-fixture --results bsnes_results.json
python test_level_display.py --rom /path/to/owned.sfc -v
```

Python標準libraryと既存の承認済みfrontendを使用。`../sfc_rules.py` のhash gate・mapper・成長modelを再利用する。frontend sourceや既存coreの再現上の制限は[再現入口](../REPRODUCTION.md)を参照。新規導入・core rebuild・商用BIOS取得はない。1CPU、20frame、timeout30秒、自作SMP loop、固有observer無効。

公開対象は `publication_manifest.json` のallowlistのみ。private ROM、state、WRAM、画像、調査用private folderを除外する。

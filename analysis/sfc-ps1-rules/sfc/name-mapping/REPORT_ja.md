# SFC 第3次: 名前から同一対象を結ぶ最小証拠

## 結論

原ROMのID consumer、名前pointer、原font字形を結び、次の対象を確認した。能力値の類似だけで同一対象としたものではない。

|対象|SFC stat ID|名前key|名前文字列 CPU / file|stat record file|
|---|---:|---|---|---|
|アムロ レイ（full）|pilot 3|1003|06D4BA / 0354BA|020182|
|アムロ（short）|pilot 3|1103|06DBCF / 035BCF|020182|
|ガンダム|unit 39（27h）|1227|06E1D6 / 0361D6|0215DC|
|ビームサーベル|weapon 52（34h）|1334|06E8E6 / 0368E6|023485|
|ビームライフル|weapon 56（38h）|1338|06E8EE / 0368EE|0234B5|
|バルカン|weapon 362（16Ah）|146A|06F2D9 / 0372D9|0242E9|

独立bsnesで原命令の名前pointer解決6件、ガンダムの武器list生成1件、選択名に用いる18字形のbitmap転送を照合し、**25/25件一致**した。画面全体の起動・操作は行っていない。

入力は1,572,864 byteのheaderless LoROM、SHA-256 `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`。以下のaddressはこのrevision専用。CPU/fileを明示しない表の値は16進数。

## ID → 名前table → 文字列

名前keyは上位byteがcategory、下位byteがentry ID。CPU `$00C7CD–00C7F0` はcategory×3でCPU `$00D277` の24bit pointerを引き、同bank内のu16 entry pointerをID×2で引く。文字列pointerはDP `$1A–1C` に入る。

|category|category pointer file|table CPU / file|用途|
|---|---|---|---|
|10|0052A7|06D339 / 035339|pilot full|
|11|0052AA|06DA4E / 035A4E|pilot short|
|12|0052AD|06DF33 / 035F33|unit|
|13|0052B0|06E570 / 036570|weapon ID 0–255|
|14|0052B3|06EEFC / 036EFC|weapon ID 256–511の今回選択例|

unit39のpointer slotはfile `$035F81`、pilot3 fullは `$03533F`、shortは `$035A54`。文字列終端はFF。

武器UIのCPU `$01CC58–01CC63` はWRAM `$7F7C00,X` のwordに `AND #$03FF; CLC; ADC #$1300` を行い、`JSL $00AAEE` で名前keyをqueueへ渡す。直後の `$01CC67–01CC7C` は同じwordを03FFでmaskし、ID×2でstat pointer table `$04AF21` を参照する。従って武器名と武器能力のID対応は直接立つ。

同名の別recordがある。例としてkey1406（weapon262）も「ビームライフル」だが、ガンダムの武器listに入るのは56である。同名だけから能力recordを共通化してはいけない。

## UI producer と名前templateの接続（静的）

main script interpreter file `$000325–000358` はopcode×4でCPU `$00DE33` を引く。opcode32のentry file `$005EFB` は `77 C0 01 01` で、operand1byteを受けるCPU `$01C077` に入る。ここでsubcommand×2をCPU `$01C080` jump tableに足す。

- file `$0066A9`: `32 22 1A 77 00`。sub22→CPU `$01C8EE`。unit ID `$1606,Y` を `$01C909–01C90C`、pilot ID `$1586,Y` を `$01C91E–01C921` でqueueへ積む。続くtext0077はfile `$01BBFD` のpointer CC7Eからtemplate file `$01CC7E` に至る。unit呼出はfile `$01CDCB` の `F6 FF 12`、full pilotは `$01CDE4` の `F6 FF 10`。間のlevel用 `F5 83` 2個がqueue上の数値streamを消費する。
- file `$0066F8`: `32 24 1A 7A 00`。sub24→CPU `$01CB09` がpilot IDをqueueへ積む。text007A→template file `$01D005`、名前呼出 `$01D0E5`: `F6 FF 10`。
- file `$0063AB`: `32 00 1A 10 00`。sub00→CPU `$01C120` は配置word、pilot ID、level stream、unit IDを積む。text0010→template file `$01BDF2`。配置wordの消費後、short pilot `$01BE58`: `F6 FF 11`、level消費後unit `$01BE67`: `F6 FF 12`。
- file `$006719`: `32 26 1B 7C 00`。sub26→CPU `$01CC32`。text007C→template file `$01D32E`、武器名呼出 `$01D346`: `F6 FF FF`。前の表示項目をF5が消費し、その後はqueue上の名前keyのlow/highがentry/categoryになる。

opcode1AのCPU `$018460`、1Bの `$01846E` はtext IDをCPU `$00C7CD` に渡す。F6 handler CPU `$00CECF–00CF28` は2operandを各々読み、FFなら `$00AB13` でqueueの1byteを取得する。前述のcategory tableとentry tableを同じ順で引く。これにより、unit/pilotのWRAM stat IDから表示用文字列まで連続した経路がある。

## 原fontの字形と転送

CPU `$008658–00867B` はROM header `$108003–108005` からfont base `$108856`（file `$080856`）を取得する。今回の字形は1字16byte、1bppの8×16。CPU `$00C95A–00C985` はglyph codeを16倍し、DP F4/F7（base/base+8）から各8行を読み、WRAM `$7F8000` / `$7F8010` のbitmap planeへ転送する。text loopはCPU `$00C907` からこのrenderer `$00C90E` を呼ぶ。F4の40指定で設定されるtext modeの経路を確認した。

選択した6つの文字列を原bitmapから自作rendererで表示して視認した。full pilotはbyte00の空白で「アムロ レイ」。中黒やイコールへの置換はしていない。`render_selected_names.py` で同じ少量の私有PBMを再生成できる。

`evidence.json` は選択文字列の少量byte列、終端込みhash、必要18glyphのaddress/hash/読みだけを持つ。fontそのもの、画像、全名前tableは公開物に含めない。字形を再現するプログラムはdecoderでありゲーム画面の再現ではない。

## ガンダムrecordと武器の小さい数値比較入口

unit pointer table CPU `$048FC2` のID39 slotはfile `$021010`、指すrecordはfile `$0215DC`。

- HP 1500、EN 100、限界145、移動6
- 装甲raw12、戦闘consumerの10倍scaleで120。これは表示数字の描画確認を意味しない。JSON keyも `armor_battle_scaled` とした。
- record +16hから原word列2034,0038,056A,2042,0843、終端0000。
- CPU `$009746–009797` はunit IDからpointerを引き、+16h以後を読む。今回5entryは条件tailを持たず、`AND #$3FFF` でWRAM武器listへ入る。名前/能力consumerはさらに03FF maskを使う。独立実行で5個のwordが一致した。
- 前3武器のraw攻撃40/55/30。CPU `$009C66–009CC8` の+5×10により戦闘基礎攻撃400/550/300。
- 前3武器の射程1/4/1、命中raw130/100/145、弾数raw0/10/5。射程や弾数の全ゲーム運用を今回新たに検証したという意味ではない。

PS1側の同名recordと結ぶ際は名前と元の機体武器listを両方使う。pilot3はSFC側の名前同定であり、PS1に複数ある同名slotの稼働・年代variantの一意選択まではしない。複数選択名の符号列が他版と一致しても、全codec・全名前ID・全能力fieldが共通とは推定しない。

## 独立実行の範囲と再現

`build_and_run.py` はoriginalを読み、私有fixtureにだけreset trampoline、末尾bank30の自作bootstrap、名前resolver直後file47F1のRTL sinkを置く。名前解決対象span47CD..47F0は不変。武器list producerとglyph rendererは元のRTLで帰る。呼出前に必要なWRAM contextを人工設定し、元routineの出力だけを捕捉する。

- 名前pointer: key1003/1103/1227/1334/1338/146A、6/6一致
- unit39武器list: countと5word、1/1一致
- 小glyph: 選択18種、元ROMの16byte hashと実WRAM転送の16byte hash、18/18一致

`bsnes_results.json` にexpected/actual、元命令・対象data spanの不変hash、frontend/fixture hashを記録した。glyphのactual byteやWRAM全文は含めない。8つのPython testも成功。元ZIP/ROM、既存研究成果・セーブは変更していない。

再現には正規に保有する該当revisionのROM、既存の承認済みbsnes frontendを指定する。frontend source入口は `../frontend/game-harness.cpp`、使用した公式bsnes core commitは `78474e5d39f58872dc21aca18cf9eb583b147fe7`。core・binary・商用BIOSは同梱しない。SMP側は自作64byte無限loopを生成し、音声や実ゲーム起動は試さない。

```sh
python name_evidence.py --rom /path/to/owned.sfc --output evidence.json
python build_and_run.py --rom /path/to/owned.sfc --frontend /path/to/approved/game-probe --work-dir /path/to/private-name-fixture --results bsnes_results.json
python test_name_evidence.py --rom /path/to/owned.sfc -v
python render_selected_names.py --rom /path/to/owned.sfc --private-output /path/to/private/selected-names.pbm
```

`name_evidence.py` は既存の `../sfc_rules.py` のhash gate/LoROM mapperを再利用する。実行は1CPU、20frame、timeout30秒、対象固有observer無効。frontend内部で全systemのtickは進むが、商用entryやUI/script全体は動かさない。

公開は `publication_manifest.json` のallowlistのみ。`private/`、`private-bsnes/`、ROM、state、WRAM、font画像を除外する。

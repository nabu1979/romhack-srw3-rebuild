# SFC 第3次: 第1話の配置・ID・eventを結ぶ限定静的調査

## 結論

内部scenario index 0について、同じselectorがmap、配置表、4本のevent再開pointerを選ぶ接続を確認した。アムロはpilot 3としてrosterへ登録され、unit 39（ガンダム）と結ばれ、初期座標 (5,17) を与えられ、冒頭会話の話者参照にも現れる。名称・能力値だけから場面を推定したものではない。

- map有効寸法24×24、backingは64×64。圧縮streamは475 bytes。静的復号modelは4096 bytesを生成した。
- 敵配置16件、中立配置0件、roster登録11件、母艦配置1件、明示pilot配置8件。
- rosterの11件とmap上の9件は別の数。追加rosterをすべて独立配置と数えない。
- eventは命令列のPCだけでなく、flag、yield、再開pointer、roster/配置済みpilot参照を使う。名前や表の置換だけでは保存すべき単位を表せない。

原本のSHA-256は `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`、1,572,864 bytes、copier headerなし通常LoROM。SA-1ではない。今回、ゲーム本体・元saveの変更、ゲーム起動、エミュレータ実行、全opcode解析は行っていない。

## 確認の種類

「静的確認」は原本のpointer、consumer、明示された少数命令経路に基づく。「model」はその命令を読み替えた自作Pythonの結果。独立した原命令実行や実UI確認と混同しない。

第1話という対応は、cold resetがWRAMをclearし、初期stateが `$1000=0`、話数側 `$1001=1` となること、タイトルchoice 0の分岐と最初のmap入口を追った強い静的根拠による。タイトル全体・prologueの全分岐の実行確認ではない。SFC画面上の話名やPS1側との場面同一性を今回新たに確認したとは扱わない。

## 1. 到達根拠とselector

以下はfile offset。CPU addressはLoROM変換で別に求める。

1. `$000011–00002E` はWRAMをclearする。`$0005C6–0005CC` はmain script PCをCPU `$00E033` に設定する。
2. main scriptの初期化opcode 22は `$00B814–00B851`。`$1004` 以後をclearし、`$1001` を増やす。cold resetの `$1000=0` はここで保持される。
3. タイトルmenu consumer `$00DFAF–00DFE5` は選択indexを返す。choice 0のpointerはfile `$0060D0` → CPU `$00E139`。その経路の `$00617C` はCPU `$00F072` へ分岐する。
4. `$007072` のprologue準備・subscript呼出の後、`$007078` のmain jumpがCPU `$00E2BD` へ接続する。これは静的control-flow接続で、prologue全体を実行した証明ではない。
5. map入口 `$0062BD` から `$0062C4` のopcode 23/sub0Cがscenario event pointersを設定し、`$0062C6` の23/sub00がmapを読む。どちらも `$1000 & 0xFF` を使用する。
6. `$00634B` のevent selector 0001は共通配置script file `$0380DE` へ接続。`$006369` のFFF8はscene別再開pointer `$12F8` を選び、直後のFFFCで進んだPCを再保存する。

この資料が扱うのは、この初期index 0の1場面のみ。任意saveからの復帰、任意分岐後のindex、他scenarioの到達は検証対象外。

## 2. mapと配置の形式

|対象|file offset|consumerと意味|
|---|---:|---|
|scenario metadata 0|`$030000`|`$00B87B–00B8B3` がindex×7で選択。幅24・高さ24を各16倍してpixel extentへ渡す。tileset selector 2|
|map pointer 0|`$028000`|`$00B8B5–00B8D5` がbank05のpointerを選びdecompressorへ渡す。streamは `$028080` から|
|map配置格納|WRAM `$7E6000`|`$00B8EA–00B905` が4096 byteのtile codeを各2倍してwordへ置く。64 tile stride|
|配置pointer 0|`$0301C0` → `$030260`|event E2/sub00、consumer `$00AB34–00AB4E` がindex×2で選択|
|敵list|`$030260–0302DF`|16×8 bytes。E2/sub01が読む。終端 `$0302E0`|
|中立list|終端 `$0302E2`|0件。E2/sub02の同幅consumerを通る|
|roster追加|`$0302E4–03030F`|11×4 bytes。E2/sub03。終端 `$030310`|
|母艦座標|`$030312`|2 bytesの (2,20)。E2/sub03は登録済みunit record +4のbit40を使って母艦を選ぶ|
|通常pilot配置|`$030314–03032B`|8×3 bytes。E2/sub04。終端 `$03032C`、次scenario配置pointerは `$03032E`|

敵8-byte recordはx、y、pilot ID、内部level、unit ID、AI script index、packed flags word。`$00AB78–00AB86` が4wordを読み、`$002739–00282A` が位置、pilot/level、unit、AI pointer等のWRAM fieldへ展開する。AI index/flagsは今回全意味を解釈せず、数値として保持した。

roster4-byte recordはpilot ID、内部level、unit ID、flags。`$00AC1D–00AC44` がpilot登録とunit登録へ渡す。初期配置3-byte recordはx、y、pilot ID。`$00ACE1–00AD68` はpilotからroster index、そこから搭乗unitを検索し、配置slotへ展開する。配置recordにunit IDが直接繰り返されていると仮定してはいけない。

母艦候補はこのroster中に1件だけで、pilot18 / unit176。stat record file `$02265F` の+4 fieldのbit40が立つ。x/yが `$1506/$1507` に保存される経路と、sprite側の各16倍consumerを追ったため、単に2byte値を座標と呼んだものではない。

### map復号の限界

file `$00085A–0008F8` を読み替えたbounded Python model。MSB-firstの制御bit、literal、短/長の後方参照、重なりcopy、終端を扱う。元routineは実行していない。stream終端は `$02825B`、次map pointer `$028296` まで59 bytesあるが、その意味は未解釈として分離した。次pointerまでを全部圧縮streamと扱わない。

展開hash、24×24有効域hash、42種類のtile codeという集計だけを公開する。tile行列、地形名への全対応、描画素材、圧縮原bytesは含めない。

## 3. 同一対象の代表接続

座標はSFCの内部0-based tile座標。PS1座標と同じ原点・軸・map topologyであるとはまだ扱わない。

|人物 / 機体|SFC pilot / unit ID|内部level|初期座標|
|---|---:|---:|---:|
|アムロ レイ / ガンダム|3 / 39|8|(5,17)|
|ブライト / ホワイトベース|18 / 176|6|(2,20)|
|カイ / ガンキャノン|19 / 68|2|(3,17)|
|さやか / アフロダイA|41 / 58|3|(0,20)|

アムロのroster登録はfile `$0302E8`、配置指定は `$030314`、pilot statは `$020182`、unit statは `$0215DC`。既存name-mappingで名前consumerと字形が確認されている。内部level 8を表示level 8と同一視しない。表示level変換は既存level-display資料の別責務。

追加3組の短名・機体名だけ、既存の名前category consumerと同じpointer解決を使い、原8×16 fontのprivate描画を目視した。dictionary commandを含む名前には広げていない。公開JSONは名前key、pointer offset、文字列span/hashと読みに限定し、fontと画像を含めない。

## 4. 冒頭eventの代表接続

`$00BCDA–00BD25` は同じscenario indexから4本のword pointerを読み、WRAM `$12F8/$12FA/$12FC/$12FE` に保存する。index0の値はそれぞれCPU `$079915`、0、`$07BA37`、`$07CEEF`。ゼロentryを実行可能なROM addressへ変換しない。

最初に選ばれるscene別scriptはfile `$039915`。先頭C0はflag128をsetするconsumerに接続し、対象はWRAM `$102B` bit80。その後、CBのpilot/text参照が10件続き、file `$039940` の00でyieldする。00 consumerはPCを1進めてmainへ返すため、再開位置は `$039941`。main側のFFFCがこのPCを `$12F8` へ保存する。

代表例file `$039920` はpilot参照3とtext key `$02B7`。CB consumer `$00A7A4–00A845` はtext keyを表示要求へ渡し、同時にpilot IDから配置済みunit slotを探す。したがって「同じ名前の文章がある」だけでなく、roster→配置→event話者の同じpilot IDが接続する。

event text本文・script全文・全opcode表は公開しない。会話後の全勝敗条件、増援、敗北、scenario遷移は今回追わない。4本のpointerに全て名前付きphaseの意味を割り当てることもしない。

## 5. SFC内容維持のための変換単位

1. scenario identityとmap topology: index、寸法、座標軸、tile→地形意味、通行/戦闘補正を別に結ぶ。画像の類似や固定の座標offsetだけでは不足。
2. rosterと配置: pilot identity、unit identity、内部level、搭乗関係、母艦/通常slot、登録のみのvariant、AI index/flagsを区別する。SFC/PS1の数値ID一致を要求しない。
3. event意味: flagの読み書き、話者pilot参照、text/presentation要求、yieldとresume PC、条件分岐を場面単位で保持する。SFCのPCをそのままPS1のpointerとして保存しない。
4. 永続stateと表示state: roster・scenario/flags・event再開位置と、画面用tile/sprite bufferを区別する。今回のSFC調査はserializerや保存互換性を検証したものではない。

A（既存個別改修）なら既存PS1の配置/event consumerにこれらの意味を対応付ける。B（既存演出＋SFC logic）なら明示した変換層とstate所有が必要。C（PS1別実装）でも同じscene契約とasset接続が必要。今回の結果だけでA/B/Cの採用や総工数を決めない。

## 6. 再現・安全・検査

`inspect_first_scenario.py` は所有するhash固定原本をread-onlyで読む。出力先が入力と同じpath、symlink、hardlinkなら、原本content読取前と書込み前に拒否する。結果は同directoryの一時fileへ書き、再確認後atomic replaceする。

```sh
python inspect_first_scenario.py --rom /path/to/owned.sfc --output evidence.json
SFC_ROM=/path/to/owned.sfc python -m unittest -v test_first_scenario
```

14 tests成功: synthetic decoder 10件、dummy alias/atomic出力3件、原本を使った限定scene regression 1件。原本の前後bytes不変も確認した。これらは元CPU命令の独立実行14件ではない。

公開対象は自作source、数値/offset/hash、report、test結果のみ。private font描画、原本、展開tile bytes、全script bytes、save、tool binaryは公開対象外。

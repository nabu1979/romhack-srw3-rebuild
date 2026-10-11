# PS1 第1場面: selector 1 の配置・継続event・ID参照

## 結果

**selector 1 のarchive境界、entry4の局所命令境界、継続先の16件生成／9件既存roster配置、3人のpilot keyを接続した。** 既存の自然traceにも対応routine内のwriter PCがあり、静的な件数と整合する。ただし、通常rootからentry4を呼ぶ経路、entry2のC7候補へ至る制御フロー、個々のIDがそのtraceで実行された事実は未確定。

この区別を保持したまま、代表場面の変換単位と追加同定が必要な接続を明確にした。本体改造、追加ゲーム実行、新規install、全scenario／全opcode解析はしていない。A/B/C方式の選択ではない。

## 1. 格納単位と番号空間

- 対象: SLPS-02530、boot.exe SHA-256 `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。
- 3_SCE.BIN: 684,344 bytes、SHA-256 `7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95`。
- selector 1のblockはfile `[0x23BC,0x4E3C)`、10,880 bytes。
- 外側のheader pairは `slot=8*selector; start=slot+u32(slot); end=slot+4+u32(slot+4)`。
- block内のentryは `slot=block+4*index; target=slot+u32(slot)`。今回、最小targetとの境界から14 slotを推定し全targetをbounds-checkした。先頭entryの相対値からslot数を算出すると誤る非単調tableである。entry 1/3/7は同じtargetを共有する。
- entry2はfile `0x3251`（block+`0xE95`）、entry4はfile `0x3390`（block+`0xFD4`）。初期buffer `0x8019141C`ならそれぞれ`0x801922B1`／`0x801923F0`。

pointer初期値とRAM寿命は別契約である。`0x800DFAB4`のstore先は`0x8015BD40`であり、scenario pointer slot `0x8013BD40`の初期化とは扱わない。

詳細: [structure-evidence.json](structure-evidence.json)。各entry間extentはpointerによる区切りであり、関数長や純script領域とは断定しない。

## 2. entry4からの継続と配置

原handlerのargument advanceを使い、entry4 `0x3390`からE9 `0x33B8`まで14命令を局所walkした。82/02はhandler内のpointer+1とreturn6001を合わせて2byte進むため、return値だけのlength decoderではずれる。

E9は「これで場面終了」ではない。`0x800C1D6C`が次のscript pointer `0x33B9`相当を`0x80156488`へ保存してcallerへ戻る。次の選択継続呼出しが必要であり、連続fall-throughとして実行済みとは扱わない。

1. 継続先 `0x33B9`のCA/02はmode 17、12-byte records×16、座標sentinelで終端。座標、pilot keyとlevel引数、robot ID、flag、field自身に相対的なs16補助参照を含む。
2. `0x347E`から90/02、E1/17、0Aのbridge。E1はcommon scriptを呼び、後続へはそのreturnが必要。
3. `0x3486`のCA/01は4-byte records×9。`x=byte0&0x3F`、`y=byte1&0x3F`、`mode=byte1&0xC0`、`pilot key=u16(+2)`。一方の座標byteがFFなら終端。9件中1件にmode 0x80がある。

CA/01は単なるrobot ID listではない。`0x800CA558`→`0x800B4B78`が12-byte pilot rosterのkeyを解決し、30-byte robot rosterのpilot-slot linkをたどる。pilot key、roster slot、robot capability IDを同じ番号として扱わない。

原fontの選択glyphを私有画像で目視し、辞書pointer／glyph hashとconsumerを接続した3件:

|pilot key|短名|配置(x,y)|mode|
|---:|---|---|---:|
|181|アムロ|(6,20)|0|
|152|ブライト|(2,24)|0x80|
|159|カイ|(4,22)|0|

この継続列に符号化されたkeyは181であり、同名のpilot151や10へ自動的に置き換えられない。**これは静的配置fieldの同定であり、自然traceにおける各recordの実行証明ではない。**

詳細: [scene-evidence.json](scene-evidence.json)。全配置recordやscript本文は公開しない。

## 3. 機体結合の残った境界

entry2内の5-byte C7候補と原consumerを照合すると、以下の結合引数が得られる。

|候補offset|pilot key|robot ID／表示名|level引数|
|---|---:|---|---:|
|0x3356|181|1／ガンダム|8|
|0x335B|152|52／ホワイトベース|6|
|0x3378|159|16／ガンキャノン|2|

C7 consumer `0x800B4F00`→builder `0x800B7F88`は第1u16をpilot key、第2u16のlow9をrobot ID、high7をpilot作成へのlevel引数として扱う。表示levelの独立確認ではない。

**C7候補をentry2の実行命令として確定していない。** 接続にはA2/03 `0x326B`の条件付きadvance、A0/08 `0x3270`の相対loop、12 `0x3273`のindexed branch、A3 `0x32CA`以降の表示payload、B3/B4のcommon-script call/returnなどの統合が必要となる。1〜2種類の追加length検査を越えるため、今回ここで止めた。通常root→entry4到達も追っていない。

## 4. 既存自然traceとの限定照合

新たにゲームを実行せず、固定commitの18公開sliceに含まれるCPU writer群だけを再照合した。

- run04 frame462: C7 pair builder内のwriter `0x800B807C`／`0x800B808C`がそれぞれ11回。
- run05 frames605–607: CA/02 builder内のwriter `0x800C73AC`が16回。
- run05 frames887–888: CA/01 writer `0x800C61EC`が9回。mode 0x80側writer `0x800C6234`は1回。

routineへの到達と、今回の静的16／9件との整合を補強する。writer回数を独立したcommand invocation数と同一視せず、各recordのVM-PC／operandが未採取なので個々のpilot181等の実行済み証明へ広げない。RAはsample時のregisterであり、それだけで直近callerとは扱わない。

詳細: [trace-correlation.json](trace-correlation.json)。出典commit: `ba21c5f3e4dbc7838f7eacfd639a3c78d197323e`。

## 5. map headerの最小確認

entry4のC4/00で`state+0x10=1`。80/01のloader `0x80086244`はfile ID1 `\3_MAP.BIN`を`state+0x10-1`で読む。scenario selectorとmap番号は別フィールド／別番号空間。

3_MAP.BIN SHA-256は `e5f4c77348691aed14ea62a8014f70f69f7eac096bc37e76ac90e5cb343b94b0`。block0はfile `[0x378,0x952)`、1,498 bytes。block+0x4Aから元decoderのbit順／back-reference規則を再現し、**展開出力12 bytesに達した時点で停止**した。

展開header+0x0A/+0x0Bは26／27。loaderはそれらを`0x801503DC`／`0x801503DD`へ保存し、原consumerは前者をunit x、後者をunit yの代わりとなる境界値として読む。ただし、幅／高さとinclusive最大座標の違いまでは確定せず、**26×27 mapとは断定しない**。terrainやmap本体は復号・出力しない。

詳細: [map-header-evidence.json](map-header-evidence.json)。

## 変換単位と接続制約

1. map格納、scenario block、entry table、継続event、roster作成、既存roster配置を別の変換単位にする。
2. dataの長さを変える際は、外側8-byte pair、内側4-byte自己相対entry、record内s16参照をそれぞれの基準位置で再計算する。entry aliasも保存する。
3. E9の継続pointerとcommon-script call/returnを保ち、全eventを単一の順次配列として扱わない。
4. pilot key／roster slot／robot ID／speaker・portrait IDを区別する。今回speaker/portraitのcrosswalkは未同定。
5. 同名variantは配置に書かれたkeyを確認する。3件の座標をSFC側の同名対象と照合し、原点差だけと決めつけない。
6. C7への制御フロー、通常root→entry4、境界値のcount規約は未確定。今回の結果をscene全体の完全互換性やsave互換性の合格とはしない。

## 再現・安全性

Python標準libraryのみ。3入力はhash/sizeで固定し、read-onlyで読み、各出力前に原入力hashを再確認する。同path、symlink、hardlinkの出力aliasを拒否する。LUI effective addressは既検証`effective_address.py`を再利用し、符号付きoffsetと途中clobberを検査した。

実行順は`inspect_selector1.py EXE SCE --output ...`、`inspect_scene.py EXE SCE --output ...`、`inspect_map_header.py EXE MAP --output ...`、`correlate_trace.py EXISTING_EVIDENCE_DIRECTORY --output ...`。`python -B -m unittest discover -s . -p 'test_*.py'`を通常／`-O`で実行する。

公開物は自作source、数値・offset・hash、出典とこの報告のみ。EXE／archive本体、script本文、画像、save、私的pathは含まない。

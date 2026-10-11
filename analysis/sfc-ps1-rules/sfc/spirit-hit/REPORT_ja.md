# SFC 第3次: 集中・必中・ひらめきと命中処理順

## 結論

通常戦闘の限定consumerで、次の順序を原命令と独立bsnes **46/46件**により確認した。

1. **集中**: 攻撃側・防御側それぞれの直感に50を加え、255で飽和。
2. 補正した直感を命中側の加算項／回避側の加算項へ入れ、命中coreを計算する。coreの上限は255。
3. 通常攻撃に対して相手が回避を選んだ場合、作業命中を切捨て半分にする。
4. 能力flagと気力による特殊な0上書きの分岐がある（UI名は今回同定しない）。
5. 攻撃側の**必中**なら作業命中を100にする。
6. 防御側の**ひらめき**なら作業命中を0にする。
7. 共有PRNG出力の100による余りと作業命中を比較する。

**必中とひらめきが両方なら0**。これは「ひらめきが先にreturnする」構造ではなく、後から0を代入する構造である。0または100になっても、この当否sliceでは比較用PRNGを1回呼ぶ。前述の能力分岐を通る場合は、その前にもう1回呼ぶ。

必中・ひらめきの名称は推測ラベルから進み、精神ID→UI名前table→原font字形と、同じID→status setterを結んで確認した。原表記は漢字の「必中」「集中」、ひらがなの「ひらめき」。

## 対象と証拠の区分

ROMは1,572,864 byte、SHA-256 `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34` のheaderless LoROM。このrevision専用のaddressを用いる。元ROM・既存成果は不変。

- 静的: 精神UI名、ID、setter、通常callerの処理順、反撃caller、命令境界とwidth。
- 独立実行: status setter、集中の加算／飽和、命中core→回避→override→当否、通常・反撃の両override。
- 原fontの少量字形を自作rendererで視認した。全UIを起動したスクリーンショットではない。
- 精神の持続期間・解除、全ての戦闘経路、全能力、全乱数消費は今回の範囲外。

## 1. 名前・精神定義・status bitの接続

|精神ID（十進）|UI原表記|名前key|名前CPU / file|setter CPU|statusword bit|
|---:|---|---|---|---|---|
|9|必中|1919|06F57D / 03757D|02E9D6|1000|
|10|ひらめき|191A|06F582 / 037582|02E9EF|0800|
|12|集中|191C|06F58C / 03758C|02EA21|0400|

選択実行側のCPU `$02E8AC` はWRAM `$7F7800,X` の同じ精神IDを読み、2倍してdispatchする。精神dispatch tableはCPU `$02E8B5`（file `$0168B5`）、u16 pointerを精神ID×2で読む。setterはWRAM `$1386,Y` を読み、該当bitの既存設定を検査してからORし、同じwordへ保存する。通常の成功経路ではCPU `$02EA40` のSP消費・event継続へ進む。本fixtureはstatus書込み後、その共通処理の入口で停止するためSP消費や重複使用時のUI動作を実行検証したとは扱わない。

精神UIのCPU `$01D435–01D43C` はWRAM `$7F7800,X` の精神IDに10hを加えてqueueへ積む。main script file `$006AB0` の `32 41 1A 40 01` がproducer `$01D3F1` とtext0140を呼ぶ。text0140の6つの `F6 FF 01` はproducerがqueueに積む53hを使ってtext0153へ入り、palette値の消費後に名前へ進む。text0153のtemplateはfile `$01E94B`、名前呼出 `$01E951` は `F6 FF 19`。category19のpointerはfile `$0052C2`→CPU `$06F4CF`（file `$0374CF`）。よってspirit9/10/12はentry19h/1Ah/1Chとなり、slot file `$037501/037503/037507` から上表の名前に至る。汎用F6 consumerの意味は[名前同定資料](../name-mapping/REPORT_ja.md)と同じ。

選択した名前byteは次の少量のみ。

- 必中: `F0 89 F0 58 FF` → glyph189/158
- ひらめき: `71 88 80 4C FF` → glyph71/88/80/4C
- 集中: `F1 F5 F0 58 FF` → glyph2F5/158

font baseはCPU `$108856` / file `$080856`。1byte glyphは16byte、offset=code×16。今回の漢字は4bpp出力枝CPU `$00CBC6–00CBCF` が使うoffset=code×32−1000h、1字32byte。原bitmapは1bppの左右8×16として読み、4bpp出力のplaneへ展開される。これら7glyphのoffset・長さ・hashは `evidence.json`、再現rendererは `spirit_evidence.py`。元font byte・画像は公開しない。別出力modeの大glyph offset式を流用しない。

mode初期化consumerも確認した。main-script opcode18→CPU `$01835D` の `$0183EF–0183FF` はWRAM `$0E1A` を設定する。実script file `$006193` の `18 00 21 20 90` では `$0E1A=A000h` となり、負値によって4bpp枝を選ぶ。ただし、この特定初期化から精神menuまでの全ゲーム連続traceは実施していない。字形の原data・renderer枝の同定と、ゲーム全体の画面実行は分けている。

## 2. 集中が入る位置と飽和

攻撃側CPU `$009B69–009B97` は、先に `min(命中raw, 限界)` を `$0EC8` に置く。次にstatuswordの0400bitを見て、直感rawへ50または0を加える。この加算はM8で、carryが出ればFFへ飽和する。その後M16に戻し、直感補正値を `$0EC8` に加える。

防御側CPU `$009C28–009C44` も同じ0400bit判定とM8加算／FF飽和を行い、準備済みの回避基礎和 `$0ED4` に加える。したがって集中は、最終百分率への一律+50ではない。防御側に立てると命中式から引かれる項が増え、サイズ・地形・0床・255天井より前に効く。

今回の限定model:

```text
effective_intuition = min(255, raw_intuition + (50 if focus else 0))
attacker_accuracy = min(raw_accuracy, limit) + attacker_effective_intuition
defender_evasion = prepared_defense_base + defender_effective_intuition
h = max(0, weapon_accuracy + attacker_accuracy - defender_evasion)
h = floor(h * size_percent / 100)
h = floor(h * tile_hit_percent / 100)
hit_core = min(255, h)
```

元の命中core sliceはCPU `$009DCF–009E1A`。今回のfixtureは防御基礎和を人工入力し、集中consumerから後段の命中だけを切り出す。全ダメージ計算や全機体・pilot準備を再実行するfixtureではない。

確認例: 直感200→250、205→255、206→255、255→255。後2例では実増分が50未満になる。

## 3. 回避と0/100上書きの順序

通常caller CPU `$02D10C–02D15D` は攻撃準備 `$009B18`、防御準備 `$009BA7`、武器準備 `$009C66`、core `$009CD1` の後、core命中byteを `$0E96` に置く。次に行動選択 `$02D666`、最後に当否 `$02DA6C` を呼ぶ。

回避枝CPU `$02D6CC` は `LSR $0E96`（M16）。通常callerでは反撃側byteがまだ0なので、この呼出位置では通常命中byteのfloor/2となる。これを任意の2byte値へのu8処理と一般化しない。

当否routine:

|CPU|原処理|
|---|---|
|02DA91–02DA9D|攻撃側 `$1387,Y & 10h` が非zeroなら `$0E96 = 100`|
|02DAA0–02DAAA|防御側 `$1387,Y & 08h` が非zeroなら `$0E96 = 0`|
|02DAAF–02DAB2|A=100で共有PRNG剰余helper `$00AE2F` を呼ぶ|
|02DAB8–02DABB|M8の余りと `$0E96` をCMPし、BCCならhit|

反撃側はCPU `$02DC07–02DC20` が同じ順に `$0E97` を上書きする。攻撃側・防御側のslotを交換して読む。続く `$02DC28` がPRNG helper、`$02DC2E` が比較。通常戦闘全体には反撃を実行しない分岐もあるため、この両sliceの存在だけから全攻撃が二度抽選するとは言えない。

このscopeにはcore後の100capがない。例えばcore255から回避すると127。必中は127を100へ代入するが、どちらも余り0〜99に対して確実にhitする。ひらめきはその後0にする。

## 4. 能力分岐と乱数消費を混同しない

当否の入口 `$02DA6C–02DA8E` は、防御側 `$1907,Y & 04h` と気力 `$1607,Y >= 130` を検査し、raw乱数のbit0が1なら作業命中を0にし、resultflag4000hを立てる。これは必中の100上書きより前。今回この能力のUI名称は付けない。

4つのbit合成を人工入力し、能力側が0を作っても必中が100へ戻し、ひらめきがあれば最後に0となることを確認した。この経路は能力判定1回＋通常当否1回でpointerが4byte進む。能力分岐を無効にした試験では、必中のみ・ひらめきのみ・両方でも当否の乱数pointerが2byte進む。

これはSFCの限定sliceの観測である。PS1の命中計算routineに早期returnがあるという情報だけから、PS1の最終当否層の乱数消費を断定してはいけない。版間比較にはPS1 scheduler自体の別証拠と接続する必要がある。

## 5. 独立bsnes検証

`build_and_run.py` は既存承認済みfrontendを使い、原ROMの私有copyに自作bootstrapを置く。元の命令は対象spanで不変hashを照合する。SP消費直前とhit確定直後は明示したreturn sinkで止め、critical・後段damageへ進めない。原ROM・セーブには書かない。

46件の内訳:

- status setter: 3精神×初期status2種類 = 6件
- 集中準備: 攻撃側・防御側×飽和境界8種類 = 16件
- 集中→core→回避→override→当否の組合せ = 12件
- 通常／反撃×必中・ひらめき4組合せ = 8件
- 能力が先に0を作る場合×4組合せ = 4件

全46件のexpected/actual、元命令hash、frontend hash、改変範囲を `bsnes_results.json` に保存。各caseの出力順は同JSONの `output_fields_by_kind` に記す。回避後miss時に追加されるresultflag0100hも、原miss処理に合わせて検査する。status word・result flagsを同じbit namespaceと混同しない。

入力は人工境界値で、実ゲーム到達性やプレイ履歴を再現したものではない。乱数tapを設定し、当否比較で余り99が出る条件などを作る。8つのPython testには直感全256値、override優先順位、glyphの異常入力、保存結果と元ROMのhash整合も含む。

## 再現・公開

```sh
python spirit_evidence.py --rom /path/to/owned.sfc --output evidence.json
python build_and_run.py --rom /path/to/owned.sfc --frontend /path/to/approved/game-probe --work-dir /path/to/private-spirit-fixture --results bsnes_results.json
python test_spirit_hit.py --rom /path/to/owned.sfc -v
# 私有の選択名画像を必要とする場合のみ:
python spirit_evidence.py --rom /path/to/owned.sfc --output evidence.json --private-render /path/to/private/spirit-names.pbm
```

Python標準libraryのみ。`../sfc_rules.py` のhash gate/mapperを再利用する。frontend sourceは `../frontend/game-harness.cpp`、使用した公式bsnes core commitは `78474e5d39f58872dc21aca18cf9eb583b147fe7`。新規導入・core rebuildは行っていない。binary、core、商用BIOSは同梱しない。SMPは自作64byte loop。実行は1CPU、20frame、timeout30秒、固有observer無効。

公開は `publication_manifest.json` のallowlistのみ。`private-bsnes/` と `label-private/`（ROM、state、WRAM、font画像）を除外する。全精神への拡張は行わない。

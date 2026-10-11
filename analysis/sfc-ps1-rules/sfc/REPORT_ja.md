# SFC 第3次スーパーロボット大戦: ルール保存のための最小比較資料

## 結論

提供ROMの改造・パイロット成長・戦闘coreに、数値と実consumerに基づく比較単位ができた。PS1側と同名の項目を数字だけで入れ替える前に、SFC側の段階上限、整数幅、丸め順、限界反応の適用対象を独立したルールとして保持する必要がある。

- 改造は4項目各3bit、通常0〜7段階。HPは1段あたり300、ENと限界は10、装甲rawは5上昇。
- 改造価格はカテゴリ×8word（うち8個目は段階7拒否により通常使われない）。HPのmenu事前判定9999と、計算routineの65535飽和は別物。
- パイロットの5成長能力は、5群×8パターンのpointerを引き、各レベルの4bit加算値を上位nibbleから順に足す。255飽和。
- 戦闘coreは武器・機体・パイロット・気力・地形・サイズを別々に扱い、複数箇所で整数除算する。最終戦闘結果に加わる精神、critical、防御選択などの全段は今回未解析。当否の乱数比較だけは追加の[限定追跡](hit-resolution/REPORT_ja.md)で独立検証済み。

本資料でいう「確定」は提供ROM内のbytesとconsumer・静的命令解釈で確認したもの。独自の限定65816 interpreterによる実ROM命令との1,367入力照合に加え、成長18件・戦闘core18件を[独立bsnes](core-runtime/REPORT_ja.md)でも確認した。改造routineはbsnes35件、別資料の当否sliceはbsnes240件を追加確認した。これらはゲーム画面や全入力域の検証とは区別する。

## 原本・マッピング

- ZIP入力: 利用者提供の `srw3-sfc.zip`。ZIPを読み取り、作業領域へ `source.sfc` として展開。原本と作業コピーのbytesは変更していない。
- 1,572,864 bytes、512byte copier headerなし。
- SHA-256: `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`
- 内部header file `$007FC0`、title `ﾀﾞｲ3ｼﾞｽｰﾊﾟｰﾛﾎﾞｯﾄﾀｲｾﾝ `。
- map mode `$20`、cartridge type `$02`、ROM size exponent `$0B`、SRAM exponent `$03`、destination `$00`、publisher `$D9`、version `$00`。
- 通常LoROM、ROM+RAM+battery。SA-1ではない。size exponentは2MiBを指すが、実imageは1.5MiB。末尾0.5MiBを一度ミラーして加算するとheader checksumと一致する。
- checksum `$F0B1`、complement `$0F4E`、XOR `$FFFF`。単純な実file和は `$5B2F`、末尾0.5MiB和 `$9582`、ミラー和 `$F0B1`。
- emulation RESET `$8000`、NMI `$828F`、IRQ/BRK `$806C`。native NMI `$828F`、IRQ `$806C`、COP/BRK/ABORT `$806B`。native modeにRESET vectorがあるとは扱わない。
- 本資料のCPU表記は高半分LoROM: `ROM offset=((bank & 0x7F)<<15)|(address & 0x7FFF)`。WRAM bankと下半分addressはparserが拒否する。bank aliasesを無差別にROMとして読まない。

## 1. 機体recordと改造

### 対応する場所

| 対象 | file offset | CPU address | consumer/根拠 |
|---|---:|---:|---|
| 機体pointerのindex計算基点 | `$020FC2` | `$048FC2` | ID×2、LDA long,X |
| ID1のpointer | `$020FC4` | `$048FC4` | `$9162` -> file `$021162` |
| 改造後能力計算 | `$002A2A–002A7D` | `$00AA2A–00AA7D` | caller `$01F2D3`はM/X16設定後に呼ぶ |
| 8bit能力の加算・飽和helper | `$002642–002668` | `$00A642–00A668` | 3bit抽出、乗算、CMP `$00FF` |
| 改造可否・費用選択 | `$00F2BF–00F331` | `$01F2BF–01F331` | REP `$30`、capとstageチェック |
| 小lookup群/費用 | `$00F332–00F385` | `$01F332–01F385` | menu-selected value、cap、shift、cost |
| 改造確定時のpacked値加算 | `$00F386–00F3F7` | `$01F386–01F3F7` | `$1271,Y`へカテゴリ別bit増分を加算 |

機体recordは可変長。今回確認した固定prefixは +`$0F`移動、+`$11`装甲raw、+`$12`限界、+`$13`EN、+`$14–15`HP。+`$16`以後の武器列は今回全件decodeしない。field名は既存解析と一致し、実consumer側で加算先と戦闘への使用を確認した。

ID1の少量sample: HP3500、EN255、限界140、装甲raw30。ID2: HP800、EN200、限界160、装甲raw7。PS1との機体対応はID一致だけでは認定しない。本sampleは構造確認用であり同一機体の移植表ではない。

### 16bit packed改造値

| bit | 項目 | 1段の増分 | 算術上限 |
|---|---|---:|---:|
| 0–2 | HP | 300 | 65535 |
| 3–5 | EN | 10 | 255 |
| 6–8 | 限界 | 10 | 255 |
| 9–11 | 装甲raw | 5 | 255 |

上位4bitはこのroutineの4能力には影響しない。ただし別routineは移動への使用を持つため、「全部未使用」とはしない。

M16のHP加算でcarryが出たときだけ `$FFFF` を選ぶ。EN/限界/装甲は16bitで演算後に `$00FF` と比較して飽和。装甲rawの戦闘使用scaleは10倍であり、装甲1段は戦闘基礎値50相当。表示末尾の0を作るUI処理そのものは未検証。

### 改造価格（現在段階0→1から6→7、最後は未使用slot）

- 限界: 1000, 2000, 3000, 4000, 5000, 5000, 5000, 0
- 装甲: 3000, 8000, 15000, 15000, 30000, 30000, 50000, 0
- EN: 2000, 2000, 2000, 2000, 2000, 2000, 2000, 0
- HP: 5000, 10000, 10000, 10000, 20000, 20000, 20000, 0

menuのカテゴリ順は限界/装甲/EN/HP。costのaddressは `$F346 + menu*16 + current_stage*2`。stage7ならcost参照前に拒否する。menuの事前capは255/255/255/9999。HP9900に0段階の改造を行う場合は事前判定に通り、計算結果10200となるため、9999を計算output clampと誤実装してはいけない。実ゲームでそのようなHPと自軍状態を作れるかは別問題。

## 2. パイロット成長

### 構造とsample同定

- pointer基点 file `$020000` / CPU `$048000`。ID×2でpointerを読む。
- ID3のpointerはfile `$020006`の `$8182`、record file `$020182`。
- 既存の自己観測記事は同じpointerとbyte列をアムロとして示す。提供ROMと一致するため、名前は外部対応根拠付きの高確度同定。ゲームUI上の名前確認はまだしていない。
- record +`$0A` = 200（直感と記載される静的能力）、+`$0B–0C` = `$3289`（成長descriptor）。
- +`$0D..11` = 35,56,16,60,70。外部観測記事のラベルは操縦/命中/攻撃/反応/SP。

成長routineは `$00A669–00A6BD`、5能力dispatchは `$00A6BE–00A738`。生のlevel byteをstep数として渡し、step数0なら加算なし。先に「level-1」する処理はこのcallerにはない。

- +11/SP: descriptor bits0–2、群4
- +10/反応: bits3–5、群3
- +0F/攻撃: bits6–8、群2
- +0E/命中: bits9–11、群1
- +0D/操縦: bits12–14、群0

growth pointer table: file `$022AB7` / CPU `$04AAB7`、40word。`group*8+pattern`で参照。各seriesの最初のbyteの上位nibble、下位nibble、次byte上位…の順でstep数だけ加算し、最後に255へ飽和。今回検証domainは0〜100stepであり、壊れたlevel byteによる表外参照は許可しない。

ID3のstep0→1は、操縦35→36、命中56→59、攻撃16→18、反応60→62、SP70→72。既存記事の「ゲーム上で+1/+3/+2/+2/+2」と完全一致し、少なくともこの例ではlevel1の成長により説明できる。表示levelとの全般的対応はruntime画面未検証。

## 3. 命中・ダメージcore（最終式ではない）

### 準備routine

- 攻撃側 `$009B18–009B97` / file `$001B18`。攻撃rawを10倍、命中を限界でcap、直感と集中相当flagの+50を255でcapして足す。
- 防御側 `$009BA7–009C5D` / file `$001BA7`。操縦と反応をそれぞれ限界でcap。両者の合計に装甲raw×10を足して防御基礎値を作る。また両者の合計に直感（+50flag後255cap）を足して回避基礎値を作る。
- 武器 `$009C66–009CC8` / file `$001C66`。武器pointerは `$04AF21`、+5攻撃raw×10、+6命中、+0A地形packed。
- pilot地形decodeは `$0096DC–009710`（record +`$07`）、機体地形decodeは `$009711–009745`（record +`$08`）。両者とも3bit×5slotを取り出す。地形slotと空/陸/海/宇等の名称の対応は今回未確定。
- 機体+パイロットの各rankを足した0〜14を30,35,…100へ対応させるlookupが `$009B98`。平均や平均の切り捨ては行わない。
- 武器地形0〜7のlookupは `$009CC9`（0,40,50,60,70,80,90,100）。
- サイズbit `$30`を変換し、`$009C5E`から80/100/120/140を選択する。

能力名は上記の外部byte対応に依存するが、どのrecord/WRAM値を足すか、何倍するか、limitを適用するかは実命令で確定。

### coreの式と丸め順

core入口 `$009CD1` は地形・配置の係数を準備。検証器で実行した範囲は準備済み中間値を受ける `$009D1E–009E1A`。

1. weapon_component = floor(weapon_power × weapon_terrain_percent / 100)
2. attack_product = (pilot_attack_raw × 10 + weapon_component) × attack_terrain_percent × attack_morale
3. defense_product = (armor_raw × 10 + min(piloting,limit) + min(reaction,limit)) × defense_terrain_percent × defense_morale
4. damage = floor(max(0,attack_product−defense_product) / 10000)
5. damage_core = floor(damage × tile_damage_percent / 100)
6. hit = max(0, weapon_accuracy + attacker_accuracy − defender_evasion)
7. hit = floor(hit × size_percent / 100)
8. hit_core = min(255, floor(hit × tile_hit_percent / 100))

`attacker_accuracy=min(命中,限界)+min(255,直感+flag補正50)`。`defender_evasion=min(操縦,限界)+min(反応,限界)+min(255,直感+flag補正50)`。

攻撃・防御productは32bit。負の差は0へ分岐。`$00B410`が32bit÷16bit、`$00B444`が24bit÷100。最後のcore命中capは100ではなく255。この後の最終命中表示・成功判定・精神などを追わずに、これをそのまま最終結果の式と呼んではいけない。射程・対象地形による武器使用可否の前段判定も範囲外であり、武器rank0でもこの式上pilot攻撃項が残ることから「実ゲームで攻撃可能」とは推論しない。

## 4. 検証と成果物

- `sfc_rules.py`: 原本hash gate、header、少量sample、consumer範囲hash、改造/成長/core数式。
- `routine_cpu.py`: 抽出されたroutine用の最小65816 interpreter。decimal off、DPR/DBR=0、必要opcodeのみ実装。未実装opcodeは明示失敗。SNES乗算registerは即時unsigned乗算でモデル化し、cycle timingは未検証。
- `test_sfc_rules.py`: 8 tests、ROM読取以外の外部依存なし。
- `disasm65816.py`: M/X幅を入口で指定する線形decoder。control-flow discoveryやP-codeは使わない。code/data境界は人手指定。誤った開始offsetを渡すとdataも命令として表示するため、それだけでcodeと認定しない。
- `evidence.json`: 機械可読の小比較データ、header/vector/範囲SHA-256、費用、3機体sample、1pilot sample。

戦闘coreの100入力は実table全件からの抽出ではなく、再現seedを使う人工入力。攻撃scaledと武器powerは0〜2550の10刻み、武器地形は0/40/50/60/70/80/90/100、機体+pilot地形は30〜100の5刻み、気力50〜200、防御基礎0〜3060、武器命中0〜255、攻撃側命中0〜510、回避側0〜765、サイズ80/100/120/140、tile補正は50/80/90/100の関連subsetを使った。ゲーム上で全組合せが到達可能という意味ではない。

数式modelは各入力に範囲gateを置く。最大攻撃productは `(2550+2550)*100*200=102000000`、防御は `3060*100*200=61200000` でunsigned32未満。事前の16bit和も5100以下、core命中の乗算前は765以下。したがってこのdomain内ではPythonのwide intが実機wrapを隠さない。domain外の任意整数や壊れたRAMの挙動へは外挿しない。精神等でこの幅を超える別経路があればその経路の検証が必要。

実ROM命令からの一致: 改造147入力、成長1120入力、戦闘core100入力。synthetic境界testとして255/65535飽和、HP9999事前gate、stage7拒否、nibble順、LoROM拒否addressを検査。すべてpass。これは自作interpreter内での一致であり独立bsnes検証や実ゲーム全体テストとは違う。

再実行: `SFC_ROM=/path/to/owned_exact.sfc python -m unittest -v test_sfc_rules`。

公開/移送は自作 `.py`、`evidence.json`、本report、test logのみに限定。`source.sfc`、ZIP、ゲーム全table、Ghidra DBをpackageに含めない。

### 独立bsnes照合（追加完了）

既存承認済み `game-probe`（公式bsnes由来coreの既存frontend）で、改造routineを35ケース実行し、35/35一致。real-unit5件×5packed値=25ケース、synthetic WRAM record10ケース。65535/255飽和、限界直前、全0、上位4bit無関係を含む。1CPU、4frames、他案件用observer無効、通常LoROM、FastMath等のhack無効。

原ROMはread-onlyのままprivate copyを2MiBに拡張し、reset入口に自作JML trampoline、追加bank `$30:8000` に自作bootstrapを置く。synthetic入力用に末尾のdummy pointer1slotだけをWRAM mirror `$04:0400` へ向けた。実routine・乗算helper・比較対象data spanはhash不変。自作64byte SMP loop（BRA自身）を生成して使用し、商用IPL/BIOSは使用・取得していない。SMPやゲームsound、実ゲームbootはこのCPU限定testの対象外。

- `build_bsnes_fixture.py`: 自作fixture generator。ゲームbytesを内包しない。
- `bsnes_results.json`: 各caseのexpected/actual、frontend hash、ROM hash、改変範囲、span不変確認。
- `private-bsnes/`: patched private ROM、state、WRAM、PPM等。全部公開対象外。
- 最終WRAMの完了marker `$5352` とcase count35も確認し、未実行の0値をpassと誤認しない。

これは改造算術routineの独立検証である。menu購入操作、セーブ、ストーリー、ゲーム全体の互換性を確認したことにはならない。

## 5. 未確定・次の最小確認

1. 独立bsnesでは改造35件に加え、成長18件・戦闘core18件の[代表境界](core-runtime/REPORT_ja.md)が一致した。全成長曲線・全戦闘条件の確認ではない。
2. 実UIでpilot名・能力ラベル・level1表示・装甲scaleを確認する。
3. coreのcaller後処理から精神/防御/criticalを1つずつ追う。当否の比較・PRNGに関する追加結果は[当否資料](hit-resolution/REPORT_ja.md)。反撃の防御/回避閾値の既存記事同士の不一致は、本phaseの完全検証対象にはしない。
4. PS1単品版との同一機体・pilot対応は名前/武器/シナリオ配置などの追加根拠を取る。
5. シナリオ・敵AI・成長曲線全体の移植は今回未達。最初の移植仕様は改造4項目とこの限定coreから始める。

## 外部資料

- [霜月信明によるSFC機体構造の調査投稿（2014）](https://medaka.5ch.io/test/read.cgi/gameurawaza/1383096877)。pointerとrecord位置の探索手掛かり。consumerは提供ROMで独立確認。
- [第三次スーパーロボット大戦(SFC) バイナリ改造wiki](https://w.atwiki.jp/kotan2132/pages/13.html)。具体byteと変更・表示の観測記録。アムロpointer・5能力・直感のラベル根拠。
- [レトロゲームラボラトリー 2025-09-06](https://www.retrogamelaboratory.com/2025/09/3_028625193.html)。反撃AI・回避力の解析者自身の記録。今回はAI処理の証明には用いない。

WebからROM/BIOS/新しい実行softwareは取得していない。Ghidraは起動していないため、既知CPY P-code問題にも依存していない。

再実行のCLIと既存frontendの依存関係は[再現入口](REPRODUCTION.md)を参照。

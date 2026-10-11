# PS1単品第3次: 仕様・データ構造の実素材解析

対象は提供された **SLPS-02530** の boot EXE。Complete Box と同一とは仮定しない。SFC版を仕様正本にして再構成するための **PS1側の現状調査** であり、ここで見つかったPS1値を移植仕様の正解にはしない。

## 入力・範囲

- SHA-256: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`
- 1,230,848 bytes、payload 1,228,800 bytes、load `0x80010000`、entry `0x80054274`
- RAM→EXE file offset: `RAM - 0x80010000 + 0x800`
- 原本・セーブは変更しない。EXEを実行するfull-game検証、クリア、互換性網羅は本解析では行っていない。
- ISO候補ファイルは先頭128 bytesまでread-only確認。多数が自己相対archive directory形で、まず必要な能力・成長・改造データがboot EXE内に見つかったため、大量のasset展開は行わなかった。
- 公開物は自作parser/model/test、addresses、hash、少量の数値例と集約値のみ。EXE、抽出table一式、ゲーム画像、生成された逆コンパイル全文は含まない。

## 結論と確度

| 項目 | 結果 | 確度 |
|---|---|---|
| 機体能力 | 自己相対table→record→effective-stat builder→debug表示のconsumer chainを確立 | 静的確認済み |
| 改造増分・費用 | 5項目の系列と累積処理を確認。段階は4bit | 静的確認済み |
| 改造上限 | menuで5/10切替。汎用flag index68の値による | 条件は確認済み、flagの物語上の意味は未確定 |
| pilot成長 | 7 selector、能力ごとの4bit growth-mode、level-1個の増分累積 | 静的確認済み |
| 武器 | 自己相対table、基本攻撃力、改造系列selector、命中補正等 | 静的確認済み |
| 命中・基礎damage | 関連routine、整数丸め順、精神flagの一部を確認 | 静的確認済み。最終戦闘全体は未検証 |
| names | [限定name consumer照合](name-mapping/REPORT.md)でガンダム・アムロ・武器3種を辞書/fontへ接続 | 少量対象を確認、全codec・同名variantの稼働条件は未検証 |

Ghidra PSX言語の既知のload-delay問題を考慮し、主要dataflowは自作word decoderでMIPS命令と照合した。Ghidra decompiler表示単独を実CPU実行証明にしない。独立CPU実行の結果は[比較総括](../REPORT.md)とintegrationの各runtime結果を参照する。

## 1. table addressing

共通resolverは `0x800697BC`。entry addressを `e = table + 4*(id & 0xffff)` として、`e + little_endian_u32(e)` を返す。base-relativeではなく **各entry自身からの相対offset**。

| table | pointerのRAM | pointer先 | slots / unique records |
|---|---|---|---:|
| robot | `0x80021458` | `0x8002145C` | 408 / 408 |
| pilot | `0x80027E6C` | `0x80027E70` | 400 / 399 |
| weapon | `0x8002BD58` | `0x8002BD5C` | 1331 / 1330 |

slot数は最初のrecordまでのgap÷4から推定し、全slotのtargetがpayload内・record開始以降に入り単調であることを確認した。これは登場する機体数や使用可能武器数ではない。pilot/weaponにはalias entryがある。固有recordの全fieldの意味や使用到達性を保証しない。

## 2. robot record → effective stats

builder `0x800B627C` は `ROBOT_WORK` 配列pointer `0x8013BD34` の `30*slot` を読み、IDからbase recordを引き、改造・強化パーツ等を反映する。debug表示の `MELT_ROBOT_WORK` はこのbuilderを `0x80077E40` で呼ぶ。

| 能力 | base record offset/type | effective struct offset | debug consumer | 加算helper / cap |
|---|---|---|---|---|
| 移動 | `+0x18 u8` | `+0x24 u8` | `0x80077EAC` | `0x800B8A5C` / 99 |
| 装甲 | `+0x1C u16` | `+0x1E u16` | `0x80078180` | `0x800B8B30` / 65535 |
| 運動性 (dex) | `+0x1E u16` | `+0x22 u16` | `0x80077E8C` | `0x800B8A90` / 999 |
| 限界 | `+0x20 u16` | `+0x20 u16` | `0x80077E6C` | `0x800B8B68` / 999 |
| 最大EN | `+0x22 u16` | `+0x1C u16` | `0x80078168` | `0x800B8AFC` / 999 |
| 最大HP | `+0x24 u16` | `+0x1A u16` | `0x80078150` | `0x800B8AC4` / 65000 |

数値はlittle-endian。helperは **加算値0なら何もしない**。従ってcap超の入力baseも0加算時には自動修正しない。通常値に対しての飽和挙動と異常入力全般の保証を混同しない。

少量例: robot ID1 (RAM `0x80021AF2`, file `0x122F2`) は移動6、装甲120、運動32、限界185、EN100、HP1500。後続の[name consumer/font照合](name-mapping/REPORT.md)でガンダムと確認。外部のComplete Box用アドレスをこのIDの名前の証拠には使わない。

## 3. 改造の増分・費用・menu limit

`0x80033D70`→増分table `0x80033D80`、`0x80033D74`→費用table `0x80033DE4`。各5系列×10個のu16。系列順は限界、装甲、EN、HP、運動。builderは改造段階数ぶん先頭から加算する。

- 限界/EN: 初めの4回は+5、それ以降の6回は+10
- 装甲: 1回+50
- HP: 1回+200
- 運動: 1回+3

| 能力 | 5段/10段までの増分 | 5段/10段までの累積費用 |
|---|---:|---:|
| 限界 | +30 / +80 | 9,000 / 38,000 |
| 装甲 | +250 / +500 | 53,000 / 203,000 |
| EN | +30 / +80 | 9,000 / 50,000 |
| HP | +1,000 / +2,000 | 36,000 / 116,000 |
| 運動 | +15 / +30 | 36,000 / 136,000 |

費用consumer `0x800A83BC` は現在のeffective段階と変更後のwork段階の差分を積算。selector順はHP, EN, 運動, 装甲, 限界で、tableの物理順と違う。

`ROBOT_WORK` の段階storage:
- HP: `u16(+2)>>13` と `u16(+4)&1` を連結
- EN: `u16(+4)>>1 & 15`
- 装甲: `u16(+4)>>5 & 15`
- 限界: `u16(+4)>>9 & 15`
- 運動: `u16(+4)>>13` と `u16(+6)&1` を連結

menu上限は `0x800A6398–0x800A63B0`。state pointer `0x8013BD3C` の `+0xA8 bit3` が0なら5、1なら10を `gp+0x24F` に保存する。gpはstartup `0x800542F4–F8` で `0x8013BCF0` に設定される。汎用flag getter `0x800697F8` のMSB-first indexingではflag68に相当する。武器側のcapも同条件で `gp+0x250` に設定。

増分menu `0x800A8790`, `0x800A885C`, `0x800A8904`, `0x800A89C8`, `0x800A8A64` が現在段階とこのcapを比較。全項目10段判定は `0x800A831C`。**10個のtableがあるだけで全状況10段改造可能とは結論しない。flagの設定シナリオ/実際の解禁時点は未追跡。**

## 4. pilot baseと成長

builder `0x800B3E90`、成長加算 `0x800B46C0`。

- workはpointer `0x8013BD38` から12 bytes/slot、ID `+0 u16`、level `+2 u8`
- selector sのgrowth-modeは `record[5+(s>>1)] >> (((s+1)&1)*4) & 15`
- root pointer `0x80032A80`→`0x80032B4C`。同じ自己相対resolverを2回使い、能力selector→growth-mode→byte増分列を得る
- level Lが1以下なら0、L>=2なら増分列先頭のL−1 bytesを累積
- builderのbase offsetsはselector 0..6の順に `0x0B,0x0C,0x0D,0x13,0x0F,0x15,0x11`
- selector0/1はu8+growthを255でcap、他はu16+growthを999でcap
- effective offsetsは順に `0x0E,0x0F,0x10,0x12,0x14,0x16,0x0C`

戦闘での使われ方からselector0/1は武器flagで選ぶ2種類の攻撃能力、2は命中側、4は回避側、5は両側の反応項、6はSPと推定される。日本語UIの項目名/個人名は未照合。builderはこの後に特殊能力bonusも加えるため、parserの `base_plus_growth_capped` は最終表示能力ではない。

数値例はpilot ID2の1/2/10/50 levelに限定して `rule-evidence.json` に収録。全pilotデータを配布しない。

## 5. weapon

builder `0x800B84B8`。effective weaponsはrobot effective structの `+0x2C + 20*slot` に置かれる。

- record `+5 u16`: base攻撃力 → effective weapon `+4 u16`
- record `+8 &15`: 攻撃力改造系列selector。pointer `0x80033D78`→`0x80033E48`、20 bytes/系列
- record `+7 byte`: 命中補正。hit計算時はsigned8として扱う
- record `+1 bit4`: pilotの2種類の攻撃能力の選択
- record `+0x0B`: 4種の2bit武器適応値。builderで順序を組み替える
- ID1のbase攻撃力400、改造系列1。後続の[name consumer照合](name-mapping/REPORT.md)でガンダム装備のビームサーベルと確認

## 6. 命中計算 `0x8007B17C`

通常の整数範囲で、effective能力を入力として以下の順序。関数はunit slot/weapon slotからbuilderを呼ぶので、単純なpure-functionではない。

1. 防御側のひらめき (`UNIT_WORK+8 bit20`) があれば即0
2. 攻撃項 = min(限界, pilot命中側能力+機体運動) + min(限界,pilot反応項) + 100 + signed武器命中補正
3. 防御項 = min(限界, pilot回避側能力+機体運動) + min(限界,pilot反応項)
4. 差×地形係数/100を整数化し、さらに×サイズ係数/100を整数化
5. 集中 (`+8 bit23`) は攻撃側+30、防御側−30
6. 特殊能力ID0x4EがありHP<=最大HP/8の側は±10。このIDの日本語名は未照合
7. 負値を0にする。攻撃側撹乱 (`+8 bit25`) と引数1 bit7はそれぞれ半減
8. 最大100。攻撃側必中 (`+8 bit19`) があれば100。ただし先頭のひらめき判定を越えない

精神のfield名はdebug `UNIT_WORK` の文字列・load/shift consumerで照合。ひらめき: `0x80078460–74`、必中: `0x80078420–34`、集中: `0x8007852C–40`、撹乱: `0x800785A0–B4`。

## 7. 基礎damage `0x8007B598`

通常経路の非negative能力入力では、各段階でinteger divisionする。最後にまとめて丸める実装と等価でない。

- attack = weapon power
- attack = trunc(attack × 武器適応係数 / 100)
- attack = trunc(attack × 選択pilot攻撃能力 / 100)
- attack = trunc(attack × 攻撃pilot気力 / 100)
- attack = trunc(attack × 攻撃機体/pilot合成適応係数 / 100)
- defense = trunc(装甲 × 防御pilot気力 / 100)
- defense = trunc(defense × 防御合成適応係数 / 100)
- damage = max(0, trunc((attack−defense) × map係数 / 100))
- 引数1 bit7があれば半減。その後通常経路は10..65000にcap

signed除算は0方向へ切り捨て。主要MIPS算術区間は `0x8007B994–0x8007BACC`。合成適応helperは `0x8007BC0C`。機体/pilotのどちらかの選択ratingが0なら0、そうでなければ2者の平均を切り捨て、rating1/2/3/4→60/80/100/120%。武器適応rating0/1/2/3→0/40/70/100%。terrainの日本語区分名は未復号。

synthetic例: weapon1001、武器適応70、pilot123、気力127、合成適応80、装甲456、防御気力119、防御適応100、map90。attack中間値は700→861→1093→874、defense542、最終通常値298。ゲームtableの転載ではなく端数順検査用の人工入力。

注意:
- 後段には被害量を残HP差へ制限するflag経路、0を返す特性経路がある。名称はまだ断定しない
- 呼ばれる `0x800B3E88` は当該EXEで常に0を返すstub。2者差によるpercent補正はこの版では実効0
- `0x800B627C` は鉄壁field `UNIT_WORK+8 bit26` を見て装甲を加算する。従って上の装甲入力はbase recordでなくeffective値
- 後段の魂・熱血・critical等は次節で別routineとして追跡。**このroutine単独の式を最終damage式と呼ばない**
- 自作 `battle_arithmetic.py` は通常・非overflow範囲の中核だけ。state構築、全flags、special zero/absorption経路、後段処理を実装した完全互換エンジンではない

## 8. 後段の戦闘結果組立 `0x8009510C`

基礎damageのcallerを辿り、以下の順序を確認した。全特性/全callerを網羅したものではなく、原本による戦闘画面との照合はまだ行っていない。

1. `0x8007B17C` の命中率を `0x8007C798` の当否判定へ渡す
2. `0x80098224` でcritical判定しresult bit2へ保存
3. `0x8007B598` の基礎damageを得る
4. 魂 (`UNIT_WORK+8 bit27`) なら×3。それが無い場合のみ熱血 (`bit17`) で×2
5. criticalなら×15/10（整数切捨て）。result mode条件による半減
6. `0x80097CEC` のbarrier候補判定、`0x80098140` の半減特性、`0x80098034` の回避特性などを処理。能力IDの日本語名は未照合
7. 正のdamage1..9を10へ引上げ。0は0のまま
8. てかげん (`UNIT_WORK+8 bit22`) で攻撃pilot `+0x12` が防御pilot `+0x12` より大きい場合、残HP10を維持する制限
9. 特定の吸収flag経路以外は残HPまでに制限し、result `+2/+4` にu16保存

魂/熱血/てかげんのfield名は残存debug表示のconsumerでも裏付けられる。魂: `0x80078618–2C`、熱血: `0x800783A4–B4`、てかげん: `0x800784E4–0x80078500`。criticalに使うpilot `+0x12` は技量相当という推定がさらに強まる。

critical計算は攻防pilot `+0x12` の差＋武器critical table補正、特殊能力0x4E低HP時+50、算術右shift2、1..100にclamp、random値との比較。確率rateを直接Bernoulli probabilityと等置するには乱数境界検査も必要。

## 9. 命中率と実際の当否は別の移植対象

**`0x8007C798` は毎回独立の単純な率比較ではない。**

- rate6..95で `bucket=(rate−6)//10` の9 bucketを使用
- `UNIT_WORK` のarmy fieldを使い、RAM `0x8015D730 + army*99 + bucket*11` の状態をread/write
- 先頭byteが列位置、その後10bytesに0/1/2を保存。状態から当否をそのまま返す場合と、random値を用いて列を組み直す場合がある
- initializer `0x8007C730(army,bucket)` は対象11bytesを `[0,2,0,...,0]` にする
- rate0..5/96..100はこのbucket経路外。0/100の端点shortcutもある
- random供給の呼出先 `0x8010A7F0` はBIOS `A0:2F` へのtrampoline

これはstatic control/dataflowの結果。状態の更新がある以上、命中率表示の式だけをSFC仕様へ変えても当否履歴の仕様が残る。別途の[原命令実測](../integration/ps1-hit-scheduler-runtime/README.md)では128回の戻値/状態が独立modelと一致し、61回は新しい乱数呼出なしで当否を返した。全bucket sequenceやBIOS乱数の分布までは未検証。SFC側の当否routineとの比較を独立した項目とする。

## 10. flag68のscenario候補

汎用set helper `0x800BA49C` の唯一の直接call siteは `0x800B9E88`。subhandler `0x800B9E6C` はscript引数のu16を読み込む。VM table `0x8011DC08` のopcode0xD0がdispatcher `0x800B9E28` に対応し、subtable `0x80122B60` のsubopcode0がsetへ進むため、flag68 setの候補encodingは `D0 00 44 00`。

`THIRD/3_SCE.BIN` を作業領域にのみ抽出してhashを固定し検索した。size684344 bytes、SHA-256 `7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95`。自己相対start/endペアから71blocksと推定。

候補は2か所のみ:
- file `0x32E7`、block1 (`0x23BC`開始) 内 `+0xF2B`
- file `0x99C99`、block64 (`0x98DD0`開始) 内 `+0xEC9`

`inspect_scenario_flag.py` で同じ入力から再現できる。**byte一致だけからVM命令境界、実行到達性、stage名、通常進行の解禁タイミングは確定しない。** 後続の[限定VM解析](flag68/REPORT.md)でblock64のentry2から命令境界まで確認し、人工scriptのflag setを原VM6件で照合した。stage名・通常進行の解禁条件は引き続き未確定。

## 検証と再現

1. 許可された手元の対象EXEに `python scripts/inspect_srw3_rules.py boot.exe --output rule-evidence.json` を実行。hashが違う入力は拒否する
2. `cd scripts && python -m unittest -v test_rule_inspector.py test_battle_arithmetic.py`
3. 必要なら既導入・実行許可済みGhidra/PSX loaderで `TargetFunctions.java` に明示entryだけを渡して限定確認する。全体autoanalysisは使っていない

結果:
- parser synthetic tests 7/7 pass
- selected arithmetic synthetic tests 10/10 pass
- real inputの全table pointer bounds/alias/monotonicity確認、選択サンプルと集約値の生成成功
- Ghidra限定4 runs: 13.31s / 311,212KiB、11.35s / 254,020KiB、11.45s / 257,692KiB、11.05s / 256,260KiB。いずれもtimeout無し・exit0
- 上記Python testsは実MIPS全戦闘実行の証明ではない。別途のRedux helper照合と区別する

## 次の解析境界

優先度は、flag68候補のVM命令境界/到達性、pilot/robot name tableのencoding、命中履歴schedulerと後段damage特性の限定実行照合。SFC値との比較は確認済みの能力・改造・成長selector・整数中核から始められる。既存のPS1 menuや演出資産を維持したままどのconsumerをSFC仕様へ差し替えるか、今後の実装点を選ぶための土台になる。

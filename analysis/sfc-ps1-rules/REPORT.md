# SFC第3次 → PS1単品第3次: ルール差分の最初の実証

2026-10-11。仕様正本はSFC版。PS1の第一候補は単品版 **SLPS-02530**。F/F完結編のルールを採用する判断はしていない。

## 結論

**基本能力の数値を置き換えるだけではSFC版の遊び方を再現できない。** 改造の段階数・価格・能力の上がり方、成長データの表現、地形補正、命中・ダメージ計算、命中率から当否を決める処理に別々の差がある。PS1の画面・演出を活かす場合も、これらを独立した移植単位として扱う必要がある。

これはゲーム完成や最終エンジン選定の報告ではない。提供された実データから対象routine・consumerを特定し、一部の原命令を独立エミュレータで照合した結果である。同じIDの機体・パイロットが両版で同一人物/機体だとは仮定していない。

## 入力の固定

| 入力 | SHA-256 | 同定 |
|---|---|---|
| SFC ROM | `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34` | 1,572,864 bytes、headerなし、通常LoROM、SA-1なし。末尾0.5MiBのmirrorを含むchecksum F0B1が一致 |
| PS1 boot EXE | `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7` | SLPS-02530、load 80010000、entry 80054274 |

PS1ディスクの製品番号・トラック・検証履歴は[工具検証](../../validation/ps1-tools/real-inputs/README.md)を参照。hashと内部整合性の一致は、外部の既知良品dumpとの真正性照合を意味しない。

## 追加で確認した対象・境界

[同一対象と境界の比較](integration/NAME_AND_BOUNDARY_REPORT.md)では、SFC機体ID39とPS1 ID1をガンダムとして接続した。基礎HP・EN・装甲と武器3種の威力は一致し、限界は145/185。SFC反撃のraw直感・HP切上げ境界をbsnes34件、名前/武器list/glyph転送を25件、PS1 flag68の原VM経路を6件追加確認した。全scenarioや同名pilotの稼働variantは未確定。

続く[戦闘境界の比較](integration/COMBAT_BOUNDARY_REPORT.md)では、PS1の防御/回避選択核96件と命中末尾128件を独立実行し、SFCと異なる判断条件・cap前の回避半減を確認した。同名3武器は命中項が一致しても、SFC unsigned値とPS1 signed補正でbyte表現が異なる。SFCの集中・必中・ひらめき境界46件も追加確認し、確定当否時にも進むPRNGとPS1 schedulerの省略経路を区別した。さらにpolicy入口の条件を比較し、PS1のlevel比較とSFCのHP半分条件の違いを確認した（元byte移設branch slice108件）。

## 1. 改造の差は数値・段階・価格・menuの4層にある

両版で可能な最初の5段を比較した。能力上限に達しない人工条件での合計であり、特定の同一機体を比較した表ではない。

| 能力 | SFC: 5段の増分 / 費用 | PS1単品: 5段の増分 / 費用 |
|---|---:|---:|
| HP | +1,500 / 55,000 | +1,000 / 36,000 |
| EN | +50 / 10,000 | +30 / 9,000 |
| 限界 | +50 / 15,000 | +30 / 9,000 |
| 装甲（戦闘に使うscale） | +250 / 71,000 | +250 / 53,000 |
| 運動性 | この改造4項目には存在しない | +15 / 36,000 |

- SFC: 各項目3bit、4項目、通常7段。HP +300、EN/限界 +10、装甲raw +5（戦闘時×10）。
- PS1: 各項目4bit、5項目。menu上限は状態flag68により5/10段。HP +200、装甲 +50、運動 +3。EN/限界は最初4回 +5、その後 +10。
- SFCのHP9999は改造前のmenu拒否条件。算術routineの飽和は65535であり、9999へ丸める実装ではない。人工入力HP9900から10200になることも独立bsnesで確認した。
- PS1の能力加算helperは加算0ならcapを適用せず無変更。通常の正の加算のcapと、異常base入力の扱いを分ける必要がある。
- PS1の10段解禁時点は未確定。原VMでのflag書込み6件、block64 entry2の命令境界に加え、selector64・読込済みbufferからentry2を選ぶ局所経路を[6caseで照合](ps1/flag68-entry/REPORT.md)した。selector64になる物語上の条件・時期は未確定。block番号をシナリオ番号とみなさない。

対応コードと再生成可能な比較は [compare_upgrades.py](integration/compare_upgrades.py)、[upgrade-comparison.json](integration/upgrade-comparison.json)。

## 2. 地形は同じ平均計算ではない

| 対象 | SFC | PS1単品 |
|---|---|---|
| 機体・pilotのrating表現 | 各3bit、0..7 | 選択fieldを抽出。今回の限定実測は0..4 |
| 2者の合成 | 和0..14から30,35,…100%を選ぶ | どちらか0なら0%。それ以外は平均を切捨て、rating1..4を60/80/100/120%へ |
| 武器のrating→係数 | 0/40/50/60/70/80/90/100% | 0/40/70/100% |

この表のratingは内部コードであり、両版の同じ数字・A/B等のUI表記が同じ適応を意味するとは未確認。空/陸/海/宇等のslot名もまだ対応付けていない。武器使用可否の前段判定は別なので、算術上の係数だけから攻撃可能性を推測しない。

PS1の合成helper `8007BC0C` はglobal mode0/7/8/9により別のfieldを選ぶ。限定入口（引数mode0）を原命令のままReduxで100ケース実行し、係数・field選択・入力不変が一致した。SFCのlookup/consumerは実ROMと自作限定interpreterから確認し、戦闘coreの18代表入力を独立bsnesでも照合した。地形全経路の実行検証ではない。

## 3. 能力・成長・戦闘coreの構造も異なる

### 成長

- SFC: 5能力、各3bitの成長pattern、増分は4bit。呼出側の生level byteをstep数として累積して255で飽和する。
- PS1: 7 selector、各4bitのgrowth-mode、増分はbyte。level−1個を累積し、能力により255/999で飽和する。さらに特殊能力bonusが後から加わる。
- 表示levelと保存levelの対応、日本語能力名の全対応、同一人物の成長曲線比較は未完了。構造差を確認した段階であり、単純に「PS1は1レベルずれる」とは言わない。

### 命中・ダメージ

SFCのdamage coreは、pilot攻撃×10と武器項を足してから気力・適応を掛け、防御側は装甲×10に限界でcapした操縦/反応を足す。PS1の通常damage coreは、武器威力にpilot攻撃能力・気力・適応を順に掛け、各段で整数除算する。基本的な加算/乗算関係と丸めの位置が違う。

SFC命中coreは直感を使い、最終core値のcapは255。PS1の命中率routineは機体運動性とpilot能力、反応、限界、精神等を使い0..100へ制限する。SFCのcore値をそのまま最終画面表示と呼んではいけない。

PS1の後段callerには魂/熱血、critical、防御・barrier・回避特性、てかげん、残HP制限がある。両版の中核式だけを「最終ダメージ式」として移植仕様に固定しない。詳細・命令位置・確度は [SFC](sfc/REPORT_ja.md) と [PS1](ps1/REPORT.md) を参照。

## 4. 命中率と実際の当否を分ける

SFCの通常攻撃・反撃の最終当否sliceは、共有の64word疑似乱数stateから得た値をmod100し、補正済み命中値より小さいかを比較する。原命令を既存bsnesで240ケース実行し、rate境界、mod100、state pointerのwrapを確認した。PRNGを使うため統計的独立を主張しない。また分身等の前段・critical等の後段で別の乱数消費があり、「攻撃1回につき乱数1回」とも言わない。

PS1の `8007C798` はrate6..95で陣営別・確率帯別の履歴領域を読み書きする。表示命中率の式を置換しても、この実際の当否制御が残る。SFC体験維持のための独立した変更対象になる。原initializer・scheduler・OpenBIOS randを無変更のまま呼び、陣営/隣接bucket/境界率を含む128回が独立状態modelと一致した。61回は新しい乱数を呼ばず既存列から当否を返した。固定seedの限定sequenceであり、実ゲームの率分布や公平性を測定したものではない。[実測と再現](integration/ps1-hit-scheduler-runtime/README.md)。

## 5. 確認の層

| 検査 | 結果 | 証明する範囲 |
|---|---:|---|
| SFC原命令→自作限定65816 interpreter→数式 | 1,367入力一致 | 改造147、成長1,120、戦闘core100。独立実装のエミュレータ検証ではない |
| SFC原成長/戦闘core→既存bsnes | 18+18件一致 | 成長のnibble順・飽和、coreの負値/整数丸め/最大積。全入力域ではない |
| SFC原改造routine→既存bsnes | 35/35一致 | 飽和・境界・実unit sample・人工WRAM record |
| SFC原当否/乱数routine→既存bsnes | 240/240一致 | mod100と通常/反撃の限定当否slice |
| PS1原能力加算helper→Redux/OpenBIOS | 54/54一致 | 6能力のcap、0加算、他fieldの不変 |
| PS1原地形helper→Redux/OpenBIOS | 100/100一致 | mode別field選択と合成係数、限定引数 |
| PS1原当否scheduler→Redux/OpenBIOS | 128/128一致 | 全状態396bytes、乱数562戻値のreplay、他陣営/bucket非干渉 |
| SFC反撃の防御/回避slice→bsnes | 34/34一致 | raw直感/装甲のstrict境界、HP切上げ、policy入口。武器AI全体ではない |
| SFC名前resolver/武器list/glyph転送→bsnes | 25/25一致 | pointer6、list1、glyph18。全UI/codecではない |
| SFC集中/必中/ひらめきの限定slice→bsnes | 46/46一致 | override順、回避半減、直感飽和、確定当否時のPRNG進行 |
| PS1原VM flag書込み→Redux/OpenBIOS | 6/6一致 | 自作script、flag67/68/69、bit保持。scenario/menu到達は別 |
| PS1原E8 handlerのentry選択/VMへの受渡し→Redux/OpenBIOS | 6/6 case一致 | 実block64の私有copy。archive命令実行前で停止。各caseでE8を2回 |
| PS1防御/回避のpost-call判断block→Redux/OpenBIOS | 96/96一致 | 予測値を人工入力。65/76・比率70/71・残HP境界。全AIではない |
| PS1命中末尾→Redux/OpenBIOS | 128/128一致 | 回避/かく乱の半減、100cap、必中。ひらめき早期returnは別 |
| PS1 policyの原byte移設slice→Redux/OpenBIOS | 108/108一致 | 元29命令/5branchを監査。前処理・callees・全AIは未実行 |
| 再現用Python tests | 101/101成功 | parser・名前・model・保存結果・元入力hash検査。全戦闘の証明ではない |

自作fixtureは原本から作る私有の派生コピー。比較する元routineの対象sliceを変更せず、別領域の自作bootstrapから呼び、結果だけを観測する。SFC当否fixtureは命中後branch入口にreturnを置き、critical以降へ進めない明示的な境界を持つ。原本・セーブは変更していない。市販BIOSの取得・使用は不要だった。SFCでは自作SMP待機loop、PS1では承認済みOpenBIOSを用いた。実機やゲーム通しプレイの結果とは区別する。

Ghidra PSXのload delayとGhidraSNESのCPYに既知の意味差があるため、decompiler/P-code単独を判定の正本にしない。実命令・数式・独立実行を区別して保存した。

## 6. 次の実装判断に必要なこと

1. ガンダムと先頭3武器は[名前consumerから対応付けた](integration/NAME_AND_BOUNDARY_REPORT.md)。同名アムロslotや他の機体/武器は、シナリオ・portrait等を含めて候補を絞る。ID一致での一括変換を避ける。
2. SFCとPS1の防御/回避選択核を分離できた。policy入口の主条件も比較した。武器AI・特殊gate・必要な入力adapter、残りの精神・criticalと後段処理は引き続き別の比較対象。現在は移植範囲の全量見積もりができる段階ではない。
3. 成長・戦闘coreの独立bsnes代表入力は18件ずつ確認した。次は同一機体/表示levelの対応を付けた実データ側で、必要な境界を絞る。
4. 原本を変更しない小fixtureで、まず改造4項目と当否処理をSFC仕様として再現できる接続点を選ぶ。ゲーム全体パッチはまだ作っていない。
5. シナリオ・分岐・敵配置・資金/経験値・UI/演出の比較は別の単位で扱う。F/F完結編の見せ方を参照してもSFCルールに自動採用しない。

[再現入口とファイル一覧](INDEX.md)

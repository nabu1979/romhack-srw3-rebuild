# 戦闘だけをSFC準拠にする場合の依存表

2026-10-11。私有draft。PS1単品SLPS-02530のmap・配置を維持し、キャラ/機体能力と戦闘計算をSFCへ寄せる新しい範囲に絞る。方式A/B/Cの採用は未決。原本変更、emulator実行、接続試作、GitHub更新は行っていない。既存資料の「全scenario変換」は今回の要件から外す。

能力fieldの英語key/「操縦」等の名称は既存の意味ラベルであり、全項目を原UIから再確認した名前ではない。数値offsetとconsumer上の役割を契約として扱う。

## 結論

map/配置の変換を省けても、PS1の状態をSFC戦闘入力へ読むadapterは残る。特に「pilot IDとroster slot」「SFC直感/操縦とPS1側能力」「地形の意味」「成長基準」を同一視しない。能力の数値と計算式は同時に接続する必要があり、PS1の攻撃能力をそのままSFCの加算項へ入れる試作はSFC互換とはならない。

最初のデータ接続入力は、既に名前と能力consumerが対応する **アムロ/ガンダム/ビームライフル、表示L8の人工対称coreケース** を1件に限定する。SFC由来の能力を両側へ用い、準備済み係数を全て100としたcore期待値は **damage 650 / hit 57**。これは最終damage・命中当否・自然ゲーム内の期待値ではない。

## 1. 確定対応と、同一性を断定できない境界

| 対象 | SFC | PS1単品 | 確認できた範囲 |
|---|---:|---:|---|
| ガンダム | unit39 | robot1 | 名前consumer/辞書/fontと基本能力。HP1500、EN100、戦闘scale装甲120、移動6は一致。限界145/185。 |
| ビームサーベル | weapon52 | weapon1 | ガンダムの武器list→stat→名前。威力400、命中の武器項130。 |
| ビームライフル | weapon56 | weapon2 | 同上。威力550、命中の武器項100。 |
| バルカン | weapon362 | weapon3 | 同上。威力300、命中の武器項145。 |
| アムロ | pilot3 | pilot151/181、別に全base0のpilot10 | 151/181は同名・同base/growth。第1話配置の宣言keyは181。宣言から同じlive pilot/portrait/年代とは認定しない。 |
| ブライト/ホワイトベース | pilot18/unit176 | 配置key152/robot52候補 | 名前と宣言参照。PS1 C7登録候補の通常到達は未証明。 |
| カイ/ガンキャノン | pilot19/unit68 | 配置key159/robot16候補 | 同上。 |

ID、name ID、roster slot、unit-on-map slotは別の名前空間。名前一致だけでalias/年代/同名variantを統合しない。元資料の3人の配置差は、今回map/配置を変えないので変換課題にはしない。

根拠: [同一対象](../../../integration/NAME_AND_BOUNDARY_REPORT.md)、[第1場面](../../../integration/FIRST_SCENARIO_REPORT.md)。

## 2. 戦闘の依存表

「技術的未確定」は調査で答えるもの。「仕様選択」は複数の正しい実装があり方針が必要なもの。既知のSFC規則を再び選択事項にはしない。

| 項目 | 既知の対応/表現変更 | 接続に必要なもの | 技術的未確定 | 未決の仕様選択 |
|---|---|---|---|---|
| pilot | SFCは直感raw＋成長5能力。PS1は7selector、攻撃は武器flagに応じて2種、特殊能力bonusが後から加わる。SFC直感をPS1反応等で代用しない。 | stat ID crosswalk、SFC能力の準備・幅・limit cap、表示値との整合 | 全人物/稼働variant、全能力UIラベル、特殊能力の完全な対応 | SFCに対応がないPS1人物の扱い。既存campaign初期levelをSFC成長へ入力するか、初期levelも個別に移すか |
| 機体 | ガンダムのSFC armor raw12→戦闘scale120。SFC HP/EN/限界/armorは16/8/8/8bit、PS1は主にu16。PS1運動性に同じ役割のSFC独立fieldはない。 | SFC基礎能力と改造からcombat effective値を生成。PS1表示/HP/EN storageへ明示変換 | 全機体、size slot、特殊機体属性、強化パーツの作用 | SFCにない機体/パーツ/運動性menuを残す場合の意味 |
| 武器 | 52→1、56→2、362→3。SFC威力u8×10→PS1 u16。命中はSFC unsigned130/100/145、PS1 signed+30/0/+45。 | 武器list/ID crosswalk、威力・射程・資源消費・適応、命中operandの意味を変換 | 射程/弾数/EN/必要気力/特殊効果の同名全field一致、SFC側の武器強化仕様 | 対応のないPS1武器/武器強化の扱い |
| 地形適応・map補正 | SFC: 機体/pilot各3bit×5slot、和0..14→30..100%。PS1: 非0ratingのfloor平均→60/80/100/120%。武器はSFC8係数とPS1 4係数で異なる。 | **PS1のtile・機体移動状態を、SFCの戦闘適応slotとtile補正へ読むadapter**。mapの形/座標を書き換える必要とは別 | 空/陸/海/宇等のslot名、mode0/7/8/9の全意味、PS1 tile対応、武器使用可否の前段 | PS1にだけある地形種の意味、SFC相当のtile補正をどこまで適用するか |
| 改造 | SFC4項目3bit/通常7段。PS1 5項目4bit/flagで5・10段。増分と価格が違う。HP9999はSFCの事前menu拒否で、計算飽和は65535。 | SFC stage/cost/gainを保持し、PS1 menu・packed storage・saveへ整合させる | 武器/パーツを含む全強化、既存save読込時の全経路 | 5/10段解禁をSFC7段に変える時のmenu/既存save変換。旧PS1改造を引き継ぐか新規開始限定か |
| 成長 | 両版の表示levelは内部値と同じ数字。SFCはL個、PS1はL−1個を累積。SFC5群/3bit/4bit増分/255cap、PS1 7selector/4bit/byte増分/255または999cap。 | 同じLからSFC成長を計算する。単なるlevel±1変換にしない | 全成長curve、経験値→level更新、max level、保存/復帰の全経路 | PS1の初期/増援levelや難度補正を保持する境界。基礎能力だけでなく成長を移す方針は今回範囲に合う |
| 精神/特殊効果 | SFC必中9/status1000、ひらめき10/0800、集中12/0400。PS1同名consumerはunit+8 bit19/20/23。集中はSFC直感+50/255cap、PS1最終命中±30。 | 意味単位のstatus変換、適用順、SP/持続/解除の所有者 | 3精神のSP消費・解除全経路、他の精神、critical/barrier/吸収等のSFC後段、pilot習得リスト | SFCにないPS1精神/特殊能力を残すか置換するか。全効果を移す段階分け |
| RNG/当否 | SFCは64word＋pointerの共有XOR PRNG、mod100<補正命中。0/100でも当該sliceは1draw。PS1 rate6..95は陣営別bucket履歴、0/100に省略経路。 | SFC当否/状態遷移。表示演出のPS1 drawと戦闘drawの干渉を防ぐ所有契約 | SFC初期化/全draw順/critical・前段分身、PS1表示側draw、副作用、保存 | seedを何から作るか、SFC戦闘streamとPS1の残存処理の境界。元表現130Bは安全な追加RAM量の証明ではない |
| 経験値/資金/撃墜報酬 | 両版の経験値・資金の式/更新連鎖は未対応。自然1戦闘の観測はHPだけ。非撃墜だから報酬0とは断定できない。 | 計算責任と1回だけの適用責任、level up→能力再計算、saveへの接続 | 式、倍率、加算/制限、撃墜/修理等のtrigger、writer、level閾値 | 「戦闘に関わる」の報酬/成長まで含む範囲。限定core入力の合格を報酬移植の合格にしない |
| 反撃/AI・結果適用 | SFC防御選択はceil(coreDamage/2)<HP かつ armorRaw×5>raw直感。PS1は予測命中/被害率等。通常PS1では表示後にresult+2からraw HPへ1回確定。 | 選択核へのSFC入力、final result/flags変換、HP writerを1者へ固定 | 武器選択AI全体、全special経路、EN/弾数/気力/SP/報酬のwriterと順序 | PS1配置/行動順維持とSFC戦闘AI移植の境界、A/Bの所有方式 |

武器命中を「SFC値−100」でPS1 signed8に収める案にも表現域制約がある。SFC raw228..255は+128..155になりsigned8へ入らない。確認済み3武器が収まることを全武器へ一般化しない。互換coreへSFC unsigned値を直接渡す表現ならこの制約自体を避けられる。

根拠: [SFC構造/core](../../../sfc/REPORT_ja.md)、[PS1構造/core](../../../ps1/REPORT.md)、[戦闘境界](../../../integration/COMBAT_BOUNDARY_REPORT.md)、[level基準](../../../integration/LEVEL_BASELINE_REPORT.md)、[精神](../../../sfc/spirit-hit/REPORT_ja.md)、[RNG](../../../sfc/hit-resolution/REPORT_ja.md)、[所有と未観測副作用](../../../integration/AB_PROTOTYPE_PROPOSAL.md)。

## 2b. 評判上の論点から追加する未確認の境界

以下は範囲を決めるための確認項目で、CBの一般的な評価を実入力SLPS-02530の仕様根拠にはしていない。採用/撤回の一括承認もない。

| 論点 | この実入力での確認状態 | 残る依存と選択 |
|---|---|---|
| 資金/改造費/精神 | 機体4項目のSFC改造費とPS1 5項目費用、一部3精神は前表の通り。資金獲得・精神全体は未対応 | 費用だけでなく資金供給/習得/消費SP/持続までをどう揃えるか。判明済みの数値差と評判を分離する |
| 2回行動 | 両版の条件・閾値・行動消費writerは今回未確認 | 反応/成長を移すと行動回数へ影響し得る。mapと配置の維持は、行動回数の保持または移植の決定を意味しない |
| MAP兵器 | 両版の範囲/対象選択/多対象damage・報酬適用/弾薬消費経路は今回未確認 | 通常1対1coreから全対象処理を類推しない。通常戦闘に続けて移すのか、既存を保持するのかは未選択 |
| NT武器の使用条件 | NT能力/習得level/武器資格判定と表示の対応は今回未確認 | pilot成長・特殊能力・武器可否の依存。使用可否を威力/地形係数だけで再現しない |
| 反撃行動の選択を保持 | 自動防御/回避の主分岐差は確認済み。選択UI全体や自由度の比較は未確認 | PS1側の操作上の選択とSFC側の計算/AIをどこまで併用するか。保持はまだ承認されていない |
| 改造引継ぎを保持 | 乗換/変形/後継機への引継ぎ対象・時期・packed stage更新は未確認 | stage7化/費用変更/既存saveと独立に、引継ぎpolicyを決める必要がある |
| 修理/補給の経験値を保持 | 当該行動の経験値式・trigger・level差補正・writerは未確認 | 戦闘報酬/成長loopへの影響がある。通常攻撃の経験値と同じ経路とは仮定しない |

これらを残す案は、SFC能力/計算を核にPS1の一部利便性を使う混合仕様として検討できるが、現段階ではどれも採用していない。

## 3. 最初の1入力

`paired-input.json` と `build_pair.py` に、元入力から再生成する小さい数値fixtureを用意した。

- SFC pilot3 / unit39 / weapon56。対応先の識別候補はPS1 pilot181 / robot1 / weapon2。
- 表示L8、無改造、パーツなし。SFCの8stepで操縦47・命中77・攻撃34・反応73・SP86、直感200。HP1500、EN100、限界145、装甲raw12、威力550、武器命中100。
- 同じ能力を攻撃/防御両側へ用意。気力100、武器適応/機体pilot合成適応/tile damage/tile hit/size係数を全て100で**直接注入**する。精神/critical/特殊能力/反撃AI/当否/報酬はcore外。
- SFC準備値: 攻撃340、武器550、防御240、命中側277、回避側320。
- core: damage=(340+550)−240=650、hit=100+277−320=57。
- 将来のPS1上SFC互換coreも、**この同じSFC入力**から650/57を返すことが最初の比較条件。まだPS1では実行していない。

補助診断として同名PS1のL8 base+growthだけを既存PS1 modelへ入れるとdamage430/hit87。ここには既存builderの後段特殊能力bonusを入れていないので、原PS1実戦の予測値として使用しない。異なる式へ元のPS1能力を入れた比較は、SFC能力移植の代用にならない。

### この入力で解消しない3つの不確かさ

1. **名前/live identity:** PS1 181は第1話宣言key。C7登録の自然到達、実roster slot・map unit slot、同名151との用途は未解消。人工入力ではrecord181を明示しており、実戦同定を装わない。
2. **level:** L8はSFC初期アムロの宣言値を使うtest選択。PS1で実際のアムロが現在L8であるとは主張しない。将来の実戦はPS1のlive levelを読むか、初期levelもSFCへ換える仕様を先に決める。
3. **terrain:** 100係数は地形対応の仮認定ではない。両版の同じslot番号、同じ「A」表示、地面らしい画像を同じ意味とは扱わない。PS1 mapを維持してもtile/移動mode→SFC補正の解明は必要。

## 4. 自然戦闘に進む前の境界

既存GM/ハヤト戦の336/326は、result→表示→実HPの配線証拠だけに使う。SFC期待値ではなく、今回の650/57と比較する同一条件でもない。最初の接続をその自然戦へ移すなら、両側pilot/unit/weapon・level・改造・気力・status・地形入力と、SFCの該当後段処理を確認する必要がある。

既存通常経路ではresult+4が表示で消費された後、+2が実HPへ適用される。+4=0をHP適用済みと見なさず、SFC側で先にHPを書いて原commitも走らせない。EN/弾数/気力/精神/報酬の所有が未解明なら、成功の呼び方は「core入力/計算」または「HP表示接続」に止める。

この入力抽出段階の成果は、依存表、1件の再生成可能な人工input、未解決の名前/level/terrain境界まで。後続の独立PS1 fixtureは別の実行結果として親reportへ記録する。自然scenarioやmap/配置の移植成功とは分ける。

## 再生成と検査

- `build_pair.py --rom <所有SFC> --exe <所有boot.exe> --output <存在しない新規JSON>`
- 公開JSONだけ: `python -B test_pair.py`（元入力が必要な3件はskip）
- 元入力照合: `SRW3_SFC_ROM=<所有SFC> SRW3_PS1_EXE=<所有boot.exe> python -B test_pair.py`。`-O`でも同じ検査を行う。
- 入力hash gateと前後hash一致を検査。新規JSON以外の原本や既存成果へ書かない。
- 計算と抽出の検査であり、original CPUの新規実行・save/load・表示接続・実PS1互換性の検証ではない。

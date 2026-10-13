# Live ID/level → SFC準備値 adapter: 有限静的・host検証

2026-10-13。通常damage関数[8007B598,8007BC0C)だけを候補範囲にした。新しいゲーム/native実行、EXE/媒体生成、原入力・save変更、外部writeは0。TIM/parser/helper配置/native skip解析、別carrier/未知RAM探索には接続していない。

## 結論

**能力生成と有限host比較は成立。現在案はcode2296B＋data40B＝2336Bで、1652B枠を684B超えるためnativeへ渡せない。**

これは一つの完全な実装案の実寸であり、1652B内の全設計が不可能だという下界証明ではない。容量に合わせて必要な入力guardをobserverへ隠したり、後続helper領域を使用したりしていない。生成候補はPython内のbytesのみ。公開成果に命令payloadや原bytesを含めず、候補のEXE/patch/binaryを出力するAPIも設けていない。

- 既存compacted builder:788B
- native guard・live level lookup:764B
- SFC scalar core:124B
- 元PS1 fallback:312B、byte同一
- 既存compacted tail/epilogue:308B
- source生成準備値:38B＋alignment2B
- 合計2336B、超過684B
- in-memory候補SHA256:0d1feea4944d29fe859712c712ad0dbad37bddccb2cffab99e1119acc3af01ac

## 有限範囲と入力所有

同定済み2組とlive level1〜4だけ:

- PS1 robot211/pilot170/weapon784 → SFC robot115/pilot20/weapon178
- PS1 robot224/pilot322/weapon825 → SFC robot135/pilot161・169の同一能力record/weapon51

161/169の片方をcampaign identityとして選んでいない。record alias集合を保持し、別recordになった場合は生成を拒否する。campaign初期level政策は未選択。既存PS1 live levelを診断入力に使う。

native選別は既知actual callerの62→7/slot1、7→62/slot2に限定する。対応IDだけを理由に他map slot/組合せ/全level/全地形へ広げない。宇宙は既得semantic変換PS1 slot3→SFC slot1、mode9、既知movement・座標、tile24、factor100。元ROMの同名宇宙class候補24/36/37/38で100が一致する既得根拠を引き継ぐ。数値rankの同一視や不明地形の100化ではない。

build時にpinned SFC ROMから基礎能力と高nibble先のL個の成長項を読む。attack/piloting/reactionを各255cap、その後defense=armor_raw×10＋min(piloting,limit)＋min(reaction,limit)。PS1のL−1個成長へ変換しない。jointはsource pilot/robot宇宙rankから導出する。

runtimeはnativeのlive robot/pilot IDを確認し、live levelで対応する準備値行を読む。気力はlive raw pilot byteを読み、既存prepared moraleとの一致と0〜200を確認する。SFC側武器威力はsource base420/350だけ。元PS1武器改造段階やprepared weapon powerはSFC計算に使わない。一方、共有builderを残すため、元builder/fallbackが武器改造データを読むこと自体は残る。武器改造メニュー・費用・表示を変更した成果ではない。

未対応caller/方向slot/robot/pilot/weapon/level/宇宙条件、機体改造・variant・partsは計算前に元PS1 fallbackへ戻す。全失敗分岐で元s-registerを保持する。既知base pointerは元builderがすでに使うものを再利用し、任意破損pointerの安全性は主張しない。

追加store、stack frame、永続stateはいずれも0。HP/EN/ammo/result writerを追加・置換していない。元表やshared growthへ生成値を書き込まない。他consumer影響が未確認の能力表上書きを容量解決策として採用していない。

## 生成する8行

1行はu8 attack / u8 joint / u16 defense。GM4行、敵4行の順で32B。続けてu16武器base2個、u8 weapon_percent2個の6Bを置く。計38Bを40Bにalignする。

- GM L1:(14,90,185)、L2:(16,90,187)、L3:(18,90,189)、L4:(20,90,191)
- 敵 L1:(12,95,167)、L2:(14,95,169)、L3:(16,95,171)、L4:(17,95,173)

格納値は能力準備値であり、325/357等のdamageや固定方向係数ではない。武器space_percentはsourceで双方100と確認してから式をspecializeする。別値なら生成拒否。式は:

core = max(0, (10×attack＋weapon_base)×joint_A×live_morale_A − defense×joint_D×live_morale_D) //10000

積を各段階で/100しない。最大attack積11,160,000、defense積3,438,000でu32内。負差は比較して0にしてから除算する。tailへはs1=core、s2=51EB851Fを渡す。tailのPS1 clamp、精神/特殊等は残り、core-only検証をSFC最終battle全体の同値とは呼ばない。

## 764Bの責任別内訳

同じ命令が複数fieldを検査するため、下記は現在の実装セクションの集計であって必要最小byte数ではない。詳細はvalidation.jsonのbyte_sectionsにある。

- 今回native fallbackに必要なcaller・方向slot・ID・weapon・level・宇宙・機体改造parts選別:504B
- 準備値行addressと攻守選択:100B
- 旧native診断から維持したsaved result pointer/flags:32B
- 旧observer profileをnativeに戻したhalf/linked・neutral status・raw/prepared morale一致:88B
- 既得SFC数値域0〜200のlive morale読取とrange:40B
- 任意破損pointer、全game/campaign安全性等の新しい製品guard:0B

504Bには、packed unitのrobot row/movementと同じwordに含まれる既知座標・flags、robot ID/改造と同時に比べる低位flagsも含む。これらを一つずつ独立した必須guardへ増やしたわけではない。40Bの気力rangeはnumeric adapterの有限域で、全製品状態保証ではない。

88Bの旧observer条件を以前どおりobserverへ戻す変更をするなら、その保証変更を明示する必要がある。これだけを戻しても現在案は2248Bで596B超過。実際の成果は全764B版であり、この縮小版は生成・採用していない。

## 静的に分かる縮小余地

sourceのactor×levelごとに「攻撃分子=(10×attack＋weapon_base×weapon_percent//100)×joint」「防御分子=defense×joint」を準備することは可能。両方uint16内で、8行×4B=32Bになる。方向や最終damageでなく、live ID/levelで選ぶ能力由来の分子である。runtimeはlive moraleを掛け、積差後に/10000するため、今回のsource丸めを保てる。

既存の68B scalar core形を再利用できるため、現124Bから56B減。武器pointer選択16Bとdata8Bも不要になる。合計80B減の2256B、なお604B超過という静的見積もり。さらに旧observer88Bを戻しても2168B、516B超過。この係数LUT版は数式・幅検査のみで、新native候補として生成したものではない。

既存PS1の312B coreは乗算途中ごとに/100するので、SFC準備値だけ差し替えてそのまま共用すると丸め・意味が変わる。PS1 fallbackを保ったままそのcoreを消したと数えない。既存builder/helper順・副作用とtailを維持しながら追加で回収できるbyte数は、この成果では確定していない。停止中helper配置解析や未知領域探索を再開する根拠にはしない。

## builder内へguardを分散する余地

現在は既存788B builderを完走してから追加guardが読む。既知本体にはUNIT_WORK base、unit→robot row、robot→pilot rowのload、packed unitのmovement・座標、mode/tile判定があり、追加guardと読取の重複がある。これらの読取り点で比較して、一部再読・base再構築を減らす検討余地はある。

一方、元通常damage本体内の直接loadにraw robot ID/pilot ID/live levelはない。既存本体はrow indexをbuilder helperへ渡すため、ID/level確認を既読register再利用だけで消せる根拠はない。local prepared morale（sp+379/+3A9）、s1 tile、s7 factorは今回すでに再利用している。prepared ID/level fieldのraw入力との意味同一性は今回の範囲で新たに確認していない。

早いguardのrejectで元coreへ直接飛ぶと、まだ実行していないbuilder/helper副作用を飛ばす。対象外でも元helper順・引数・storeを完走する構造を守ることが必要。helper間の合否/row情報はcaller-saved registerへ保持できない。既存frame/callee registerのlivenessを確認して安全に保持するか、元builderへ再合流する分岐を設計する必要がある。今回の新state不要案を黙って追加stateへ変えない。

この分散設計のbyte削減は未実装・未実測。採用には5caller whole-hostとdelay/ABI比較の再実行が必要で、fitを確定した案とは扱わない。新helper解析・別配置探索は行っていない。

## 検証

通常Pythonと-Oで各19 tests合格。集約JSONは完全一致。

- pinned source-derived8行が既存独立live_adapter referenceと一致
- 8行のgrowth/cap/alias/widthと未知ID/level/terrain、source mutationを検査
- 2方向×両level1〜4×気力7組=224 scalar casesでSFC式一致
- ID/level/weapon/space/改造parts等のnegative61 casesが元fallback
- 既知5callerでfallback500 casesが元core/live registersと一致。actual callerではunsupported levelを与えてfallbackを比較
- whole-function81 cases:SFC32、fallback49。opaque helperの順・declared引数、builder read列、全store、callee保存・stack・return一致
- saved L4/L2・気力100は元PS1 336/326、新SFC core325/357
- full2296B codeのload/branch/HI-LO delay、helper target order、元store ABI列、元fallback312Bのbyte同一性を確認。40B dataは命令としてdecodeしない
- 独立reviewで追加222命令/72 syntactic pathsを確認。将来縮小時に旧generator padding後へdataを追加してしまう潜在不具合を修正し、1600B仮想code＋40Bdata＋12Bpaddingのregression testを追加

whole hostはoversize命令列が既存helper PCと重なる問題を避けるため、純粋なinstruction-mapのkeyをabstract座標へ移して比較する。これはhost bookkeepingのみで、PS1 RAM候補・別carrier・実helper配置の提案ではない。メモリへnative payloadを書いていない。実helper本体、native interrupts/cycles、HP/EN/ammoの実commitは実行していない。

## native一戦へ渡す条件付き計画

**現在は容量gate不合格なので起動しない。** 次の実行は以下の前提を満たす案ができてから別途扱う。

1. code/data全体が元1652Bに収まり、後続8007BC0C以降を変更しない候補を確定。必要native guardの保証範囲とobserver条件を分け、同じhost/ABI/negative testsを再実行し、候補SHAと差分範囲をfreezeする。
2. 実行が認められた場合だけ原版不変の別名生成物を作る。既得手順でfresh bootして既存GM一往復へ進む。古いsnapshotがcodeを復元するため、snapshotロードだけで候補実行を認定しない。
3. actual call前にID/level/weapon/mode/改造parts・live moraleを記録し、lookupのL4敵/L2GM行とcore325/357を確認。予測ほか4callerはPS1のまま。予測値統一は次段階。
4. PS1のhit/RNG・critical・盾/特殊・outer modifierは残す。普通命中・非critical、非致死、必要modifier中立を観測して受入れ判定する。amount一致だけで全helper中立を認定しない。逸脱時はraw/resource commit前に停止・破棄するobserverが必要。
5. 中立条件の同一往復なら条件付き期待値はGM HP575、敵HP443、EN80/91、GM ammo8→7を1回。既存writerの対象・回数を確認し、追加HP/EN/ammo減算をしない。新state/save fieldは不要。これは未実行の計画であり、今回の成功結果ではない。

## 再現と成果

PHASE65_PRIVATEに許可済みprivate入力root、PHASE65_REPOにrepo rootを明示する。名前を再利用しているのは既存selfcode import契約のため。入力はinputs/ps1-original.exe、inputs/sfc-original.sfc、resource-natural-battle/battle24-start-one-battle/initial.ram。各SHAは生成/host fixtureで検証する。

このdirectoryで:
- python -B -m unittest -v test_source_stats test_candidate
- python -O -B -m unittest -v test_source_stats test_candidate
- python -B generate_candidate.py
- python -B host_validation.py

最後のcommandは詳細host集約をstdoutへ返すだけで、native mediaを生成しない。公開用validation.jsonは詳細からcase列を除いた集約。原bytes/RAM/full table dump/private URLは含まない。

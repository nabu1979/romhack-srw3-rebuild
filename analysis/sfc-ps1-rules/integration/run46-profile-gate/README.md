# run46固定入力gateと既存GM一往復の比較

2026-10-13。保存済みsnapshot・原表・既存consumer/modelをread-onlyで再利用した。ゲーム/CPUの新実行、原本・本人saveへの書込み、新しい原コード枝、TIM/parser/helper配置/native-skipへの接続は行っていない。

## 結論

run46冷凍ビームは、今回のSFC対応条件ではnative一戦profileへ採用しない。対象資格を飛ばした算術診断は252/157だが、自然戦闘の期待damageはnullのまま。

代替は既存battle24のドラッツェ・ビームサーベル→ハヤトGM・ビームスプレーガン反撃の1件だけ。既知target maskの不適合はない。既存能力とcore325/357を再抽出できたが、SFC全資格・現在弾数・特殊防御等は未確定であり、まだnative-readyとはしない。

## run46から新しく固定した数値

- 甲児: PS1 unit4→raw2→pilot row2→人物85、level6、気力100、HP3000、EN175。SFCは既存第1話rosterによりpilot45/robot36/weapon34 slot4。同名robot37へ自動一致させない。
- 敵: PS1 unit63→raw21→pilot row21→人物320、level4、気力100、HP800、EN95。旧battle24の人物322を流用しない。SFC robot135/weapon51 slot0。pilot161/169は名前候補が2件でも能力recordは同一。
- PS1元結果217/226を既存整数modelで再構成。実producer flagsは2/3、commit entry1回。旧結果のHP/ENは2774/583、170/95。
- 甲児active special78は既存extract_actorの60専用guardでは拒否される。実dispatchが既知のbase-stat no-op800B4604と一致することだけを確認し、数値抽出の範囲で受理する。最終効果を中立に変換していない。

SFC current-level診断:

|項目|甲児|敵|
|---|---:|---:|
|成長へ渡すstep|6|4|
|攻撃byte / 10倍|49 / 490|17 / 170|
|操縦 / 命中 / 反応|38 / 74 / 58|34 / 61 / 59|
|直感 / SP / 限界|169 / 122 / 115|160 / 58 / 115|
|装甲raw / 合成防御|30 / 396|8 / 173|
|武器base / 宇宙武器係数|400 / 0%|350 / 100%|
|機体pilot合成宇宙係数|85%|95%|
|tile damage / hit / size|100 / 100 / 100|100 / 100 / 100|
|命中基礎 / 回避基礎|243 / 265|221 / 253|
|基本HP / 最大EN|3000 / 200|800 / 100|

PS1 levelをSFC成長へ渡す既存診断方針であり、製品初期level方針の採用ではない。武器改造は両側のSFC威力から除外し、敵のPS1 stage3/+150は監査情報だけに残す。

主攻撃のcoreは `(490+400×0/100)×85×100 −173×95×100` を10000で切り捨てて252。反撃は `(170+350)×95×100 −396×85×100` から157。hit core130/86。これは資格判定後のcoreへ強制的に到達した場合の算術であり、合法な冷凍ビーム攻撃を意味しない。原版不具合も認定しない。

## 同じSFC fieldでtarget不成立を確定

既存自然SFC入力の保存traceでは、関係maskを通った16候補が全てword1306=0740、selector0E9B=2だった。公開集約にはcountと共通scalarだけを残し、全16行は再生成codeが検査する。

代表のbyte index72/74は座標(22,15)/(22,17)。既存第1話配置表のrobot135/pilot161/level4と座標で一意に対応する。runtimeの未知fieldを新たにrobot IDと呼んでいない。

- 既知combat selector009CD1..009D1Eは同じ1307を読み、Y=7−((byte>>1)&7)、decoded slot=Y−3。byte07ならslot1。既存status UI根拠でslot1は宇宙。
- 既知target selectorは1307&0Eをmask offsetにする。offset6→0038、武器34のmask01C4とのANDは0。
- この自然scanでは先に距離で拒否され、target-mask命令は実到達していない。カテゴリーを保持して接近した場合にもmaskで拒否される、という条件付き静的結論である。
- PS1のraw categoryをSFCへ数値移植しておらず、全map・全「宇宙」状態への一般化ではない。

## 元PS1末尾と同値になる数学的条件

252/157は、命中・非critical・非熱血/魂・非防御・盾/特殊helper中立・吸収なし・予測halfなし・非致死の場合、元PS1 tailの10..65000を変化なく通り、両result halfwordへ同値で保存できる。SFC通常後段も同値となる。

ただし元runの217/226とflags2/3は、変更したcoreのhelper結果やSFC RNGを証明しない。PS1敵には盾資格とspecial60があり、既存fixtureのneutral adapterは自然中立の証拠に使わない。SFC counter hit86には抽選が必要。中立時critical thresholdは1/2だが乱数値・所有がないので結果未確定。hit130も精神/回避/特殊上書きとdraw消費を無視してよい根拠ではない。

具体的な未対応fieldはJSONのrequired_rejectionsへ保存した。PS1 tail sp+3D8、選択weapon+32 bit9、defender sp+364 bits20/80、type byte、PS1 helper結果、SFC1386の精神bits、1306 bit0100、hit/critical draws、特殊result2000/1000等。unknownを0へ埋めず拒否する。

SFC base最大EN200は移植能力値であり、run46の戦闘前currentEN175と別。初期観測200/180をrun46へ代入していない。条件付きdamageだけならHP2843/548になるが、その自然commitを実行した結果ではない。

## GM一候補の切替余地

既存battle24のexact RAMと旧adapterを再実行し、actor・能力・coreの保存結果が全文一致した。PS1敵は人物322、ハヤト170、level4/2、before HP800/900・EN91/80、距離1。run46とは別profile。

- SFC武器51/178のmaskは0DF8/01FF。どちらも0038との交差38で、冷凍の既知拒否がない。
- record0 bit80は両方0なので既知通常候補枝。raw最大range1/3。基本EN0、record9閾値0。元PS1距離1を保つ条件ならrange内だが、同じSFC自然選択が実行された証明ではない。
- サーベルmount2033はgroup8で既知弾数gateを迂回。GMスプレーmount04B2はgroup1、初期弾数8。原SFCの現在弾数fieldは1B06+unit byte index+offset1。PS1の弾数を原SFCの自然実測値として代用しない、という区別であり、PS1実状態をSFC規則へ対応させる限定移植設計を禁止するものではない。
- スプレーrecord0 bit20があり、標的1907 bit80と現在EN1786>=20次第で既知damage0/追加EN20が成立し得る。基本EN0から総EN0を推論しない。
- PS1機体の盾資格は双方にあるが、active special60は敵pilotだけ。GM pilotのactive specialは空。盾資格だけでGMにも盾が発動すると扱わない。当否/RNG・選択/反撃caller条件などの既存証拠の不足を残す。

SFC自然同進行のstate/listが未観測であることと、PS1配置を維持する限定移植の最低要件は別。元PS1の実現在弾数を、明示した対応と所有者の下でSFCルールに従って処理する設計も評価できる。JSONのnot_closedは「既存資料だけでは未証明な点」であり、同じSFC自然戦闘の再実行をnative前提に要求するものではない。

後続の有限gateで、この既存一対の現在弾数・選択/対象/反撃条件・防御属性とmodifier/RNGのうち何がnative1往復に必須かを分け、同じRAM/原表で埋まる分を読む。全武器・他敵・全map・campaign初期level等の将来汎用化へ広げない。この追加読取は今回の保存単位の完了後に分ける。

## 保存物と検査

allowlist: derive_inputs.py、compare_gm.py、test_inputs.py、source-pins.json、run46-profile.json、gm-comparison.json、validation.json、本README。原dump・原命令listing・画面・ROM/EXE/RAM/save・traceは含めない。private入力はhashとsemantic scalarだけで参照する。

9 host testsを通常/-O双方で合格。exact再抽出と繰返し一致、独立sfc_rules.combat_coreとの照合、敵人物322混入拒否、current/maxEN区別、カテゴリー改変拒否、PS1最小10/critical反例、原本hash改変拒否、出力overwrite/symlink/外部path拒否を含む。ゲーム原CPU9ケースの実行ではない。

```sh
export INPUTS_REPO=/path/to/repo
export INPUTS_PRIVATE=/path/to/existing/private-input-tree
python -B -m unittest -v test_inputs
python -O -B -m unittest -v test_inputs
python -B derive_inputs.py --repo "$INPUTS_REPO" --private-root "$INPUTS_PRIVATE" --output new-run46.json
python -B compare_gm.py --repo "$INPUTS_REPO" --private-root "$INPUTS_PRIVATE" --output new-gm.json
```

出力はmodule directory内の新規fileだけ。入力が欠ける/違うhashの場合は拒否し、自動取得・新ゲーム実行・別profile探索はしない。ps1-final/model.pyとfirst-scene/evidence.jsonは今回の疎復元にある既存sourceをpinしており、別環境では同じsourceとprivate captureの適切な配置が必要。

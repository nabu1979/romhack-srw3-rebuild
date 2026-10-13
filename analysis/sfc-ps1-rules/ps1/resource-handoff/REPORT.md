# 自然戦闘1往復の actor・武器slot・弾数/EN確定

2026-10-13。PS1単品SLPS-02530、原版、Redux build396/OpenBIOS。同じ自然controller経路を復元し、GM/ハヤトが敵から攻撃を受けて反撃する1往復を観測した。**アムロ/ガンダムの3武器fixtureではない。** 原disc・入力snapshot/cardは不変。RAM/registerの書換えや本体patchはしていない。

## 結論

- この1往復では、弾数もHPと同じ原commitの中で確定する。GMの弾数は **8→7を1回**。敵側はmap値FFの非管理武器で、弾数storeなし。
- ENはGM80、敵91のまま。ただし「EN writerが動かなかった」のではなく、**各対象へprimary/secondaryの同値storeが1回ずつ、計4回**あった。選択descriptorの総EN/extraは全て0だった。
- **マップ復帰時にはglobal actor配列が次の候補へ再利用されていた。** 遅い時点のglobal actor/slotを、終了した戦闘の書戻し対象として取り直してはいけない。選択・実行・確定で固定した識別子が必要になる。
- 1回の原commit、2回のresource helper、7件の実store、3件のstoreを通らない共有joinを区別した。全件を「1回消費」と丸めて扱わない。

## 1. 成立した戦闘の対象

|actor side|表示上の対象|unit index|raw row|action/weapon slot|ammo mapping|弾数|
|---|---|---:|---:|---:|---:|---|
|0|敵|62|22|1|FF|非管理、storeなし|
|1|GM / ハヤト|7|9|2|1|8→7、1 store|

unit indexとraw rowは別番号。武器slotと武器種IDも別であり、今回新たな武器種IDの確定はしていない。画面ではGM/ハヤト、level2、HP900/EN80、ビームスプレーガン、反撃命中99%を確認した。通常○で「反撃開始」を選択。両側が実際に攻撃を行い、result flagsは3/2、damage336/326だった。両方に命中bit2、撃墜/吸収bitなし。この一例からmiss・防御・回避・cancel等の成立条件を一般化しない。

raw rowの先頭wordやpilot indexも集約へ記録したが、新たな全ID辞書の同定ではない。行のbyte列・RAM本体は公開しない。

## 2. 表示後の確定順

battle24 frame32でproducer2回、battle26 frame284とbattle29 frame116で通常enqueue各1回。battle24–30では今回5種類の資源store点に到達しなかった。**battle31 frame185の1つの原commit**で次の順を観測した。

|順序|loop i / j|実処理|観測値|
|---:|---|---|---|
|1|0 / 1|相手j=GMのHP store|900→564|
|2|0 / 1|元actor i=敵のhelper(unit62,slot1)|FF非管理、弾数storeを迂回|
|3|0 / 1|GMのprimary EN / secondary EN|80→80 / 80→80|
|4|1 / 0|相手j=敵のHP store|800→474|
|5|1 / 0|元actor i=GMのhelper(unit7,slot2)|map1、弾数8→7|
|6|1 / 0|敵のprimary EN / secondary EN|91→91 / 91→91|

helperの実a1は129/130で、bit80が立つ。これはhelper自身のEN減算を抑止し、弾数減算は抑止しない。helper EN storeは0件、後段のdescriptor EN storeは4件。primary/secondaryが同じraw ENへ連続して書くことも、この一例で確認した。

loop bodyのs1=i / s3=jと、helper内部で再利用される同じregister名を混同しない。集約の `register_scope` はこの違いを明示している。単純に「直前HPの対象が直後ammoの対象」と接続すると相手を取り違える。

## 3. 対象の寿命と一回適用

commit中はactor62/7、raw22/9を維持。final map frame300ではglobal actorが63/8、raw21/10へ変わっていた。ただし次の戦闘commitは観測されず、最終mapで停止した。次の戦闘の成立・実行を試したわけではない。

終了した戦闘の**元の確定アドレス**をfinal RAMから再読し、GM HP564/EN80、敵HP474/EN91、GM弾数7が残ることを別に確認した。final actor配列のHP900/800を「前の戦闘のHPが戻った」と解釈してはならない。

原commit入口は1回、loop2回、helper2回。実storeはHP2、ammo1、primary EN2、secondary EN2の計7。全てstore直前の値/期待registerと、検証済み後継PCでの再読値を対応付けた。FF ammo共有join1回、EN抑止共有join2回は実store数に含めない。原helper自体が冪等になる証明ではなく、今回の成功した攻撃/反撃における呼出回数の観測である。

## 4. 再現・監視修正・検証強度

既存自然起動/save/Continue18区間を再現し、122 capture pixel hashと1,074 named RAM range hashが旧記録と一致。接近23区間と戦闘8区間の最終画像も全て旧記録と一致した。論理49区間のsnapshot48接続、battle間の2MiB RAM30接続を照合した。serialized snapshotが過去版と同一であるという主張ではない。

最初の最終300更新はobserverが失敗判定した。原因と訂正を残す。

1. A90のLBUのload delayにより、A94 call前のa0は旧pointer、helper入口ではunit番号になる。旧a0をそのまま等値比較した2件の誤拒否を、LBU元byteを別expected_a0として読む方式に訂正。A90を23番目の命令gateへ追加。
2. A06C/A0ACはstoreを迂回した経路も通る共有join。3件の誤post_without_preを、既知FFまたはbit80と実BNE gate非ゼロが確認できる場合だけskipとして別記録するよう訂正。不明・重複joinは拒否を維持。
3. 自作負対照で見つかったmapping/count読取失敗の未拒否、CUEの未追跡FILE行、EN skipと実branch gateの矛盾も閉じた。

最終300更新は同じ不変snapshotから2回再生して訂正を確認した。新たな戦闘ではない。失敗判定版と両再確認版の最終2MiBは完全一致し、final画像も旧mapと一致。失敗版を成功へ書換えてはいない。

公開の最終自作試験はLua5.4とRedux内LuaJITで143 core＋885 adapter checks、18 scenarios。host runner/summaryは11 testsを通常/-Oで実行。独立レビューも行った。no-game smokeと本作の自然実行は別記録。RAM境界/幅/同値store/欠損pair/古いpointer/FFと0/不正join/読取失敗/原入力保全を試す。あらゆるDMA・host memcpy・全write経路の監査ではない。

## 5. SFC移植の契約への意味

この一例の技術不足だった「実actor/slotは何か、通常commit内のどこで誰の弾数/ENを書き戻すか」は具体化した。SFC側の資源計算をつなぐなら、少なくとも以下を契約にする必要がある。

- 交換識別子、選択済みactor/unit→raw対応、weapon slot、ammo map、元資源値を固定し、後で変わるglobal actorから再生成しない。
- resultの攻撃側とHP/EN対象側、ammoの行動側を区別する。
- SFC側で先に資源を書いた後、元のPS1 writerも走らせる二重適用を避ける。確定所有者は1つにする。
- byte/halfword、FF非管理、同じENへの2 writerを明示する。既存のHP-only契約へ未知値を0として追加しない。

**HP-only契約やnative移植は今回変更していない。** 今回のENcostは0なので正の総EN消費の自然照合は未確認。アムロ/ガンダム入力とのlive対応、miss/cancel/特殊行動の消費条件、SFC側の全cost準備、SP/気力/報酬/event/save接続も残る。SFC式との統合readyや全戦闘exactly-onceは未認定。TIM/parser/helper配置/native skipの停止作業へは接続していない。

## 再現入口と原本保全

- 既存 [phase-trace](../phase-trace/REPORT.md) と [battle-handoff](../battle-handoff/REPORT.md) のcontroller手順。固定参照はcommit `8ff0767`。公開 `replay-plan.json` は同じ入力列/期待画像hash。
- `prepare_gates.py OWNED_EXE NEW_PRIVATE_JSON` は正本hashと23個の命令hashを確認し、private gateを作る。原命令wordそのものはrepoへ保存しない。
- `run_resources.py` は自然snapshotと新規private出力必須。battle24–30では `--expected-commits 0`、battle31では1。原入力/工具/sourceの前後hash、既存出力・alias、CUE参照先を検査する。
- `APP_ROOT=APPROVED_REDUX_ROOT bash run_selftests.sh` は自作fixtureのみ。生成物をgitへ追加しない。`python -B -m unittest test_runner test_summary` はhost試験。
- `summarize_resources.py PRIVATE_EVENTS NEW_SUMMARY` は数値の小集約だけを取り出す。private events/原RAM/snapshot/card/画像をrepoへ送らない。
- `evidence.json` は今回の集約、`validation.json` は工具/原本/source hashと試験結果。詳細証拠はprivate作業領域に保持。原本・BIOS・game assetsの配布は含まない。

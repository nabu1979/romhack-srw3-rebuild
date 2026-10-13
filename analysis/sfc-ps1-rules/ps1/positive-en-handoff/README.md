# 第1話の正EN武器: 原版の通常攻撃・反撃1往復

2026-10-13。本人提供SLPS-02530の原版と、既に検証したRedux396/OpenBIOS・同一read-only observerを使い、**マジンガーZの冷凍ビーム1件**を自然操作で確認した。原本と元snapshot/cardを変更せず、cardは各sliceで使い捨てcopyへ読み込む。RAM/registerの人工変更、関数の強制呼出し、本体改変は行っていない。

SFCの戦闘・育成設計を再現する目的に対する接続調査である。以下のPS1原挙動は、SFCや製品の採用仕様ではない。[現行原則](../../../../requirements/RECONSTRUCTION_PRINCIPLES.md)を参照する。

## 成立した通常1往復

- 味方: unit4 / raw row2 / robot30、マジンガーZ・甲児、slot0 / weapon120「冷凍ビーム」
- 敵: unit63 / raw row21 / robot224、ドラッツェ・兵士、slot1
- 選択UI: EN **175/180**、消費 **5**、気力100、射程1。武器を通常選択し、対象選択・開始決定が受理された。この1入力での自然な使用成立を確認したのであり、全資格を0byteから推論したものではない。
- 攻撃damage217、反撃damage226。敵HP800→583、味方HP3000→2774。両者生存し、mapへ復帰した。
- producer2回、commit1回、loop2回。HP2＋EN4の6 storeは全て正しい次命令で対を成し、拒否0、実行終了0、原入力hash不変。

### 二つのEN writerの分担

|実行順|writerと固定対象|before→after|今回の請求額|
|---:|---|---:|---:|
|1|primary、敵raw21|95→95|descriptorの総EN0|
|2|secondary、同じ敵raw21|95→95|descriptorの追加EN0|
|3|primary、味方raw2|175→170|descriptorの総EN5|
|4|secondary、同じ味方raw2|170→170|descriptorの追加EN0|

primaryは`80095C0C`、secondaryは`80095C4C`。secondary writerの追加額は同sideのprimary descriptor +0x1Aであり、4descriptor表でroleがsecondaryとなる別entryの総EN +0x16とは区別する。実行時には各loopの相手側jがEN対象になり、行動側iを使う弾数/helperとは役割が異なる。今回、元の対象と代替解決後の対象は同じraw rowだった。別rowになる場合はまだ実測していない。

両行動のhelper引数は128/129でbit80が立ち、**helper自身のEN storeは2回とも通らない**。弾数mapは両方FFで弾数storeもない。従って今回の正EN5はprimaryで1回だけ減算され、secondaryが同じ5を再度引くことはなかった。同値store3件を「writer不在」として数えない。

表示上の最大EN180や、第1ターン開始時のEN180を戦闘直前の値として流用せず、選択時とcommit直前の実値175を使う。移動やturn境界を経ているためである。その全回復/移動規則は今回の解析対象外。

## 最小の自然準備と、成立しなかった枝

第2ターンの既存状態ではEN武器の射程へ届かず、敵AIは先行したゲッターよりGMを優先した。これらの試行は戦闘commit0のまま保管し、成立した証拠へ混ぜない。

最終対照は既存の第1ターンsave/load状態へ戻り、マジンガーを通常移動で(4,24)→(4,20)、会話・敵phaseを経て、第2ターンに(4,15)へ動かした。左隣(3,15)の敵へ冷凍ビームを選択した。精神使用や他unitの人工能力変更はない。初期map/配置データは不変であり、試験中の移動は通常プレイの操作である。

### 先のゲッタービームは部分観測として保持

プロトゲッター1のEN10武器でも、primary97→87、secondary87→87を正しいEN pairとして観測した。敵は撃墜され、反撃は実行されなかった。**撃墜後の反撃不在を不具合とは扱わない。**

一方、既存observerの限定HP地点にはstoreを通らない共有合流があり、`commit_hp / post_without_pre`が1件発生した。終了code6。EN4 pair・commit1の直接観測は保存するが、run全体を合格にはしない。未知HP writerや撃墜枝を都合よく補完せず、今回この監視範囲の拡張はしていない。最終の低威力対照は同じobserverのままで合格した。

## 同定したfieldと根拠

正本EXE SHA-256は`c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。既知table resolver、機体搭載wordのslot/ID、武器record+0Dのu16 ENを使い、weapon120=5、869=10を再抽出した。搭載条件maskとqualification byteは両方0だが、これを全使用資格がない証拠にはしない。消費fieldの意味とwriterの役割は[既得EN経路](../../integration/ps1-en-chain/README.md)、[既得弾数経路](../../integration/ps1-ammo-chain/README.md)、[前の自然資源観測](../resource-handoff/REPORT.md)に依拠する。

`extract_selected_weapons.py`はこの2機体の指定slotから選択scalarだけを抽出する。原EXE/header/layout/IDを照合し、新規出力だけに保存する。12件の人工table testが通常/-O双方で合格。正本再抽出2回の全文一致も確認した。

```sh
python -B -m unittest -v test_selected_weapons
python -B -O -m unittest -v test_selected_weapons
python -B extract_selected_weapons.py --exe /path/to/owned-exact.exe --output /new/path/selected.json
```

## 集約と再現の検証

`clean-mazinger.json`と`partial-getter.json`は状態を分けて保存する。`extract_positive_en.py`はsource pin、行動・snapshotの連続性、固定対象、store対、helperの実分岐、終了scopeを照合する。32件の人工負対照を含め、scalar抽出12件と合わせて44 testsが通常/-O双方で合格。最終配置からの実集約再生成も全文一致した。独立レビューで見つかった集約検査の3点は修正・再試験済みで、原ゲームの不具合ではない。

`controller-plan.json`は採用した自然経路とpartial比較の自作ボタン入力・frame数・hashだけを残す。元の第1ターンsave/load地点は前成果の`18-loaded-menu`。各sliceは新規private出力にcardをcopyし、前sliceのsnapshotを通常復元して進める。詳細の私的captureがある場合は次で再集約できる。表示確認は別途人が画像で行い、extractor自身はmap復帰を証明したと出力しない。

```sh
python -B -m unittest -v test_positive_en test_selected_weapons
python -B -O -m unittest -v test_positive_en test_selected_weapons
python -B extract_positive_en.py --observation-root /path/to/private-captures --commit 46-freeze-full-exchange --source-dir ../resource-handoff --expected-status clean --ui-current-en 175 --base-weapon-en-cost 5 --output /new/path/clean.json
```

## 閉じたことと残る境界

閉じたのは、この原PS1の正常1往復で正EN5がどの対象から何回引かれたか、2 writerとhelperの分担、選択時の資源値と最終mapの固定対象を結ぶこと。全EN消費・全戦闘やSFC移植の完成ではない。

- secondaryが正の追加ENを請求するケース、対象が別rowへ解決されるケースは未実測。
- 資源不足、miss、cancel、特殊行動、SP/気力/報酬/event/saveの全連鎖は今回閉じていない。
- SFCの正EN producer・使用成立・消費規則との対応は次の独立調査が必要。
- [host resource shadow](../../integration/resource-shadow/README.md)は以前のEN0観測だけを受理するまま。今回結果を理由に未知入力やnative出力を解禁しない。
- 原版回帰と採用仕様、不具合疑いと確認済み不具合は分ける。今回、新たなゲーム不具合の認定や修正採用はしていない。

公開物は自作code・検証集約・hashのみ。詳細観測、RAM/snapshot/card、画面はprivate作業領域に保持し、原binary・全命令listing・private URLは含めない。再観測には本人提供の同一原版と、前成果からの自然controller経路が必要。

## 次の有限単位: host shadow拡張の条件（未実装）

既存EN0 profileに、今回の**原PS1観測EN5 profileだけ**を追加するhost検証は可能と考える。自由な正EN値を受け付ける変更ではない。

1. source hashを固定した2例を明示選択する。新profileはunit4/raw2/robot30/pilot row2/slot0とunit63/raw21/robot224/pilot row21/slot1、結果217/226・flags2/3、直前EN175/95を固定する。pilot rowは人物IDではない。
2. 2対象とも弾数mapFFなので、旧profileの弾数8→7を持ち込まない。HP2＋EN4とhelper抑止を観測receiptに表現し、資源更新・対象・writer owner・revision・適用台帳を一括検査する。
3. secondary正消費、別rowへの解決、任意のcost、特殊行動、資源不足、SFC入力との混在は引き続き拒否する。Getterのpartial runはstrict profileへ加えない。
4. 正負試験では、主攻撃側と反撃側の取り違え、最大ENと現在ENの混同、二重適用、再利用global、stale row、同値store、資料hash改変を検査する。native出力とゲームへの書戻しは解禁しない。

これは次のhost検証案であり、PS1式をSFC移植版へ採用する判断ではない。SFCの正EN規則との対応を確認する前に製品用の消費adapterとして扱わない。

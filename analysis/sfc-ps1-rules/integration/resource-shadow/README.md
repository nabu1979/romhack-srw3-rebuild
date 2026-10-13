# 固定actor・資源writerの有限host shadow契約

2026-10-13。保存済みの自作集約を使う**HOST-ONLYの回帰fixture**。原ROM/RAMの再読、ゲーム実行、native出力、既存HP-only moduleの変更は行わない。SFCの設計を再現することと、既存実装の不具合を忠実に複製することを区別する。ここに記録した原PS1の7 storeは観測比較用であり、採用仕様やSFC移植済みの証明ではない。曖昧な不具合の独自補正も加えていない。

## 受け付ける範囲

保存された成功した通常攻撃・反撃1往復だけ。

- side0: 敵 unit62 / raw22 / slot1 / mapFF。HP800→474、EN91不変、弾数は既知の非管理
- side1: GM/ハヤト unit7 / raw9 / slot2 / map1。HP900→564、EN80不変、弾数8→7
- side0からside1へdamage336/flags3、side1からside0へdamage326/flags2
- 保存したactor descriptorのprimary/secondaryのtotal ENとextra ENは双方0。この全0例から、将来の非0 ENの所有・減算先を推測しない。helper引数129/130のbit80でhelper自身のEN writerは抑止

`Binding` はactor/row/slot/map、raw先頭のrobot word（敵224/GM211）、pilot row index（敵22/GM9）と自作entity tokenを固定する。robot wordは新たな全ID辞書の同定ではなく、pilot row indexは人物ID322/170とは別。選択配列が最終mapの63/8・raw21/10へ再利用されても、既に固定した62/7への書戻しは変更しない。選択の再利用だけなら受け付け、固定entityのtoken・binding・現HP/EN/弾数・revision・台帳が変わった場合は拒否する。FFは`Ammo.UNMANAGED_FF`という既知の「storageなし」で表し、0やnullには変換しない。

## APIと所有者

1. `saved_fixture()` は明示した保存値と自作token/revisionを返す。`verify_sources(repo_root)` は4依存のSHA-256と、factoryが使用する観測値の投影を照合する。`check_contract.py` は必ずこの照合から始める。
2. `ResourceHandoff` は既存`sibling shadow-handoff/handoff.py`の表示/HP契約を合成する。`queue`→`tick_display`中は資源stateを変更しない。
3. 両表示終了後の`commit_shadow(current, commit_ordinal=1)`だけが新しい不変stateとreceiptを返す。確定ownerはHP/弾数/ENを一括した`('host-shadow',)`のみ。original/nativeとのco-ownershipを拒否する。これはhost宣言の検査であり、実PS1 writerを抑止する仕組みではない。
4. exchange/result/observed-commitの台帳を新stateへ引き継ぐ。同じobjectの再確定、最新台帳を引き継いだ新instanceでの再適用、別IDへの変更による同じ観測の再適用、secondary commitを拒否する。
5. `native_output()`は表示前・表示後・確定後とも必ず拒否する。

HP/ENの対象はloopの相手j、ammo/helperの対象は行動actor i。receiptは元の順序に対応したHP2、ammo1、primary EN2、secondary EN2の計7 storeを持つ。変化したstore3と同値EN store4を分け、弾数FFのwriter不在1、helper EN抑止2も別イベントにする。ENが不変だったことを「writerなし」へ丸めない。counterはhost receipt上の集計であり、PS1永続counterではない。

## 拒否と保証の境界

未知値、bool/float/nullの数値混入、正のEN消費、別の結果/出典、SFC fixtureとの混在、未観測のspecial/miss/cancel/defend、改変binding、古い状態、重複ID、writer共用、未完了表示を拒否する。各負対照は拒否前後のsnapshotが同一であることを検査する。公開binding/state/result/receiptは不変。Python内部のprivate属性を書換える攻撃を防ぐsecurity境界ではない。

保証は**直列host APIと引き継ぐ最新state/台帳の範囲**。独立した古いstateコピーを使う別世界の再実行、thread競合、crash recovery、native save/loadまでのexactly-onceは保証しない。自作token/revision/台帳はnative RAMやsave形式の提案ではない。host側の一括確定は、原PS1の7 storeが原子的だったことを意味しない。

正のEN、他の消費条件、SFC資源計算、flags/RNG、SP/気力/報酬/event/save、native storageとwriter差替えは未確認。TIM解析・native skipの停止作業へ接続しない。

## 再現

このdirectoryで以下を実行する（Python標準libraryのみ）。

```sh
python -B check_contract.py
python -B -m unittest -v test_resource_shadow
python -B -O -m unittest -v test_resource_shadow
```

repo外のdraftを試す場合のみ、`RESOURCE_SHADOW_HP_DIR`を既存HP directory、`RESOURCE_SHADOW_REPO_ROOT`を保存済みrepo rootへ明示する。repo内ではsiblingとrootを解決する。依存hashが違うHP moduleや同名importとの衝突は拒否する。

42 tests。表示drainは各21回で、frame・秒・実ゲーム速度とは解釈しない。hash照合に加え、初期/最終固定資源、actor/slot/map、結果、zero EN descriptor、helper、実store順序/所有者/幅/同値分類、writer不在、最終global selectionを保存集約へ照合する。factoryの誤転記を注入した負対照も含む。

出典は`resource_shadow.py`の`SOURCE_PINS`に固定。`../../ps1/resource-handoff/evidence.json`と`REPORT.md`、既存HPの`handoff.py`と`display_math.py`だけ。元ゲームのextractor/CPU interpreter/emulatorは実行しない。

## 次の最小独立調査案（未実行）

正ENの自然1行動を次の候補にする。まず既知の武器表fieldと保存済み第1話の保有者から、基本ENが正かつ追加特殊条件の少ない武器1件を選べるかread-onlyで確認する。現在のアムロ/ガンダム3武器は基本EN0なので、値を捏造してそのまま正ENの代表にしない。

候補があれば、原版の通常入力・使い捨てsnapshotで1往復だけ観測し、選択actor/slot→descriptorの正総EN→元/解決後対象のstore前後→最終mapの資源値を照合する。既存observerを再利用し、SFCの正EN準備規則との比較は別に行う。同じ第1話状態で成立する候補がなければ具体的な不足を報告し、全scenario/全武器や別saveへ自動拡大しない。

これは次の調査提案であり、native出力やbug修正の採用ではない。[現行の再構成原則](../../../../requirements/RECONSTRUCTION_PRINCIPLES.md)に従い、原版の回帰結果と採用仕様を分ける。

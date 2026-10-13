# 固定actor・資源writerの有限host shadow契約

2026-10-13。保存済みの自作集約を使う**HOST-ONLYの回帰fixture**。既存EN0に、正常に完了したマジンガーのEN5観測1件だけを追加した。自由な正EN値を受け付ける資源計算器ではない。

原ROM/RAMの再読、ゲーム実行、native出力、既存HP-only moduleの変更は行わない。SFCの設計を再現することと、原実装の不具合を忠実に複製することを区別する。receiptは原PS1観測の比較用であり、製品採用仕様やSFC移植済みの証明ではない。曖昧な不具合の独自補正も加えていない。[現行の再構成原則](../../../../requirements/RECONSTRUCTION_PRINCIPLES.md)に従う。

## 受け付ける2 profile

### `Profile.EN0`: 既存例を維持

- side0: 敵 unit62 / raw22 / robot224 / pilot row22 / slot1 / mapFF。HP800→474、EN91不変、弾数は既知の非管理
- side1: GM/ハヤト unit7 / raw9 / robot211 / pilot row9 / slot2 / map1。HP900→564、EN80不変、弾数8→7
- side0からside1へdamage336/flags3、side1からside0へdamage326/flags2
- primary/secondary descriptorのtotal/extra ENは双方0。helper引数129/130のbit80でhelper自身のEN writerは抑止
- HP2＋ammo1＋primary EN2＋secondary EN2の7 store。変化3、同値EN4、弾数writer不在1、helper EN writer不在2

### `Profile.EN5`: 新しい固定例だけ

- side0: マジンガー unit4 / raw2 / robot30 / pilot row2 / slot0 / mapFF。HP3000→2774、EN175→170
- side1: 敵 unit63 / raw21 / robot224 / pilot row21 / slot1 / mapFF。HP800→583、EN95不変
- side0からside1へdamage217/flags2、side1からside0へdamage226/flags3
- actor0のprimary descriptorだけtotal EN5。primary extra（+0x1A）は0。actor1 primaryと、別entryである両secondary-role descriptorのtotal/extraはすべて0
- helper引数128/129のbit80でhelper EN writerは抑止。両者とも弾数storeなし
- HP2＋primary EN2＋secondary EN2の6 store。変化3、同値EN3、弾数writer不在2、helper EN writer不在2

EN5のEN順序はloop0→敵raw21でprimary95→95、secondary95→95。loop1→味方raw2でprimary175→170、secondary170→170。HP/ENの対象はloopの相手j、ammo/helperの対象は行動actor i。EN請求額は**対象actorのprimary descriptor**から取る。secondary writerが使うのは同primary descriptorのextraであり、secondary-role descriptorのtotalではない。全例でextraは0のまま。正のextraや別rawへの解決は受け付けない。

直前EN175を最大EN180で置換しない。Getter EN10の部分観測、任意のcost、他行動、SFC入力との混在は対象外。

## binding、表示、所有者

`Binding`はprofile内のactor/row/slot/map、raw先頭のrobot word、pilot row index、自作entity tokenを固定する。pilot rowは人物IDではない。個々の要素が既知でも2 profile間のbinding/result/provenance混在を拒否する。FFは`Ammo.UNMANAGED_FF`という既知の「storageなし」であり、0やnullではない。

EN0では保存済みglobalが最終mapの63/8・raw21/10へ再利用されても、固定した62/7への書戻しを変えない。EN5の公開集約にはlate-global tupleがないため、保存済みinitialの4/63・raw2/21・slot0/1だけ許可する。EN0のlate tupleをEN5の観測として転用しない。両例とも、資源commitはglobalから宛先を解決し直さず、bound entityを使う。

1. `saved_fixture()`は従来どおりEN0を返す。`saved_fixture(Profile.EN5, repo_root=...)`は新たな保存資料のhashと使用scalarの意味的照合を実行してから返す。文字列や未知profileは拒否する。profileはimmutable enumと完全一致のprovenanceで選び、契約の公開propertyから変更できない。
2. EN0は既存`sibling shadow-handoff/handoff.py`の表示/HP契約をそのまま合成する。既存HP契約はEN5 pairを拒否するため、その制約を弱めず、EN5専用の小さな固定HOST表示adapterをこのmodule内に置く。元の`display_math.py`のenqueue/drainを再利用する。2依存ファイルは無変更でhashも維持する。
3. `queue`→`tick_display`中は資源stateを変更しない。両表示終了後の`commit_shadow(current, commit_ordinal=1)`だけが新しい不変stateとreceiptを返す。
4. ownerはHP/弾数/ENを一括した`('host-shadow',)`のみ。original/nativeとのco-ownershipを拒否する。これはhost宣言の検査であり、実PS1 writerを抑止する仕組みではない。
5. 固定entityのtoken・binding・現在HP/EN/弾数・revision・台帳の変更を拒否する。exchange/result/observationの最新台帳を新stateへ引き継ぎ、同じobjectの再commit、新instanceでの再適用、別IDに改名した同観測の再適用、secondary commitを拒否する。
6. `native_output()`は表示前・表示後・commit後とも必ず拒否する。

## 資料の照合範囲

`verify_sources(repo_root)`は従来EN0の4依存と使用投影を照合する。`verify_sources(repo_root, Profile.EN5)`はその4依存に加え、以下3資料をpinして照合する。`check_contract.py`は両例を検証する。

- `../../ps1/positive-en-handoff/clean-mazinger.json`: clean/complete条件、固定actor・直前EN・descriptor役割、4 EN writerの順序/対象/元row=解決row/cost/前後値/同値分類、helper/弾数writer不在、最終固定EN、HP/producer/enqueueの件数
- `selected-weapon-fields.json`: robot30/slot0/weapon120/base EN5の選択scalar。資格byte0を全使用資格の証明にはしない。Getter行は今回のprofileに取り込まない
- 同directoryの`README.md`: **JSONに含まれない**HP初期/最終値、damage、flags、helper引数を明示的に抽出して照合する。これらをJSON単独の検証結果とは呼ばない

保存元READMEの「host shadowはEN0のみ」「次の有限単位は未実装」という記述はphase55保存時点のcheckpointであり、本EN5拡張の現在の実装範囲はこのREADMEを参照する。保存元はhash維持のため変更しない。

EN5 JSONには各HP storeの順序/幅の詳細やlate globalは含まれない。receipt内のHP配置は既存の有限loop形とREADMEのHP観測・JSONの件数を合成したhost表現であり、JSONで6 store全細目を独立照合したという意味ではない。map復帰はREADMEの画像確認記録によるもので、extractor自身の証明ではない。source hashは自作保存資料の固定であり、新たに原bytesを開くことはない。

## 拒否と保証の境界

未知値、bool/float/nullの数値混入、範囲外、任意EN、正extra、別resolved row、別result/出典、SFC混在、未観測special/miss/cancel/defend、partial Getter、改変binding、stale state、重複ID、writer共用、未完了表示を拒否する。公開binding/state/result/provenance/receiptは不変。Python private属性やmodule内部を書換える攻撃を防ぐsecurity境界ではない。

保証は**直列host APIと引き継ぐ最新state/台帳の範囲**。独立した古いstateコピーを使う別世界の再実行、thread競合、crash recovery、native save/loadまでのexactly-onceは保証しない。自作token/revision/台帳はnative RAMやsave形式の提案ではない。host側の一括commitは原PS1 storeが原子的だったことを意味しない。

SFCの正EN producer/使用成立/消費規則との対応、その他のEN条件、資源不足、flags/RNG、SP/気力/報酬/event/save、native storage/writer差替えは未確認。TIM/parser/helper placement/native skip等の停止作業へ接続しない。

## 再現

このdirectoryで以下を実行する（Python標準libraryのみ）。

```sh
python -B check_contract.py
python -B -m unittest -v test_resource_shadow test_positive_profile
python -B -O -m unittest -v test_resource_shadow test_positive_profile
```

repo外のdraftでは`RESOURCE_SHADOW_HP_DIR`を既存HP directory、`RESOURCE_SHADOW_REPO_ROOT`を保存済みrepo rootへ明示する。repo内ではsiblingとrootを解決する。HP依存hashや同名importが衝突すれば拒否する。

86 tests（旧42無変更＋新44）。通常/-O両方を実行する。EN5成功、actor/結果/costの取り違え、二重課金・適用、stale state、未知profile、source hash改変、factory誤転記、hash以外の資料投影検査、同値store、未観測late tuple、旧HP拒否の維持を含む。副作用を伴う負対照は前後snapshot同一を確認する。表示drainはEN0各21回、EN5各20回であり、実ゲームのframe・秒・速度とは解釈しない。

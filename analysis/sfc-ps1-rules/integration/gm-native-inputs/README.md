# GM一往復: 最小native段階へ渡す入力

2026-10-13。既存battle24 RAM、固定表、既得consumerと保存集約だけを読んだ。新ゲーム・native実行、新しい原コード枝の解析、原本/save変更、外部writeは0。停止中のTIM/parser/helper配置/native skipには触れていない。

## 結論と今回の段階

PS1の現在弾数を明示対応してSFC消費規則のhost入力へ渡す設計は、この1件では成立する。GMは実現在8発、両版の対応武器容量も8で、1回消費の結果は7。敵サーベルは両版とも弾数非管理。原SFCの同進行の自然観測値を得ることは前提にしない。

ただし今回の最小案は、actual result caller8009527Cの同一往復だけにSFC prepared値とdamage coreを接続する診断段階。選択・当否/critical RNG・資源確定はPS1側を保持する。host弾数投影をnative書戻しとして重ねない。これは完全なSFC一戦の移植や、予測/AIまで整合した製品完成ではない。

## 今回必須で、既得read-only入力から埋まるもの

- 同一性: 敵map62→raw22→robot224/pilot322/L4/weapon825 slot1、GM map7→raw9→robot211/pilot170/L2/weapon784 slot2。選択globalも62/7、slot1/2。
- 直前HP800/900、EN91/80、気力100/100。座標(3,19)/(3,20)、距離1。双方UNIT_WORK+8=0000FFFF、packed PS1 counter policy0。原PS1 active specialは敵60のみで、盾資格は双方。数値statusが既知であることを全SFC精神の対応完了とは呼ばない。
- GM弾数: state base[8013BD3C]=8019B9C0、mount800250CEのgroup byte2→map1。8019B9C0+266+18×7+1=8019BB49のu8=8。source容量8、基本EN0。
- 敵サーベル: mount80025410のgroup byte0→mapFF。弾数address/current値はnull。容量field0を現在0発へ、mapFFを255発へ変換しない。基本EN0。
- SFC武器51/178は実装備slot0/2、mount2033/04B2、group8/1、容量0/8、基本EN0/0。既得maskは当該宇宙区分を通り、core325/357、hit core99/86を維持する。今回nativeでSFC hitを使うとはしない。

PS1採用済みresource観測の集約では、GMの8019BB49に8→7が1回（battle31 frame185/seq24）。敵は非管理で弾数storeなし。helper引数129/130のbit80によりhelper EN storeはなく、別descriptor writerは各actorへ2回ずつ91→91/80→80を保存している。非変更storeとstoreなしを区別する。資源ownerを同じまま残せば、今回の8→7について新しいSFC writerは不要。

受入れ時はactor/slotをfreezeし、後のglobal切替を再解決に使わない。変更後も資源writer回数・対象・値を確認する。旧記録の回数は将来の変更後runを証明しない。

## 防御属性の追加観測と投影境界

既存SFC初期WRAM replay_v2_onとseg11_select_kojiは同一SHA447d1a81f652b1548439a610c916bf65103b97cb408c944370331cd5d2cb7b9e。初期配置表の一意な座標で対応する敵robot135/pilot161/L4はbyte72/74、GM robot115/pilot20/L2はbyte10。未知runtime fieldをIDと呼んでいない。

- 敵2体: 1907=0、1386=0100、1306=0740、HP800、EN100、気力100
- GM: 1907=0、1386=0140、1306=06C5、HP900、EN80、気力100
- GM group1の現在storage rawはFF。既得SFC局所gateは未初期化sentinelとして基本容量8を読み込む。今回その初期化をゲームで実行したわけではなく、255発とも解釈しない

この初期観測では双方の1907 bit80が0なので、既知のfresh-result EN20防御producerは不成立。敵に入るスプレーのrecord0 bit20が1でも同じ。しかし初期SFC能力stateがPS1 battle24の進行まで不変である、またはPS1のshield60に等しいという根拠にはしない。PS1 currentEN91はSFC初期100と区別する。

今回SFC特殊防御resolutionを接続しないため、この投影未完了をcore-only段階の実装必須blockにはしない。原PS1の盾・特殊helperを黙って中立化せず、変更後の同一往復で通常命中/非critical・非撃墜・非吸収・必要なhelper/outer中立条件を確認する。最終amount一致だけで全helper中立を認定しない。受入れ不成立なら検証observerがraw commit前に止め、使い捨て診断を破棄する、という検証要件である。停止observerやnative製品guardを実装済みとはしない。

## 新native実行前に設計側が閉じるもの

1. actual callerとexact actor/slot/stateのguard。対象外actualと他4callerへ元処理を戻すこと。既存HP/EN/弾数writerの所有を変えないこと
2. 算術入口の実prepared値を置換する方法と、元register/stack/戻り値の契約。325/357を定数で返す案にはしないこと
3. core出力・PS1後段・result・raw commitの観測点と停止条件。条件が揃えばHPは敵443/GM575、EN91/80、GM弾数7が条件付き期待値。未観測の成功値として扱わないこと

これらは入力の穴埋めではなく、接続方式と実行安全性の設計事項。本資料だけでnative実行を許可/検証したとはしない。

## 完全SFC規則・汎用化まで先送りできるもの

- SFCのstatus/action・hit/critical RNG・能力/特殊flagの意味対応とowner。初期SFCの精神mask0400/0800/1000/4000は双方0だが、それをPS1現在stateへ自動移植しない。敵1306 bit0100ありならcritical threshold3、なしなら6、GM1。今回PS1判定を残すため採否は今のblockではない
- 新たにSFC資源writerを入れる場合の既存writer排他、zero/sentinel等の全境界と特殊EN加算。PS1の0→255 wrapとSFCの0保持は、この8→7の一致から一般同一としない
- 全武器・他敵・全map・campaign初期level・全精神/盾・全counter AI・save移行。これらを今回1往復の前提にしない

## 保存と確認

4件だけ: extract_inputs.py（5つの自作test内蔵）、inputs.json、source-pins.json、本README。raw binary、原listing、private URL、全tableは含めない。元sourceに新たな命令範囲を追加していない。

注意: privateに残るbattle31 eventsは最初の不合格observer試行。8→7の根拠は、修正済みevent SHA221b05306d81ec4ddae3d961627353408891ce59491b12ffcc3b3bf0c08f2216をpinする既存ps1/resource-handoff/evidence.jsonの採用集約を使う。

抽出反復のJSON完全一致、ammo owner/sentinel区別、unknown/0/255投影拒否、原本hash・上書き/外部path拒否を通常/-O各5 testsで確認。新しい原CPUの5ケースではない。

再現にはPHASE64_REPOとPHASE64_PRIVATEでrepoと権限済みprivate入力のrootを明示し、このdirectoryで python -B -m unittest -v extract_inputs と python -O -B -m unittest -v extract_inputsを実行する。未指定時はexact-input testsをskipし、原入力検証成功と扱わない。再抽出はextract_inputs.py --repo REPO --private-root PRIVATE --output NEW_JSON（当directory内の新規fileのみ）。

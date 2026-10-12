# 武器改造の除外境界と、購入・VM復帰の限定検証

2026-10-11。本人指定の「敵味方とも武器改造に関わる部分を全除外」を具体化した。採否基準はSFCの戦闘・育成構造を保つことで、独自に報酬やバランスを調整してPS1追加要素を残す方針ではない。機体改造は別項目、PS1マップ・配置は維持する。

## 結論

武器固有の段階reader・加算・menu subcommand・支払い・preview表示を静的に接続できた。さらに**独立fixtureの8人工case、9復帰checkpoint、機体入力前後2観測**で、次を確認した。

1. 武器購入commitを自作の無操作関数へ向けると、対応3条件で全116人工rowと通貨stateが不変。
2. 同条件の元処理は資金を払い、選択武器の段階とID2の関連rowを更新する。検証器が単に変更を観測できなかったわけではない。
3. 武器候補を有効にしても、別の元機体入力がHP段階0→1、その後の元費用確定が3,000を引き落とす。武器nibbleと他115rowは保持。
4. 別の元非購入cleanup経路はyield後に再開し、VM return stackの深さ1→0で指定した自作callerへ戻る。

**これは全武器改造除去の完成ではない。** 8byte候補は購入commitだけを無操作化し、元VMの成功後の流れを継続する。全reader・menu入口・preview・価格/段階表示の除外、自然操作、save/load、SFC戦闘との統合は残る。本体へ常設していない。

## 静的に分けられた境界

|対象|同定した場所|除外時に気を付ける点|
|---|---|---|
|段階reader|800B8A14、direct参照6件|raw保存値は残せる。威力加算だけ止めても他readerが残る|
|威力加算|800B8550→増分table→800B859C|通常gain tableは20byte/type。SFC base値対応は別途必要|
|武器menu|A9/1B・1C・1D・1E|選択、可否、資金比較、commit。機体A9/06・07・08と分離|
|支払い/更新|800A9ADC|最初に表示が作った費用cacheを引落す。自身では上限/不足を再確認しない|
|改造preview|renderer58/59|価格表示だけでなくraw段階を一時変更して次段階を作る|
|機体改造|別cost table/handler|共通通貨・flag68・builderを一括無効にすると巻き込む|

武器costは**22byte/type・11要素**で、gainの20byte/typeとは違う。元購入の関連row同期もあるため、表示だけ消す、費用だけ0にする、段階getterだけ0にする、という単独変更では全除外にならない。

stage11向け分岐も存在するが、原固定robot408recordの装備listには対応flag80が0件だった。codeの存在を、この単品版で特殊武器を自然購入できる証拠にはしない。custom/runtime listの到達性は未確認。

詳しい原命令・source hash・表の範囲は[reader/加算](consumers/README.md)、[menu/支払い/表示](routes/REPORT.md)、[静的レビュー](review/REVIEW.md)。

## 独立実行の比較

|人工条件|元武器commit|8byte候補|
|---|---|---|
|偶数slot、stage3、資金20,000、費用8,000|資金12,000、選択/関連rowがstage4|資金20,000・全raw/state不変|
|奇数slot、stage10、資金100,000、費用90,000|資金10,000、選択/関連rowがstage11|資金100,000・全raw/state不変|
|不足資金50でcommitを直接呼ぶ|24bit wrapで16,769,266、stage更新|資金50・全raw/state不変|

不足caseは前段を人工的に飛ばした負対照で、自然操作から不足購入できる証明ではない。原版のwrapを都合のよい0制限へ改善していない。stage10→11も人工条件。

機体対照は**入力0→1と支払いを分けて観測**した。支払いだけ残った故障は合格にしない。この3,000や元PS1機体改造段階を最終仕様へ採用したという意味ではなく、武器除外が別の機体機能を壊さない局所対照である。

## VM契約と候補の費用

自作候補は8byte、`jr ra` とdelay slotの `addiu v0, zero, 0x6001`。既存dispatch pointer4byteを候補へ向ける。候補自体の追加data/stackは0byteだが、**fixtureの配置を実ゲームの空きRAMとは認定していない**。

6001はsubcommand1byteを消費して続く命令へ進む契約。単純returnではV0が未定で、資金不足用5003をcommit位置で返すと別形式のoperandを読む。6001の無操作化も取消ではない。次A9/1Cは今回の観測stopへ向けた。

既存の非購入出口800142EA→cleanup800142F3→return opcode08は、別caseで原命令を実行した。原50/01でyieldし、再開してreturn stackをpopする。VM引数pointer、現在opcode、CPU PC/RAは区別して記録する。購入位置からその出口へ安全にredirectできるかは未検証。

## 原命令・観測・人工条件

- 元EXEの23範囲8,058byte、うちcode7,244byteをコピー。codeとdelay slotは無改変。元ファイルは前後hash一致。
- raw3,480byte、通貨state64byteを全比較。配列前後64byte guard、VM隣接3cell、CPU保存register/stack上下guard、26 VM eventsを照合。
- 元actor builderは168byteの限定raw→effective bridgeで代替。ID2を探す元lookup/storeは保持するが、分類に基づく別同期経路は未検証。
- sound処理は中立化し、fadeは人工的に既idle。自然の映像・音声進行やtop menuからの到達は確認していない。
- 同一fixtureの修正確認はCPU case数に加算しない。最終05のみを証拠とする。Lua observed.jsonは事前不存在確認後の通常writeで、同一私有directoryへの競合writerに対する原子的排他は保証しない。

[実行の構成・試行履歴](runtime-contracts/README.md)、[全snapshot/配置の独立監査](runtime-review/README.md)。原EXE、派生fixture、生snapshot、card、tool binaryは公開しない。

## 先行live adapterの上限に関する限定訂正

先行2体固定adapterのnative武器加算にある65000式は、原weapon mutatorの一般的上限ではない。原武器加算は65535で飽和し、65000は後段damageの別上限である。

既存のpower500/420、PS1再構成336/326、SFC prepared core325/357は変わらない。原weapon1331 indexed entries（1330 unique records）×通常stage0..10の最大も15,800で両上限未満だった。先行成果は固定入力の証拠として保持し、その式を任意入力へ一般化しない。新しいhost modelは65535とsum→u16を表現し、誤った65000を負対照で検出する。

## 次の接続単位と止めどころ

1. 計算readerと通常/特殊の改造preview・入口を一組で除外する。今回のcommit fallbackだけを全除去として適用しない。
2. 自然menuからの通常退出/取消/再選択と、旧段階fieldを持つ使い捨てsaveの読込みを確認する。SFC側能力・最終式の接続は別の既存gateを維持する。
3. 原仕様変更が避けられない箇所は差と理由を示して判断する。独自の報酬調整や、元版の奇妙な算術の無断修正はしない。

今回の局所契約は判定済み。未知があるだけで全menu/全game解析へ広げず、上記の必要な接続で次の合否を設定する。

## 再検査

```sh
python -B verify_saved.py
python -B -m unittest -v test_static test_saved
```

公開JSON/hashからの再検査と、所有する原入力・私有snapshotを使うsource/CPU再現は別。各subdirectoryの手順を参照する。新規host102 testsを通常/-O双方で確認した。これは8CPU caseに加算しない。

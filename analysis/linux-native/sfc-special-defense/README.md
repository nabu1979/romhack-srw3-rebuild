# SFC特殊防御: 固定対応組の原source契約

2026-10-18。利用者提供の原SFCをread-onlyで静的確認した。CPU・ゲーム・emulator・旧Redux・observer・保存stateは一切実行していない。原ROM、ゲームsource、saveを変更していない。

## 結論

**固定組のSFC特殊防御資格をsourceから確定できた。PS1のshield skill60をSFCへ持ち込む根拠はない。**

- SFC機体135とGM115は、特殊防御の実consumerへ渡る能力byte `record+7` が両方0。
- SFCの通常攻撃・反撃には、機体能力によるランダム回避、beam無効化、beam吸収が実在する。両機体はこの3資格を持たない。文献に記載がないことから不存在を推定したのではなく、source record→builder→consumer→resultを照合した。
- レビューした通常result producerには、PS1の「機体盾資格＋pilot skill60..68＋確率抽選＋damage半減」に対応する処理がない。SFCのdamage半減は選択/AI防御の枝であり、pilotの盾skill抽選ではない。
- これは**指定した通常result境界の結論**であって、全ゲーム・全script・演出に「盾が存在しない」という証明ではない。名称が未確認の能力を勝手に「シールド」と呼ばない。
- 現行 `ps1_resolved_sfc_ordinary_v1` のPS1特殊資格rejectは正しいまま。SFCに合わせるには別のSFC所有profileで、PS1盾等のhelperを呼ぶ**前**から両方向を所有する必要がある。最後のdamageだけ上書きしてPS1側の乱数消費を残す案はSFC再現にならない。

特殊資格が閉じても、**反撃policyとcriticalのraw flagの自然対応は閉じていない**。固定PS1戦闘の通常actionを理由に、SFC policy00やcritical-half flag0を自動設定してはいけない。詳細は§7。

## 1. 原本と証拠

- 1,572,864 bytes、headerなしLoROM。
- SHA-256 `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`。
- [evidence.json](evidence.json) に27個の限定source範囲hash、選択したpointer cell/recordのhash、少量のfield値と方向別資格を保存。
- [verify_source.py](verify_source.py) は全体size/hashを先に検査し、許可された少量fieldと範囲hashだけを出力する。入力前後の不変も確認。ROM bytes、全table、全disassembly、RAM、元saveを成果物に含めない。
- 幅は65816 native、明示M/X、通常binary arithmeticを前提とする。missからhitへ線形decodeするとM/Xが違うため、`DAD4/DC4A` は実branchのM8/X8状態で別に読んだ。単なる線形dumpを制御flow証明にしていない。

## 2. 対応する固定source

|対象|SFC record file offset|意味のある少量field|
|---|---:|---|
|機体135|22197|能力+7=00|
|pilot161 /169|20E58（同一pointer）|選択L4、直感160|
|武器51|23479|属性word0040、beam20なし、未同定effect10なし|
|GM115|21F11|能力+7=00|
|pilot20|2031A|選択L2、直感165|
|武器178|23A6D|属性word0120、beam20あり、未同定effect10なし|

ID/名前対応、level、気力100は既存の固定対応資料を継承する。L4/L2は今回新たに発見したSFC初登場levelではない。私有PS1状態を読んで新たにlive対応を証明したものでもない。

`00A60F..A614` と `00A7F8..A7FD` は機体record+7のbyteをそのまま `1907+slot` へ保存する。`00A9E5..A9EA` の再準備も同じ。pilot recordはこのbyteのproducerではない。隣の `1906+slot` はpilot直感なので、wordを丸ごと「防御flag」と解釈しない。

- 敵135→GM115/武器51: beam属性なし、受け手能力0、3種類とも資格なし。
- GM115→敵135/武器178: beam属性あり、受け手能力0なのでbeam無効化/吸収なし。ランダム回避もなし。
- この値はsourceに基づく。PS1実効traitやskillの不在を証明したのではない。特にPS1敵のshield bit27/skill60係数1は依然成立する。

## 3. SFCランダム回避の実在と順序

通常 `02DA6C..DAAD`、反撃 `02DBE2..DC23`。

1. 受け手 `1907+slot &04` があり、気力 `1607+slot >=130` の場合だけraw RNGを1回要求。
2. `00AE06` にA=0/M8を渡すと、`00ADCF` の16bit生成器を1回呼んでM8へ戻る。low byteのbit0が1ならresult `4000` を立て、working hitを0にする。
3. その後、攻撃側SFC status `1386+slot &1000` はworking hitを100にする。
4. さらに受け手status `&0800` はworking hitを0にする。
5. この後に既存の別mod100当否drawがある。0/100へのoverrideやspecial成功を理由に当否drawを省略しない。

special結果4000は後の100overrideでもここでは消されない。special drawを後のstatus結果から逆算して0回にしない。`raw&1`はbit条件であり、この研究から系列の統計的独立性を主張しない。

固定2機体は能力04が0なので、気力が130以上になった場合もこの枝自体には入らない。L4/L2やPS1のevasion skillの有無で代用しない。

## 4. Beam無効化・吸収

通常 `02DB43..DBE1`、反撃 `02DCB9..DD3A`。weapon IDの下位10bitで原pointerを引き、選択したweapon recordの属性を読む。

### 無効化

- 武器属性low byte20、受け手能力80、現在EN>=20の3条件。
- result2000を立てる。命中最小1とcritical処理の後、damageを0へする。
- この枝にdamage閾値や確率抽選はない。PS1 barrierの減算量や盾確率を移さない。
- `02D53C..D57E` のcost処理が2000から受け手側costへ20を加算し、255飽和する。primary2000→counter costを先に処理し、primary result8F00でcounterを消す条件なら後半へ進まない。
- ENの本storeは別のcommitで、costを引いてunderflow時0。flag生成だけを実装し消費経路を残すと不整合になる。

### 吸収

- 武器属性20と受け手能力08でresult1000。ここにはEN>=20条件も確率抽選もない。
- result1000ならamountは `min(amount, maximumHP-currentHP)`。通常の「現在HPでcap、同値で撃墜」枝へ入らない。
- `01FF06..FF5F` のresult consumerは1000時にそのamountをHPへ加算し、最大HPへcapする。従って単なるdamage上限ではなく**回復方向**である。
- 演出側も `0284F4..8519 / 0285B0..85D9` が1000をeffect4へ選び、`029512` のdispatchでeffect4はHP加算writer `029561` へ行く。数値jump targetのみevidenceに保持した。

両能力が同時なら両flagが立ち、無効化でamount0の後に不足HP capを通る。これは静的合成の説明で、そうした機体が自然に登場するという主張ではない。HP>maxHPの壊れた状態は自作value modelで拒否する。

UI側 `01CA2E..CA7C` は能力80/08/04を別々の表示selectorへ送ることも確認した。ただし文字/glyphの照合はしていないため、今回の新発見として「Iフィールド」「分身」等のUI名を断定せず機能名で記す。

## 5. 選択防御とランダム盾を分ける

原通常producer `02D10C..D1B1` は、coreの後 `D666` でactionを決め、`DA6C` で当否以後を処理する。反撃のcore後は `DBE2`。action側 `D666..DA6B` と両resolution尾部を別々に読んだ。

- `D6C2`: 作業damageをfloor半分、result0100。
- `D793`: 別policyのweapon fallbackでも同じfloor半分、result0100。
- `D6CC/D80F`: working hitを半分、result0200。
- 前二つはpilot盾skill表もRNGも読まない。反撃尾部には独立したrandom half処理はない。

SFC通常result形成のこの境界に、PS1 helper98140のskill60..68検索や同種の確率半減を加える場所はない。原SFCの「選択防御が半分」という事実からPS1ランダム盾を正当化することもできない。

この限定absenceは、調べたsource consumerとcall順に基づく。MAP攻撃、eventによる結果の上書き、演出、全武器AI/装備の全機能を一律に不存在とする主張は含めない。

## 6. 取りこぼしてはいけない別effect

通常攻撃だけに `02DB87..DBA3` がある。

- 武器属性10がある。
- result高byteのlow nibbleが0。
- raw RNGを1回読み、そのbit0が1ならresult0C00を立てる。

対応する反撃の尾部にはこのblockがない。今回そのUI名・設計意図を確定していない。盾と命名しないし、normal/counterの完全対称を仮定しない。固定武器51/178はともにbit10が0なので、両方向のこの資格も閉じる。

## 7. 特殊資格の次に残る二つの入力境界

### 防御/反撃policy

SFC `1386+slot` low byteC0は、defender prepare `009BAB..9BB1` により`0ED6`へコピーされる。`D678`が読むword`0ED5`の上位byteと重なるため、policyはbitsC000として分岐する。

- 00: weapon AI経路。
- 40: core>=現在HPなら防御/回避核。それ以外は別weapon AI。
- 80: 現在HP<=floor(maxHP/2)なら防御/回避核。それ以外は別weapon AI。
- C0: 無条件で防御/回避核。
- 核は `ceil(core/2)<HP` かつ `armor_raw*5>intuition_raw` なら防御、その他は回避。同値は回避。
- policy80系のweapon候補fallbackには別のdefend halfがある。

さらに `01DD15..DD47` は、選択値からglobal1004 low2を更新し、占有中の味方slot0..26のpolicyC0を一斉更新する。原builder `A56C..A574` もword1003の上位byte、すなわち1004を使って初期policyを入れる。**これはglobal policyの証拠で、PS1の個別counterattack選択をSFC00へ直接対応させる証拠ではない。**

従ってPS1敵先行・GMが手動反撃を選んだという既存事実だけでは、SFC00を自然入力として確定できない。明示した選択済みactionの純source fixtureと、原SFC AIの再現を区別する。SFC00自体も選択武器をそのまま受け入れる命令ではなく、候補一覧・射程・弾数・EN・閾値等を検査し選ぶweapon AIに入る。

### criticalのraw0100

`02DB08..DB0F` / `02DC7E..DC85` は攻撃側`1306+slot` bit0100でreaction差をfloor半分にし、それから+1してcritical thresholdを作る。機体能力byteとは別。

- alternate builder `A751..A765` はscenario入力word16から `((word16>>4)&01C0)|(word16&003F)` をraw1306へ作る。
- loader `01AB78..AB86` はscenarioの8byteをDP10..17へ取り込む。ここではword16 bit1000がraw0100になる。
- 別builder `A567..A569` はcallerが準備したword16をそのまま使う。
- 機体135/pilot169というrecord対応とL4では、このflagの0/1は決まらない。今回UI上の陣営名として独立同定していない。

既存source由来reaction59対54なら、敵方向のthresholdはflag0で6、flag1で3。逆方向はどちらも1。熱血status4000なら自然critical drawを省略する。PS1 raw statusFFFFをSFC statusFFFFとして渡さない。

cap00・明示したSFC status0・選択済み通常actionなら、pre-hit sliceは既存core hit99/86を変えない。これはその前提での局所算術であり、PS1操作からSFC policy/flagが自動で導かれたことにはならない。

### 先行撃墜と反撃draw

`D15D` は0300と0C00を見て反撃計算を選ぶが、8000撃墜だけではそこで止まらない。後の`D53C`でprimary8F00を検査してcounterを消す。従って「先行撃墜なら反撃RNGを初めから消費しない」をこのsourceから仮定してはいけない。全outcomeで非致死のfixtureへ限定する方法と、致死時の正確な計算/表示/取消し順を解く方法を分ける。

## 8. 次の統合boundary

1. 既存hybrid ordinary adapterは変更しない。新しいSFC所有profileを別名で定義する。
2. PS1 hit/critical schedulerとspecial helpersより前でsource対応・両方向・generation/token・action/武器・HP/EN・statusを一括snapshotする。PS1盾が「今回は不発」だったことを資格証明にしない。
3. source-derivedの機体能力byte/武器属性と、liveの資源・status/選択policyを別々に明示する。source00はPS1の同名traitを0と読んだことではない。
4. 自然policyとraw0100を対応させるか、明示したsource-synthetic実験として分離する。未確認値をadmissionのために0へ置かない。
5. SFC RNGのstate/seed/stream/save所有を別契約で閉じる。PS1 special helperを後から呼ばせない。純算術結果だけで発行権限は得られない。
6. 両方向のresultを完全形成してからatomicにpublish。damageだけでなくhit/critical/lethal/action/effectの意味をPS1 consumerへ写し、HP/resourceの唯一writerへ渡す。source flagsをPS1 flagsへそのままcopyしない。
7. 部分的にSFCを公開した後で別方向だけPS1 fallbackにしない。未知source/skill/weapon/effect/link/状態は公開前に全exchange拒否。

この資料は、新しいruntime hookや自然戦闘の許可・成功の記録ではない。現在の有限完了境界は「固定sourceの特殊資格と特殊consumerの静的対応」まで。

## 9. 自作検証

[source_contract.py](source_contract.py) は読み解いた限定sliceの純value model。明示した人工raw wordを入力し、RNG本体を実行/進行せず、状態も書かない。全体finalizerや実ゲームの代用ではない。

[test_source_contract.py](test_source_contract.py) 13 testsを通常Pythonと`-O`で各13/13確認。u16全65536値の選択防御floor、u16全rawのevasion parity、全256能力byte、EN19/20、status優先順とdraw保持、beam無効化/吸収合成、HP同値/0、20追加飽和、無効domain、LoROM境界、ROM identity拒否を含む。実行したのは自作の静的readerと人工scalar testsだけ。元CPUの独立oracleを追加したとは表現しない。

再現: `python3 -B -m unittest -v test_source_contract`。原本のsourcecheckは `python3 -B verify_source.py --rom /owned/exact.sfc --output /new/evidence.json`。出力は新規fileのみ。既存observerやゲームfrontendは呼ばない。

## Sources

- [現行SFCゲーム性の採用範囲](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/COMBAT_PORT_SCOPE.md)
- [原挙動と製品採否の区別](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/requirements/RECONSTRUCTION_PRINCIPLES.md)
- [保存済みSFC最終普通境界](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/sfc-final/REPORT_ja.md)
- [保存済みSFC当否境界](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/hit-resolution/REPORT_ja.md)
- [反撃policy・精神・当否の比較](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/COMBAT_BOUNDARY_REPORT.md)
- [SFC資源経路の静的研究](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/sfc-resource-chain/README.md)
- [既存PS1特殊資格資料](../special-effect-contract/README.md)、[固定source対応](../sfc-fixed-exchange/README.md)

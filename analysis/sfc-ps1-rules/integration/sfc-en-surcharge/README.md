# SFCの防御EN20: 発動条件・所有者・準備順の境界

2026-10-13。[先行する正EN武器1件](../sfc-positive-en/README.md)で残したbit20を、同じ正本の限定範囲で調べた。原本・saveは変更せず、ゲーム／原CPU実行は行っていない。原挙動の証拠と[採用原則](../../../../requirements/RECONSTRUCTION_PRINCIPLES.md)は区別する。

## 結論

- この通常resolution経路のresult word **bit0x2000**は、命中後に条件付きdamage無効化が成立した印。被攻撃側のEN20追加に結び付く。UI上の能力名は未同定。
- 武器の基本EN5を払う側と、攻撃を受けて防御能力EN20を払う側は別。ハンドビーム自身の属性から、その発射側の総消費25を導いてはいけない。
- 以前の`20 OR 5 = 21`は、resetを省いた人工的な演算順対照。完全な準備entryはcostを0にする。同期間の完全entryを順に完走し他writerがないという条件では、追加→準備は5、準備→追加は対象flag成立時25。
- **通常戦闘scriptの実順・自然総消費は未確定**。21の全実行での到達不能、25の自然到達、既存不具合や採用仕様は認定しない。

## 1. 何がbit20を立てるか

通常攻撃の`$02DB60–02DB78`は、当否判定のhit側で次をすべて検査する。

1. incoming武器record+0のbit0x20
2. 被攻撃側unit byte `$1907+index` のbit0x80
3. 同じ被攻撃側の現在EN byte `$1786+index >= 20`（等値を含む）

成立すると`$0E85` byte bit0x20を立てる。これは`$0E84` word bit0x2000そのもの。`$02DBAD–02DBB5`はそのbitで作業damage `$0E92`を0にする。命中最小値1の処理より後だが、今回のmodelはこの0上書き段までであり、後続HPcap・全特殊能力まで再現していない。producer自体は現在ENを減らさない。

反撃にも独立したproducer `$02DCD6–02DCEE` があり、反撃武器と元primary側の能力・現在ENを検査して`$0E87` byte bit0x20を立てる。`$02DD06–02DD0E`は対応word `$0E86` bit0x2000で反撃damage `$0E94`を0にする。primaryのflagをコピーする仕組みではない。

missのword bit**0x0020**とは別である。低byteと高byteを混同しない。missは先にreturnする。通常準備のM16 STZは両result wordを初期化し、反撃直前のM16 store `$02D1A9`も`$0E87`を0にする。ただし全間接subcallに別writerがない保証ではない。fresh条件modelはproducer入口でbit0x2000が0と仮定する。単独tailへstale bitを渡せば、不発条件でもbitは消えずdamageを0にできる。これは自然発生した不具合の証拠ではない。

## 2. 誰のENに20を足すか

既知のハンドビームID323（robot record28/slot0/group8）のrecord+0は0x20、基本ENは5。この武器はincoming武器条件を満たす。全武器・全能力を調べた結果ではない。

| 発動した防御 | result byte | 消費を加える対象 | cost byte |
|---|---|---|---|
| primaryの攻撃を受けた側 | E85 bit20 | counter participant（攻撃の標的） | E99 |
| counterの攻撃を受けた側 | E87 bit20 | primary participant（反撃の標的） | E98 |

「counter participant」は役割名で、必ず反撃したことを意味しない。追加consumer `$02D53C–02D57E`は最初にE85の発動をE99へ反映し、decimal20を加えて255飽和。その後E85&0x8Fが非0なら早期returnし、残る場合だけE87の発動をE98へ反映する。

早期returnはcounter mount E90/E91とcounter result E86/E87をclearするが、**既に足したE99の20を取り消さない**。後のcounter EN減算も、counter弾数helperを許可するgateより前にある。同じ条件へまとめてはいけない。

使用者自身の基本5と防御20が合わさるには、逆方向のincoming武器属性・使用者自身の能力bit/現在EN条件・追加consumerのgateが別に成立する必要がある。人工EN20〜24は基本5の局所資格と防御20の局所資格を両方通り得るが、仮の合計25には足りない。この局所組合せは自然到達や不具合を証明しない。

## 3. 完全entryと人工21の違い

main-script opcode0x40はparameter1個を取り、`$02D0F1`のdispatchからsub0→`$02D10C`（準備）、sub1→`$02D1B2`（確定）、sub7→`$02D53C`（追加）へ進む。sub0とsub7は別のVM命令で、各末尾は共通continuationへ戻る。

sub0の確認済み順序:

1. 両resultとcost pairをclear。`$02D120`のM16 STZがE98/E99を0にする
2. primary武器準備、`$02D154`のTSBで基礎costをOR
3. D666、DA6Cを呼ぶ。DA6C側にprimaryのhit/flag producerがある
4. `(E84word&0x0300)==0`かつ`(E84word&0x0C00)`が0または0x0C00ならcounterを準備
5. `$02D1A0`でcounterの基礎costをTSB、E86/E87を更新しDBE2を呼ぶ。こちらにcounter producerがある
6. script continuationへ戻る

完全なentryを同期的に完走・他cost writer/VM再入なし・該当側の基礎cost5という**条件付き合成**では:

- sub7→sub0: 先の加算はresetで消え、基礎5となる
- sub0→sub7: 対象の発動flag/gateが成立していれば5+20=25
- `20 OR5=21`: reset後TSB前へ20を挟む人工対照。sub0 bodyにsub7への直接callはなく、今回のcaller証拠はその介在を支持しない

全subcallのwriter・割込み再入・全scriptを監査していないため、21の絶対到達不能とはしない。この武器の実戦総消費はnullのまま。

## 4. 実順の調査を止めた位置

既存の起動/map資料から根拠を取れるmain-script corridor file006033..00707Bには40/07一致がなく、初期候補40/00はpayload内一致としてcallerに採用しなかった。これは全callerの不存在を意味しない。

既知map入口0062BDからの境界追跡は006370のcommand24/sub1に到達した。consumer01BE39..01BE78はinline2-byte pointerを消費し、skipなら006374、table branchならCPU00E391へ進む。その後の35/sub0D・33/sub3Eも別のinline分岐を持つ。通常attack script入口を得るには複数menu/event handlerへ拡張する必要があるため、今回そこで止めた。

## 5. この未確認が妨げる実装と、独立して進められる次工程

実順・回数が不明なため、SFCの最終総ENを一律`base+20`として採用したり、追加costをいつ確定/初期化するか、反撃不成立時にどのcostを残すかをnative接続へ決め打ちできない。PS1の既存writerと共存させてよい根拠にもならない。

広いmenu解析なしの次の有限候補は、**自然観測済みPS1マジンガー／冷凍ビームと同じ対象のSFC側ID・装備・基本ENを固定表で対応付けること**。今回のハンドビームを値5だけで代用しない。その対応値から、追加防御効果なしという確認可能な条件だけを扱うbase-cost host adapterを既存固定actor/slot shadowへ接続し、未対応能力・未知追加costは拒否する。これは次の提案であり、本成果に実装済みではない。nativeへの書戻し、defense追加cost採用、全武器への一般化は含めない。

## 再現と確認

公開物は自作code、意味の集約、少量scalar、hashのみ。原bytes、全listing、RAM/save、画像、私的URLは含めない。

- `flag_semantics.py` / `flag-evidence.json`: 66命令gate、5限定範囲、producer/owner/無効化段
- `verify_order.py` / `order-evidence.json`: 76命令gate、9 code/metadata範囲、VM entryと条件付き順序
- `test_flag_semantics.py` 12件、`test_order.py` 3件、`test_connections.py` 5件（source pin照合を含む）。うち4件は保存済み資源modelとの人工owner対照であり自然実戦ではない
- `source-pins.json`: 既得資料のhash。`validation.json`に実行結果・独立監査・最終hashを保存

```sh
cd /path/to/repo/analysis/sfc-ps1-rules/integration/sfc-en-surcharge
export SFC_REPO=/path/to/repo
export SFC_ROM=/path/to/owned-exact-original.sfc
python -B -m unittest -v test_flag_semantics test_order test_connections
python -B -O -m unittest -v test_flag_semantics test_order test_connections
python -B verify_order.py --repo "$SFC_REPO" --rom "$SFC_ROM" --output order-recheck.json
```

SFC_ROM未指定では原本抽出test1件をskipし、残る19件をhost-onlyで実行する。今回の20件合格には原本抽出も含む。

原本はSHA-256 `1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`、1,572,864 bytesに固定。host tests・線形decoderは原CPUの実行oracleではない。M/X幅、通常のbinary arithmeticとcaller contextを前提にし、未知の自然状態は補完しない。

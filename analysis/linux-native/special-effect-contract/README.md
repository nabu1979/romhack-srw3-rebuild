# 特殊効果を除外する ordinary-final 接続契約

2026-10-18。原PS1と承認済みUI BOOT、私有生成C、既存Linux保存state・既存logの静的再読だけを行った。新しいゲーム実行、runtime観測、旧Redux/observerの実行、生成game sourceの変更はない。

## 結論

**現在の固定敵→GM→敵の両方向 ordinary-final trial は不適格とする。** 敵のシールド資格とactive skill60が成立し、係数は1。GM反撃を受けるときの通常actionは盾helperの呼出しを除外しない。過去の575/443は一回のcore-only結果であり、次の盾抽選やordinary資格を保証しない。

GMが受ける方向について盾・特殊回避・barrierを排除できる条件がそろっても、敵が受ける方向を元PS1計算へ返して混在させたexchangeを成功としない。**両側の資格を、最初のSFC結果公開より前に確定する**。この資料は純final adapterの実装を妨げず、live extractorが何を証明すべきかを限定する。

新しいsourcecheckは22範囲についてstock/UI/既存RAMのbyte一致を検査した。結果は [sourcecheck.json](sourcecheck.json)。これは静的identity確認であり、helperのCPU実行・RNG結果・writer回数の検証ではない。

## 1. 名前空間と入力

- `A` = attacker effective robot、`D` = receiver effective robot、`P` = receiver effective pilot
- `wa` = attacker weapon slot、`da` = receiver/opposite action byte
- `F` = PS1 result flags、`L` = linked-target byte
- 選択武器のflagsは `u16(A + 0x32 + 20*wa)`。`A+0x32`だけを読まない
- shield/evasion資格は `u32(D+0x198)`。pilot能力列は `P+0x1E..0x21` の4byte
- robot trait列は `D+0x27..0x2A` の4byte
- 装備列は `D+0x11` から、個数は `(u32(D+0x1A4)>>2)&7`

これらはmap slot62/7、pilot ID322/170、side0/1とは別の型・意味を持つ。outer `8009510C` の `fp` がD、`sp+0x208` がA pointer、`sp+0x214` がP pointer。リンクがあると受け手の再構築が発生するため初版では `L=FF` 以外を拒否する。

## 2. shield `80098140..80098224`

### helper自身

1. `D+198 & 08000000` が0ならreturn0。乱数callなし。
2. Pの4byteを先頭から検索し、**最初のID60..68**を選ぶ。最大IDや最後のIDを勝手に選ばない。
3. 見つからなければreturn0。係数は `u8(8012270C + skillID)`。
4. 係数0ならreturn0、係数16ならreturn1。どちらも乱数callなし。
5. その他の係数では `8010A7F0` を1回呼び、下記の32-bit算術で0/1を返す。

helperの入力はD/Pであり、damageや現在HP/ENは直接読まない。ゲーム状態へのstoreはなく、callee保存用stackのstoreはある。乱数callの先には共有PRNGの状態変更があるため「副作用のない関数」ではない。

`r`をこのcallが返した32-bit word、`x=((r-1)<<4) mod 2^32`、`h=high32(x*0x20005)`、`q=(h+((x-h)>>1))>>14` とすると、係数cのこの枝は `u32(q+c+1) >= 17` のとき1、その他0を返す。これは命令の整数表現であり、BIOS返値の分布・確率・未来の成功を主張しない。

検索失敗時も元命令はP+22から一度byteを読み、対応表を読むが、scan index==4判定で0へ戻る。4byteの不一致からreturn0を証明できることと、元helperの全readを4byteだけと表現することは別。

### outer callと結果

- callsiteは `800954B4`。`(F&30)==20`（実防御）なら呼ばない
- `da==FB` でも呼ばない。FBは初版adapterの許可actionに加えない
- barrierが処理された枝はshieldを飛ばす。これをordinary証拠に使わない
- return1なら `800954C8` でunsigned floor(damage/2)、`F&180` を180へ更新
- shield180は、後のdamage0化対象80/100とは違う。180を「特殊回避」と読まない

source producer `800B6B54..6B6C` はrobot stat record+9 bit4をD+198 bit27へ写す。

### 固定actors

- robot224と211のrecord+9は双方30hex。双方にshield資格あり
- enemy pilot322/L4のactive特殊候補は60だけ。sourceの60の条件levelは1、係数は1
- GM pilot170/L2にはactive特殊がない。将来のlevelで同じとは言えない
- 敵→GMは、**effective Pの4byteがこの候補集合と一致すると再確認した場合**、盾return0を証明できる
- GM→敵は通常action1のままでは資格・技能・係数の3条件が成立する。未知RNGを中立として処理しない

## 3. barrier `80097CEC..80097F44`

引数はA、wa、D、da、追加byte。現actual callsite `800953BC` は追加byte0を渡す。helperにはdamage引数もRNG callもない。別helper `8007C100` でbyte列中の一致を探す。

attacker選択武器bit9が0ならtrait/equipment候補選択を飛ばす。bit9が1のとき:

| 候補 | source | threshold | return code | EN追加額 |
|---|---|---:|---:|---:|
| trait1 | D+27の4byte | 800 | 1 | 5 |
| trait2 | 同上 | 1500 | 2 | 5 |
| trait3 | 同上 | 2000 | 3 | 5 |
| equipment16 | D+11のactive個数 | 800 | 8 | 5 |
| equipment7 | 同上 | 2000 | 7 | 5 |

この順で調べ、現在のthresholdより**厳密に大きい**候補だけが置換する。同値なら先の候補を保つ。

- da=FB/FC/FDなら選択武器EN額を0とする
- その他は `u8(D+0x36+20*da)` を追加する。FE/FF等の表外actionは初版で事前拒否する
- `u16(D+18) >= 追加EN額+選択武器EN額` なら `(threshold<<4)|code`
- 不足時はactualの追加byte0によりreturn0。追加byte非0の別用法を初版へ広げない
- 候補が一つもなければthreshold/codeが0なので、EN比較の結果にかかわらずreturn0

helperのreturn非0を受けたouterはPS1中間damageとthresholdを比較する。threshold以上を突破してもcode1/8だけがthresholdを減算、code2/3/7は突破時に減算しない。threshold同値以下はdamage0。result40、descriptor+1B/+1Aのbyte書込みもあり、shieldを飛ばす。反撃側で先行resultにkill8があれば、そのbarrier適用を飛ばす枝もある。**このdamage/kill依存判断を走らせた後、damageだけSFC値へ替えて一般化できない。**

固定source:
- enemy saber825は元weapon record+1 bit7が0、従ってeffective bit9=0
- GM spray784は同bit7が1、従ってeffective bit9=1
- 両robotの4trait IDは全0。source装備slot数は双方2
- 既存stateのraw partsは4byteとも0、variant0

したがって既存source/offline状態からはbarrier候補なしを構成できる。ただしliveではeffective trait/装備個数/active装備IDをそのexchangeで再検査する。raw parts0だけで、未知builderや別variantが作るeffective列まで中立と仮定しない。初版は「現在EN不足だから不発」を許可理由にせず、資格候補の不在で閉じる。

## 4. pilot special evasion `80098034..80098140`

helperのreturn0を乱数なしで証明できる条件は、以下のいずれか:

- D+198 bit26が0
- attacker選択武器+32 bit11が0
- Pの4byteにID69..77がない
- 最初の一致IDのsource係数 `u8(8012270B+ID)` が0

係数16はreturn1、その他は盾と同じ32-bit式で1回のPRNG callを行う。damage/currentHPを入力にしない。検索失敗時には盾と同様に、P+22を使った不要なtable readがscan終了判定より先にある。

outer callsite `80095538` は `L==FF`、`da!=FB`、`(F&30)!=10` のとき。return1でもattacker UNIT_WORK+8 bit19 (`00080000`) が立っていればresult更新を抑える。しかしhelperのRNGは既に消費した後なので、このstatusを「資格なし」と同一視しない。通常はresultの180領域を80へ更新し、後続でdamage0・hit2除去になる。

source producer:
- robot record+9 bit5 → D+198 bit26 (`800B6B38..6B50`)
- weapon record+1 bit5 → 選択武器+32 bit11 (`800B862C..8640`)

固定sourceでは両robotがbit26資格あり。saber825は武器bit11あり、spray784はなし。pilot322/L4は60のみ、pilot170/L2は特殊なしであり、双方69..77がない。**shield資格と同じbitではなく、bit26が立つだけで特殊回避が動くわけでもない。** liveではPの実効4byteを再確認する。

## 5. より前の trait evasion `80097F44..80098034`

final producerより前の `8009426C` callerは、`8009461C` で別helperを呼ぶ。この経路を98034と混同しない。

- effective robot traits4byteにID5/6/7/8が一つもなければreturn0、RNGなし
- 一つ以上あってもeffective pilot+9の気力が130未満ならreturn0、RNGなし
- それ以外は1回PRNG call。上のq式でshift量だけ1にしたq1を使い、`u32(q1+2)>=3` なら1
- callerで成功するとresult modeを10へする。攻撃側status bit19による先行bypassもある

固定はtraits全0、気力100で、両方の条件がこの経路を排除する。association logは気力100を記録しているがeffective trait列は記録していない。mode10はpure adapterでも拒否し、特殊回避を通常FD30と取り違えない。

## 6. 時点ごとに証明できるもの

| 証拠 | 確認できるもの | そこから確認できないもの |
|---|---|---|
| stock/UI source hash・対象span一致 | helperとproducer、選択record、係数1の同一性 | later effective状態、乱数結果 |
| 既存pre-confirmation state7 | slot/ID/level/気力、raw statusFFFF、parts0、variant0、HP/EN | 後のstack上A/D/Pの実効値 |
| one-shot association.log | その一回のcaller、side/slot/ID/level/気力、武器slot/ID/power、linked低byteFF、各pointer | 全status word、4特殊ID、trait列、装備列、資格flags、helper returns、RNG |
| core trialのapplied logと既存報告 | 二方向でguardを受理しcore325/357を採用、可視HP575/443 | helperごとの動作、毎回の中立性、writer回数、final接続成功 |

one-shotのstack pointerを保存stateへ当てて読むと、その時点の残存stackを読むだけになる。今回その値を後のprepared objectとして採用していない。rawのsource再構成は、CPUが同じ4byteをその時点に作ったという新観測の代わりにはならない。

trialの既存guardはBACC時点のfull raw statusFFFF、parts0、variant0、result flags3/2等を検査する。ただしhelperが読むouter P/D列を新たに記録したものではない。guard通過を将来のexchangeへ持ち越さない。

## 7. 初版runtime extractorのfail-closed条件

ここで許すのは **PS1の解決済み当否/自然critical + SFC普通final算術** だけ。pure adapterの `declared_neutral_fixture` はlive証明用の型ではない。別のlive証拠型・source revision・exchange tokenが必要。

### 共通admission

1. UI source/hashと追加helper/producer span、backend、dispatch/main/aliasの適用条件が成立
2. 両側のID、pointer、武器slot、source対応、effective object、現HPを同じexchange tokenへ結合。演出後globalから再選択しない
3. 初版は全linked byte FF、限定action weapon0..17 / FC / FD、正しいmode0 /20 /30だけ。FB/FE/FF、mode10、action不一致を拒否
4. unknown profile/producer/fieldが一つでもあれば拒否。result特殊40/80/100/200/400等のabsenceも検査するが、それだけを事前資格の代替にしない
5. statusは最初の固定中立profileでraw word FFFFを要求。heat対応は意味の分離済みbit17だけを追加でき、未対応bitをmaskして消さない。mercy/soul/bit19等を未解決のまま受理しない
6. core tailのHP-gap/zero特殊、absorptionなどは既存final計画の拒否条件も維持。この資料の三helper排除だけで全unsupported effects=0を宣言しない

### hit側で必要な追加証明

- barrier: attacker weaponbit9=0、または4traitsに1/2/3がなく、validated装備個数0..4のactive装備に16/7がない。初版の最も狭い固定形はtraits全0・active装備全0
- shield: mode20による明確なcaller bypass、またはD bit27=0、または実効P4byteに60..68なし、または最初の該当IDのverified係数0。係数1等の「今回return0」はこのpredicateを満たさない。barrier成功やdaFBによるbypassは受理理由にしない
- pilot evasion: D bit26=0、またはweaponbit11=0、または実効P4byteに69..77なし、またはverified係数0。statusbit19による結果抑止だけでは通さない
- 前段trait evasion:4traitsに5..8なし、またはその解決時のeffective気力<130。最終mode10拒否も併用
- 全証明は同じprepared-generation/tokenのsnapshotに基づく。純sourceの推定値でlive fieldを埋めない

### missの例外を一般化しない

L=FFのscheduler missはcritical/core/helpersを呼ばず95758へ直行する。この**prefixで確認した真のscheduler miss**なら、潜在shield資格があること自体は、そのmissで盾を動かした証拠ではない。core欠落を許せる。

一方、最後にhit2がないだけではscheduler missと判定できない。特殊回避がhitを除去した可能性があるため、最終flagsから経路を逆算しない。prefix経路tokenなしのmissは拒否する。両方向の一括資格・mixed exchange禁止も免除しない。

### 固定例への適用

通常action1/2、二方向hitという既存trial条件では、GM→enemyのshield predicateが不成立。**live ordinary-finalを有効にしない。** 再観測だけでこの静的資格は消えないため、不発logを増やすobserverは解決策にしない。

先へ進めるには、(a)両方向で普通条件を満たす別の明示fixture、(b)盾と副作用の採用規則を別profileとして仕様化、のどちらかが必要。敵skillを削除したりactionを防御へ変更したりすることは本検査の許可に含まれない。

## 8. SFCとの比較範囲

読んだ既存SFC資料が確立するのは、選択防御によるcore半減、回避選択による命中値半減、miss/critical/heat/最小1/HP cap等の限定普通経路である。SFC最終資料は特殊flag2000のdamage0、flag1000の不足HP cap、武器属性20と防御能力flagに関する非普通枝を対象外としている。

そこからPS1 shield60、trait/equipment barrier、pilot69..77、trait5..8をSFCへ同名同義に移す根拠は得られない。特に選択防御の半減はランダム盾半減の対応証明ではない。SFCに対応能力が存在しないという結論も出していない。未対応の資格をrejectするのが現段階の契約。

## 9. 検証・公開範囲

[sourcecheck.py](sourcecheck.py) は明示した三入力と既存association logをread-onlyで読み、source identity、stock/UI/offline RAM span一致、選択actorの小さなscalar群を確認する。出力は新規fileだけ。私有path、元game bytes、disassembly、ROM、RAM、state、生成Cを成果物へ含めない。

最初のsourcecheck試行では、UI BOOTのdeclared payload長をstockと同じと仮定した自作validatorが拒否した。実headerはstock12C000 / UI12C800であり、各既知hashと両layoutを個別に検査するよう修正した。ゲームは一度も実行していない。

## Sources

- [PS1 skill60の限定source証拠](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/ps1-final/skill60-source-evidence.json)
- [固定live-inputと資格](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/REPORT_ja.md)
- [PS1 final境界](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/ps1-final/README.md)
- [SFC final普通境界](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/sfc-final/REPORT_ja.md)
- [SFC当否の限定追跡](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/hit-resolution/REPORT_ja.md)
- [Linux final計画](../final-integration-plan.md)、[既存core-only trial](../sfc-core-trial/README.md)、[one-shot diagnostic](../linux-input-diagnostic/README.md)

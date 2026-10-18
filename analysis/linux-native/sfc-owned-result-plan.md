# SFC-owned fixed exchange: native 接続境界

2026-10-18。アドレス・構造offsetは16進表記。承認済み UI BOOT、私有生成 C / dispatch、既存の自作 component と保存済み資料を静的に読んだ設計。新しいゲーム実行・動的観測・旧 Redux / observer 実行・生成 source / runtime の変更は行っていない。

### 2026-10-18 反撃選択の明示例外（本人 message1792322477.214209 / 1792322520.736709）

本人は反撃方式について「ここはPS1のままにしよう」と決定した。**戦闘ごとのPS1手動選択を維持し、SFCの全体4方針へ置換しない。** SFC方式とPS1方式の切替案は採用されていない。能力・成長・射程・消費・戦闘計算等のSFC準拠は引き続き適用する。

本人は理由を「実装が難しいし、指摘してくれた通り検証の範囲が広くなる」と述べた。これは実装・検証負担を踏まえた本人の判断であり、SFC方式が技術的に不可能という結論ではない。選択方式に明示例外があるため、原SFC版と難易度が完全に同一になるとは保証しない。仕様上の保留は解除するが、個々の接続・検証が完成したという意味ではない。

## 結論と残る実装上の gate

**実装可能な native 境界はある。** 8009426C の初回入口で両方向を一括 admission / 計算し、先行する二つの特殊 helper 呼出しを限定的に bypass、80095194 で cached packet を既存 80095758 の store / epilogue へ渡す。PS1 の descriptor 構築、演出、HP / EN / 弾数 commit は残す。BACC または最終 damage だけの置換ではない。

最新の本人決定により、次の chosen-action profile は製品方針と整合する。ただし固定試作の入力範囲・実装済み範囲は引き続き限定する。

- 実行可能な限定開発 profile: **PS1 の選択済み通常攻撃・反撃武器を受け取り、SFC の source-derived 能力 / 当否 / critical / ordinary final で解決する**。識別子は `sfc_owned_ps1_selected_actions_fixed_v1`。
- 未証明: 原 SFC campaign と同じ自動反撃方針・武器選択・scenario flags まで再現したという主張。これはこの接続境界の実装と別の gate。
- SFC raw1306 bit0100 は scenario 由来。追加のfirst-scenario候補照合により、対応する敵L4候補2/2で1、味方GM配置経路で0を確定した。固定profileはこのrole /actor /level候補合意を採用できる。PS1とSFCのmap slot /座標が同じという証明ではない。
- SFC の counter-policy00 は「今回プレイヤーが反撃を選んだ」の符号ではない。global1004 low2 から全 allied slot へ反映する自動反撃設定で、00でも武器評価へ進む。PS1 の反撃選択を原 SFC の同じ操作と認定しない。

従って最初の実装は上記 chosen-action profile を明示する。SFC自動反撃policyへの置換は実装条件にせず、PS1手動選択を保持する。単に enemy skill60 を無視して旧 `ps1_resolved` ordinary adapter を通す案ではない。

## 1. 固定 domain と SFC 入力

既存 [fixed-exchange](sfc-fixed-exchange/README.md)、[core trial](sfc-core-trial/README.md) の狭い domain を維持する。

| 項目 | side0 / side1 |
|---|---|
| map slot / raw row | 62 / 7、row22 / 9 |
| PS1 robot / pilot / selected weapon | 224 / 322 / 825、211 / 170 / 784 |
| selected PS1 weapon slot | 1 / 2 |
| matched SFC unit / pilot / weapon | 135 / 161=169 / 51、115 / 20 / 178 |
| level / morale | 4 / 100、2 / 100 |
| current HP / EN | 800 / 91、900 / 80 |
| raw PS1 status word | 両方0000FFFF、別の効果bitをmaskして許可しない |
| link | 両方FF、通常weapon actionのみ。FC/FD/FB/FE/FFは今回除外 |

機体改造0、partsなし、variant0、固定位置・map mode・宇宙条件・選択ammo・既存武器stageのguardも引き継ぐ。ただし SFC core は原 weapon base を用い、PS1改造を混ぜない。

[SFC special-defense source](sfc-special-defense/README.md) が今回追加で確定したもの:

- unit135 /115 は record+7 capability00。SFC random evasion04、beam nullification80、HP absorption08 は双方不成立。
- weapon51 attribute0040、weapon178 attribute0120。後者のbeam20だけでは特殊防御は発動しない。primary post-hit attribute10 は双方なし。
- 調べた normal / counter producer 範囲には PS1 skill60 に相当する random shield lookup はない。これは全ゲームの不存在主張ではない。
- 明示した normal chosen-action / SFC status0 / capability00 では working hit は core の **99 /86** のまま。表示100%clipやPS1命中率を使わない。
- reaction / limit は敵59 /115、GM54 /105。下記scenario候補合意により敵raw0100=1、GM=0を採用し、natural-critical thresholdは **3 /1**。raw0100は hit core を変更しない。敵を誤って0にするとthreshold6になる。

追加scenario根拠: 敵records302C0 /302C8はunit135 /pilot161 /L4でpacked9400が一致し、L6二候補も同値。alternate builderはraw0140を作り、後のterrain ORは0100を変更しない。GM roster302F8のhigh40はactivationで、raw flagそのものではない。friendly placement01AD1B..AD3Dがterrain|00C0|index0..3Fを作り、A567..A569で保存するため0100は0。first-scenarioの役割・actor・levelに限定したsource合意であり、任意scenarioへ持ち越さない。

raw PS1 FFFF を SFC statusFFFFとして渡さない。SFC status0、chosen normal action、防御なし、critical_delta_half={true,false}とそのscenario出典を別々に持つ。heat、命中強制、回避選択、AI防御、能力未対応を本 profile に足さない。

## 2. 本当に早い admission

入口は shard136 の **block_8009426C、既存 slice check の後、8009426C の guest SP減算より前**。C関数先頭ではない。CPS continuation で同じ関数へ戻るたびに起動しない。

ここで、guest RAM / CPU / 正式RNG state を一切書かずに:

1. UI BOOT / source / mapping / backend / profile / explicit RNG input を検証。
2. 両actor、両選択weapon、status、HP / EN / ammo、parts / stages、位置・地形・global mode、descriptor table、全 pointer / 幅 / 範囲を同時に検証。
3. raw UNIT_WORK+8 の低byteがFFであることから双方linkFFを先に確定。800817EC のこの枝はそのFFをそのまま返し、別unitを読まず、RNGもstoreもない。後で得たlinkも同じtokenと照合する。
4. 両方向の source-derived prepared / core を作り、全入力と両方の上限を検証。
5. RNGをlocal copyへ取り、side0→side1の順で既存 kernel と finalizer を呼ぶ。両packet・次RNGが完成するまで何も公開しない。
6. 成功後だけ単一tokenに snapshot・両packet・RNG before/after・source/profile identity・entrySP / entryRAを保持する。

この位置なら caller が94344以降で descriptor をclearするより前であり、「第1方向を変更後、第2方向だけ拒否」は生じない。初回admission不成立は全出力 / RNG不変。trial有効時の不適格を成功扱いせず明示失敗とする。

以後のguardは資格を後付けするためでなく、同じexchangeが続いていることの整合性検査。admission後にpointer・state・backend・順序が変わったら trial を停止する。第1packet公開後にPS1へfallbackしない。

## 3. native splice は四つの semantic site

### A. 9426C: 上記の一括開始

raw snapshotと結果pointer二個、descriptor pointer四個を固定する。全加算前にRAM範囲・alignment・overflowを検査し、guest addressを無条件maskして範囲外pointerを受理しない。既存 caller の frame は7C0。入口SPを E、prologue後SPを C=E−7C0 とする。callsite限定tokenとして使い、別callerへ継承しない。

### B. 9461C→97F44: 先行 trait-evasion を実行しない

caller内で **既存JALのRA設定とdelay slotを実行した後、CPS transfer直前** に限定分岐を置く。

- accepted token、SP=C、RA=80094624、引数A0=C+380 /A1=C+710、正しい方向を確認。
- active時はv0/gpr2=0として既存 continuation **80094624** へCPS帰還。calleeを呼ばない。
- 非active時は元の97F44 transferをそのまま使う。

94624はv0だけを判定し、0なら通常modeを作る94650→94660→94670へ進む。このreturn blockを残し、独自にresult modeを書かない。二方向とも通常action・linkFFの本 profile ではこのcallsiteを各1回通る。

### C. 94D38→97CEC: descriptor内 barrier query を実行しない

9510Cだけを早期置換しても、先行 descriptor builder **80094C70** がこのbarrier helperを呼ぶため、ここも必要。

- 既存JAL /delay slot後、transfer前でaccepted token、RA=80094D40、builder saved RA=800947DC（builderSP+30）、builderSP=C−38を照合。gpr20=i、gpr18=descriptor[i][0]、A0=C+1D0、A1=C0AC[i]、A2=C+10（receiver copy）、A3=C0AC[j]、stack+10=0を確認する。
- active時はv0=0として **80094D40** へCPS帰還。非activeなら元transfer。
- 94D40以下はv0=0を通常処理し、descriptor barrier表示bitsを0へ整える。その後のactor/weapon/HP/EN/ammo metadata構築を残す。

linkFFならcaller948C8の追加descriptor pathは通らず、通常947D4のbuilderが各方向1回。94C70を丸ごと飛ばすとweapon資源記録も失う。helper全体への無条件return0 patchにしない。

B/Cはguestの新JALではなく自作host分岐。元のdeferred-cycle flushと適切なcontinuationでのinterrupt checkを保つ。calleeを実行しなかった時間を架空の命令実行として計上しない。cycle完全一致をclaimしない。

### D. 95194: cached packet → original store / epilogue

shard137 **block_80095194 のslice check後、最初のguest命令前** に置く。ここまでに9510Cのprologueはcallee-saved全register / callerRAを保存済み。まだ以下を呼んでいない:

- 7B17C: PS1命中計算
- 7C798: PS1当否 / history / rand
- 98224: PS1自然critical
- 7B598: PS1damage core
- 97CEC /98140 /98034: 後段barrier /shield /special evasion

Uを9510CのframeSPとすると、**U=C−1F8**。以下を照合する。

| field | 値 / 意味 |
|---|---|
| gpr21 /gpr23 | i /j=1−i。map slotではない |
| gpr19 | result[i]。0=8013C110、1=8013C108 |
| u32(U+1F4) | saved callerRA=80094A00。さらにu32(C+7BC)=tokenのentryRA |
| u32(U+1FC) | primary descriptor[j][0] |
| u32(U+208) /u32(U+20C) | attack robot C+1D0 /pilot C+6E0 |
| gpr30 と u32(U+210) | receiver robot C+380 |
| u32(U+214) | receiver pilot C+710 |
| u8(U+1C8) と incoming U+218 | linkFF |
| receiver+16 | 現HP。+1AのmaxHPと混同しない |
| result flags | このfixed正常prefixではside0=0001、side1=0000。古いhit/critical/kill/特殊bitを許可しない |

成功時はpacketの意味からPS1 flagsを作る。bit0を保持し、hit2、natural critical4だけを設定。今回lethalは事前に不可能と証明するのでkill8=0。SFC reference flags整数は代入しない。missならcritical4=0、damage0。heatなしを維持する。

host側のguest変更は **result+0のu16 flags と gpr18/s2=final damage** のみ。flagsはruntimeのwrite_half /store barrierを通し、RAMの直接代入で既存memory管理を迂回しない。その後、必要なdeferred-cycle flush /target interrupt checkを保って、同じC bodyの **block_80095758へ移る**。既存storeがresult+4と+2へ同額を入れ、既存epilogueがSP・s0..s7・fp・RAを戻す。return先は80094A00。

このcaller's continuationはv0を使う前に再設定するため、新しいv0 return値は不要。HI/LO、他のGPR、guest saved frame、CPU timing/load bookkeepingはhost wrapperから変更しない。C++例外をC ABI越しに投げない。PS1後段倍率、防御、最低10、HP capへ戻らない。

## 4. alias / dispatch / publication

- 9426C /94624 はfunc_8009426C、94D40はfunc_80094C70、95194はfunc_8009510Cへ登録されている。
- **95758のdispatch先はfunc_80095468→overlapping alias body**。main bodyにも同じstore /epilogueがある。
- 提案は95194からmain bodyの95758へ直進するので、両95758へhost再計算を加える必要はない。alias側にも元のstore /epilogueがあることをsource-preparation testで確認する。dispatcherだけを書き換えたりmain late storeだけにhookを置いたりしない。
- precise-slice=0ではpsx_slice_blockは即return0。初版はこの条件、lockstep0、PGXP /COSIMなし、対象全rangeのclean native登録、forced interpreter overlapなしを必須にする。slice / interpreter混在対応は未実装。
- publication順序はi0→i1、各1回。RNGをpublication /animation /retryで再抽選しない。tokenなしの95194、重複・逆順・別frame、別caller800974D8は不適格。
- 9510Cにはもう一つのcaller80096FC4がある。そこで引数形が似ていてもこのprofileは適用しない。
- guest flagsと二つのdamage storeはsave/restoreに対する自動transactionではない。開発trialはadmission後のsave/load/rewindを行わず、再entryを拒否する。whole-runtime savestate /rewind対応ではpending packet・RNG・publication phaseを一組で復元する。原SFCの通常 /suspend saveはringを保存せず、load時もboot streamを維持するため、通常slot saveへ同じring-restore方針を無条件に適用しない（[save lifecycle](sfc-seed-contract/save-lifecycle.md)）。

native登録 /forced-range gateは少なくとも9426C..94C70、94C70..9510C、9510C..95794、957A8..95DAC、利用するbuildersとlink-readerを含めて拡張する。旧BACC trialの4rangeだけでは不十分。

## 5. lethal、AI、防御、RNGの境界

**固定入力は全乱数結果について非致死と事前証明できる。** 敵最大650<GM900、GM最大714<敵800。missと通常hitはこれ以下。guardは実計算したcoreからこの不等式を検査し、325/357を計算代用品にしない。

これにより初版は次を対象外にできる。

- 第1発撃墜、反撃cancel、両側killの競合、撃墜時資源 /scriptの例外。
- PS1 callerは両方向producer後に94A24 /94A54でkillを扱う。SFCもD15Dでprimary lethalを理由に直ちにcounter計算を止めず、D53Cで後からcounterをcancelする。**「倒したから第2drawなし」と一般化しない。**
- SFC AI policy40/80/C0のguard /evasion、weapon eligibility /AI selection、selected FC/FD、能力防御、post-hit効果。

kernelはlocal RNG stateでside0→side1を順に解決する。各directionでhit draw1、hitかつheatなしなら通常critical draw1。今回threshold wrapはないので総draw数は2..4。SFC RNGはPS1 history matrix /BIOS randへ書かない。PS1combat抽選を飛ばすため、後のPS1演出用乱数列がbaselineと同じになる保証はない。演出script自体は元の経路を残す。

開発trial用RNGは必須の明示fixture入力（既存160byte wire等）とし、source/provenanceを記録する。campaign seedや原SFCの初回列であるかのように扱わない。first-seed製品方針 /通常saveは別設計へ接続する。

## 6. 既存 commit と効果の所有

保つもの: descriptor actor /weapon /HP /EN /ammo構築、result enqueue /演出、result+4の表示消費、result+2を読む既存957A8系のHP /EN /弾数反映、map復帰。

変えるもの: fixed profileの攻撃当否・critical・damage /kill flagと、除外済み特殊効果query。敵PS1 shield60を実行後に打ち消すのでなく、最初からそのPS1抽選を実行しない。

hostはHPを先に減らさず、資源を独自消費せず、commitを追加呼出ししない。+4=0はcommit済みの印ではない。+2はcommit後にも残り、既存commitは冪等ではない。**95794はC140=-1を設定する短い関数で、HP commitそのものではない。**

map復帰・表示一致は必要な機能証拠だが全writerのexactly-once証明ではない。今回の静的設計を新runtimeの成功記録と表現しない。

## 7. 次の実装単位と合格条件

次に作るのは純adapterの追加だけでなく、**専用private trial source copy + C ABI bridge + bounded profile gate**。normal runtimeや元生成Cを上書きせず、既存source-preparation方式を拡張する。

1. 選択action profileの採用範囲を確定。scenario0100は上記候補合意をprofileへpinする。忠実SFC AIを要求する場合は反撃policy /weapon selectionのmappingを先に解く。
2. source /generated shard /dispatchをpinし、上の4siteのexact anchor、CPS continuation、main/alias tailを検証する。両shardとcomponent fragmentはprivate trial出力だけ。
3. synthetic host testで全fieldの拒否・RAM /CPU /RNG不変、二方向local計算失敗、miss /critical、両criticalでも非致死、stale flags、逆順 /重複 /別caller、frame /pointer越境を検証する。
4. spliceのABI testでは保存register /SP /RA復元、元二store、helper bypass return0後のdescriptor継続を検証する。未知時に片側だけ元PS1へ戻さない。
5. 別途承認されたnative trialでcached二方向と既存表示 /commit /次promptを確認する。feature自身の適用 /拒否記録を使い、旧observerや新しい常駐観測streamを加えない。x86 /ARM結果を別々に記録し、通常build復元を検証する。

### 本設計で読んだidentity

- UI BOOT SHA256: `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`
- generated shard136: `b6dec2ba8b8eac8b180715ceed8a77aa0e7eeef006e7cbf65dc79bf727752c83`
- generated shard137: `25b851136b5eb18524ba1f626e5c00a25b1410014981474417b774c9d4f83683`
- generated dispatch: `4d220cf5836f0ffdc60cfe56514ddf9dd8a15b00e588975ea5a54a04df4563a8`

元bytes /disassembly /生成game C /ROM /RAM /stateはこの文書に含めない。補助: [caller contract](linux-caller-contract/README.md)、[special-effect contract](special-effect-contract/README.md)、[旧final計画](final-integration-plan.md)、[kernel](sfc-resolution-kernel/README.md)、[RNG wire](sfc-rng-wire/README.md)。旧special-effect contractの「PS1-resolved fixed trial不適格」は依然正しい。本案は所有する処理とprofileを明示的に変更する別段階である。

## 実装済み独立部品（2026-10-18追記）

[SFC-owned packet](sfc-owned-packet/README.md)は明示SFC kernel→final→PS1 flagsをfailure-atomicに合成する。[交換state owner](sfc-exchange-state/README.md)は2方向kernel結果の事前admission・順序付き公開・乱数一回commit・portable codecを持つ。後者はfinal damage/PS1 flagsをまだ保存せず、active-phaseのlive restoreを拒否する。これらのpure testsは本書4点native spliceの実装・gameplay成功ではない。

scenario bit0100の限定根拠は[critical補足](sfc-special-defense/critical_flag_supplement.json)、初期反撃policy40の武器選択は[条件付き補足](sfc-special-defense/default_policy_weapon_selection.json)を参照。PS1武器選択からSFC距離・現在弾数を推定しない。

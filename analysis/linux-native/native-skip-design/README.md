# Linux native □ animation skip: narrow connection design

2026-10-18。現在の UI BOOT と生成 C、既存報告の静的読取りのみ。新しいゲーム実行、observer、breakpoint、runtime hook、原媒体変更は行っていない。停止した Redux/native 媒体試験を再開していない。既存 `battle-skip-policy` も変更していない。

## 結論

最小の演出置換境界は **800D5660**。70/05 `800D5638` の signal と 16 要素 table 初期化後、loaded script の VM call-stack push 前である。正常な確認、PS1 計算、演出 setup を先に完了させ、ここで当該戦闘の要求を一回だけ消費する。

単に後段 commit へ jump する境界ではない。原 HP/EN 表示 consumer と側終了処理を両側分実行した後、**v0=6001、PC=保存された 800D4708** として元70 subdispatcherのepilogueへ帰す。その後の70/0F、map再構成、原commit、後続eventを元VMに任せる。

最初の製品候補は、保存済み根拠のある **menu11 / row0 / semantic0 の反撃開始、identity mapping、通常・両者生存の1往復** に限定する。player側、miss、撃墜、吸収、支援、複数hit、他scriptを成功対象へ含めない。未適合は消費前に通常演出へ戻す。これは全戦闘skip完成ではない。

最小接続の形は確定できたが、**現在の Linux で実行してよい完成adapterにはなっていない**。CPS完了の失敗通知、loaded script/admissionの現在入力への結合、callback/中断と副作用所有、scene末端の実同値が残る。

## 1. 入力identityと検査した範囲

- UI BOOT SHA-256: `2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319`
- 比較原版 BOOT: `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`
- psxrecomp: `53a057f548cd1f93f1b4d8300caaeded72f4160d`
- `static-evidence.json` は20個の対象関数の宣言spanを原版/UIで照合し、全て一致。入力、演出入口、7consumer、分割片、cleanup、計算/commitを含む。
- これはdeclared span比較であり、CDから読み込むscript、全間接callee、全overlay、runtime dirty RAMの同一性証明ではない。小さい分割片を機能全体と誤認しない。
- 公開成果物は自作の文書・検査source・集約metadataだけ。生成ゲームC、ゲームbyte列、RAM、snapshot、saveは含めない。

## 2. 入力の3つの表現を混ぜない

### 静的に閉じられたbyte順

1. runtimeの `main.cpp` は通常PS1 button番号で □=bit15、○=bit13。SIOのbutton wordは **active-low**、全release=FFFF。
2. 現 `runtime/src/sio.c` の0x42 pollは、button word低byteをresponse[2]、高byteをresponse[3]へ置く。
3. UI `8005499C` の 80054A1C/24/2C/34 は、game packet[2]を8bit左shiftし、packet[3]を加える。2byteは重ならないので加算はORと同じ。
4. 同routineの16bit loopはpacket wordのzero bitに対して、raw bankのheld bitを立てる。従って **有効なdigital packetについて** game raw held = bswap16(~SIOword & FFFF)。これは□だけの推測ではなく全16bitの静的変換である。

| origin | polarity / bit order | policyへ渡す変換 |
|---|---|---|
| SIO button word | active-low / native PS1、□8000 | `~word & FFFF` のみ |
| game raw held bank | active-high / byte-swapped、□0080 | bswap16のみ |
| game mapped held bank | active-high / game bit順、remap後 | bswap16のみ。identity別検査 |
| 既存policyに渡したword | active-high / native PS1、□8000 | 再変換しない |

policy `raw` はsource raw の意味を必ず限定する。「OSの物理未加工入力」ではない。game raw bankならfrontend設定、SIO処理より後で、gameの16-entry remapより前の値である。SIO wordとgame bankを同じsampleとして片方ずつ使わない。更新時刻の異なる値を組み合わせない。

`input_word.h/.c` に、この2originを明示enumで受ける純C11 helperを追加した。unknown format、packet_validが1以外、u16幅外、NULL outputを拒否し、error時はoutput不変。runtime read、入力設定変更、既存policy変更は無い。game bankのpacket_validは「そのbankが有効かつ現在のsampleに属する」とcallerが証明して渡す値であり、このhelperが接続状態/世代を検知するものではない。偽のorigin tagや古いbankを数学関数だけで判別することはできない。

ゲームbankはraw edge/repeat=801557E2、raw held=801557E4、raw release/repeat=801557E6、mappedは各+10。edge/repeatを単なるfresh押下と呼ばない。freshは各bankの `edge & held & ~release_repeat`。□単独はraw/mapped双方のedge/heldが0080、freshも0080、synthetic=0を要求する。identityは16-entry table80156010の各u16が `FFFF XOR (1<<i)` であることをそのoccurrenceで検査する。

全16bit byte変換は証明できても、未更新/通信無効bank、disconnect/reconnect、remap変更、長押しrepeatの動的扱いは別である。最初のbridgeは有効packet・同一sample generationを必要とし、packet無効や世代不明をreleaseとしてarmしてはいけない。型/entry名で `SioActiveLow` / `GameBankActiveHigh` / `PolicyActiveHigh` を区別し、polarityとbyte順を二重に変換しない。

### 既存policyだけでは足りない情報

`Srw3SkipRequest` はepoch/battle/promptとraw/mappedのheld wordを受ける純stateである。VM semantic確認、fresh bank3word、有効packet、mapped table、loaded scriptを自動証明しない。callerはそれらを判定してからsampleし、通常確認route完了後だけconsumeする。既存policyのAPIに生game bankをそのまま入れない。

入力処理では8006A7A4直前のv0に消去前syntheticがある。原synthetic clearを一回通した後、8006A7A8のOR後/8006A7ACの○判定前に、受理した一回だけ **local s0へ0020をOR** する。0080→00A0となり、原○優先branchを通す。pad bank、remap、synthetic共有fieldを要求latchにしない。原handler epilogueでs0..s3/SP/RAが復元される。

8006A7ACは独立dispatch entryではない。既存instruction-pluginならGPRだけの変更は可能だが、callback内のguest再入やPC変更は不可。全体はprivate生成recipe側で再現可能なsemantic spliceにするのが一貫している。

## 3. 確認から演出入口までの要求所有

host tokenはnonzero session epoch / battle occurrence / prompt occurrenceに、現在のVM stack prefixと確認call occurrenceを結ぶ。数値addressだけで一戦闘を識別しない。

既存限定counter routeの必要列:

1. parameter80011D56、opcode51/sub01/mode0、menu11/row0/choice0、VM depth6、末尾800173B1でbegin。
2. 同じeligible occurrenceで□releaseを見てarm。fresh □単独で一要求。
3. 同じhandler callのreturn5002を確認。その後parameter80011D5F / opcode51のreturn5001、semantic choice0を確認。
4. join parameter80011DFC（opcode位置80011DFB）へ進み、演出root call parameter80011E5D/opcode06を確認。
5. 同じprefix、depth7、末尾80011E61、parameter8001845F/opcode70の800D5660でadmission成功時のみconsume。

通常○はrequest無しのまま元処理。cancel、prompt再入、prefix/context/mapping変化、VM root再初期化80069850、reset、restoreでclear。通常のmenu閉鎖でpendingを誤消去しない。epochはruntime reset/restoreから別に更新する。80069850はscript root設定であり、全hardware reset通知の代用ではない。

最低でも80069AD4のVM dispatch境界、80069AF4のhandler return境界、80069850のroot設定に相当するcaller通知が要る。既存title/cache hook80069D30を上書きしない。現在のpure policyにはこのVM route state machineは未接続。

## 4. PS1計算/commitを維持した最小経路

| 段階 | 所有者 / 扱い |
|---|---|
| result計算 | script80011E4Fの89/04→8009426C→8009510C。元のまま |
| result公開 | 80095758/5Cが+4表示残量/+2commit量を書き込む。元のまま |
| 演出root | opcode80011E5C / operand80011E5Dの06 call→800183EC、return80011E61。保持 |
| setup乱数 | 80018406の70/1A等を保持。既存普通一往復では4draw |
| 置換点 | 8001845Eの70/05→800D5638、初期化後800D5660 |
| consumer | 下記7原callee列、両側、side戻り値に従う |
| 原復帰 | 6001を返して800D4708へ。元subdispatcher frameを復元 |
| scene終了 | 次70/0F at80018460→800D7038。元のまま |
| map再構成 | opcode80011E61/operand80011E62の05 call→8001385E、return80011E64。省略しない |
| 実state確定 | script80011EEEの89/05→800957A8。元のまま、一回 |
| 完了判定 | 外側return800173B1以後の正常map/次promptまで。commit直後で成功扱いしない |

一側の原callee列:

1. 800D700C: loaded scriptの元70/0E operandを用い、HP/EN表示回数を設定。限定profileは1/1。
2. 800D716C: 元side/phase切替。
3. 80064694: 攻撃側EN enqueue。
4. 8006450C: 受け側EN enqueue。量0でも完了counter遷移を通す。
5. 80064578: HP enqueue。表示result+4の消費はここが所有。
6. 800D0B98: 3表示queueが全て0になるまで原drain。
7. 800D7B60: task/queue/counter終了、原flags/side/descriptorによる反撃選択。

最初のside-endは500B、次は5001を要求し、side変化も検査する。sideを固定値で書かない。元計算、raw HP、result+2、RNG、clock、resourceをskip adapter自身が書かない。

VM引数pointer8013BF78は800D700Cが読む。元pointerを保存して各側の既知operandへ一時変更する場合、その時点から原pointer復元までを明示された一つのownership scopeとする。異常/中断時にpointerだけが残らない契約が必要。その他consumerの引数a0..a3はcalleeごとに明示し、前calleeのclobbered GPRを偶然引き継がない。

## 5. AOT/CPSの具体的な接続制約

- `func_800D5638`はentryと継続800D5650/800D5660を持つ。800D5660はswitch再入と通常fall-throughの両方で同じlabelへ来る。現在はそのlabelが1か所で、alias複製なし。
- bridgeは **800D5660の既存slice checkを通過した後、元VM pushより前** に置く。sliceで未実行returnした後の再入で二重consumeしない。
- 無要求/消費前guard拒否なら元800D5660の命令列をそのまま通す。成功時は元800D568CのVM return-stack store、depth増加、loaded script pointer代入を実行しない。推測したVM push/popを別途作らない。
- 元70 subdispatcher `800D46D4` はguest SPを24減らしてRAを保存、JALRのRAを800D4708にする。800D4708は保存RAを読み、SPを24戻す。adapterはこのframeを飛ばさず、直に外側VMへ帰さない。
- consumerを単なる `func_x(cpu)` のC呼出しで済ませない。80064578は8006464C/80064654/8006468Cに分割され、80064694は80064704/80064734/80064764を経る。800D7B60は8005F528/8005F73CへCPS callし、41個のcontinuationを持つ。returnしたC関数がguest function完了とは限らない。
- `psx_mod_call_guest` はdispatcherをstop addressまで回し、GPR/PC/HI/LOを戻す既存service。原saved RA800D4708をstop候補にできるが、(return PC, SP)とnested IRQ条件を検証すること。callbackとしてのinstruction-plugin内では使用禁止。
- 現serviceの戻り型はv0のみ。内部 `psx_dispatch_call` はwild-flow/bailを伝播し得る一方、serviceは無条件で保存GPR/PCを戻す。**call completedと異常returnを区別するchecked contractがまだない**。異常v0を正常完了と見なさない。必要ならnative bridge専用のchecked call service、または永続可能なCPS continuation設計を先に用意する。
- 最初の実装は通常charged guest callを使う。uncharged、時計freeze、seed補正をこのUI機能へ追加しない。GPRを戻してもdevice/COP0/GTE/時間副作用は残る。
- host stackで全GPR/HI/LOと進行stateを保持するなら、全consumer列を `psx_snapshot_host_call_begin/end` で一つのscopeにし、save/load/rewindをその途中へ入れない。runtimeにはこのsnapshot gateがあるが、scheduler escape/watchdog longjmpでhost stackが捨てられた場合のadapter所有state/pointer復元は別責任。
- build-selected implementationを使い、REFERENCEの元shardを維持。生成ゲームCと変更済みshardはprivateに置く。mod_instructionのPC禁止を外す手段やdirty-RAM patchで同じ接続を迂回しない。

## 6. admissionと消費後の境界

両側の全guardを最初のconsumerより前に検査する:

- 上記のsource/build identity、有効requestのVM route/token、保存RA/SP/continuation。
- 元result計算が完了し、result pointers/participants/loaded scriptsが同じ交換に属する。
- 限定結果flags3/2、両者生存、side word=1。critical/miss/kill/absorb等は初版対象外。
- 初期3queue/counterは0。70/05 signal/table初期化完了。
- 両loaded scriptの既知70/0E operandと1/1、descriptor関連が適合。単に先頭byteが70/0Eであるだけでscript全体のsemantic資格にしない。
- 70/20分岐に使うmode bitsとside0対応descriptor80156278+6=0等。flags3/2だけで500B/5001を決めない。
- callback/refill/owner変更が無く、callee間で上記資格が保たれること。これが未証明なら厳密profileのgateを開かない。

一度表示queue/result+4/taskを消費したら、guard失敗でも通常演出へ戻せない。二重消費になる。preflight拒否は元経路、消費後の異常は明示faultとして終了を止め、通常commit成功やskip成功として数えない。恒常製品での復旧仕様は別途要る。

### drainの静的に詰められた部分

800D0B98のqueue更新は、Q>0ならQ−max(1,Q>>k)。HPと攻撃側ENはk=2、受け側ENはk=3。u16全値に対し非負で厳密減少し、外部writerが無い場合、前者は最大40回、後者は最大79回で0になる。3queueを毎回処理するなら一側は最大79回。HP336/326は各21回で、既存42drainの説明と一致する。

これはscalar recurrenceの有限性。runtime callbackがqueueを再補充/変更しない、slice再入が一回のcallを二重実行しない、descriptor選択が正しい、という証明ではない。上限を超えたらqueueを0に書いて進める実装は禁止。8192等の根拠のない大きなwhile上限に安全性を委ねない。

## 7. SFC試作と分けた検証順

比較する二つのbuildは同じUI入力、同じPS1結果計算、同じ保存コピー/入力意味を使う。SFC core/final/RNG試作は両方で無効。最初にPS1通常対skipだけの結果同値を立て、その後別変更としてSFCとの組合せを見る。

1. 純入力/ownership/return-contract testsと静的生成coverageを通す。yield、false completion、消費後fault、restore/reset、再決定、token違いを負例へ。
2. 実接続の必要条件が閉じた後、現在のLinux用の明示された限定fixtureで通常○/fresh□を比較。旧Redux runner/observer再実行では代替しない。今回このstepは実行していない。
3. 原計算command1回、producer方向数、原commit1回、rawHP writer回数、結果records、unit/pilot/robot/state、EN/弾数/SP/気力/報酬/eventと保存対象を意味ごとに比較する。既存の領域7656B一致を全field writer監査に読み替えない。
4. 演出returnだけで止めず、70/0F audio/graphics cleanup、VM stack復元、map再構成、commit、外側return、次promptまで確認する。残ったcallback/queue/音声handleが無いことも確認。
5. 当該戦闘のdraw owner/順序/入力/戻りを比較する。既存例の8draw（計算4+setup4）はfixtureの観測であり全戦闘の固定定数ではない。
6. 元PS1のcounter→srand機構は維持する。短縮により後段reseed/終端seedが変わる可能性は分類して報告し、未来戦闘の同一seedを約束しない。既存記録も通常/skip終端seedは不一致。任意のseed差を「時間のせい」で免責しない。
7. □保持、□+方向/○/×、synthetic、remap変更、cancel/repress、disconnect/reconnect、restore/reset、次戦闘への持越しを検査する。初版guard外の戦闘は通常route無変更を確かめる。

## 8. この時点で残る具体的なblocker

1. VM/token/input通知bridgeは未作成。active-low変換は解決したが有効packet世代、context lifecycleのruntime接続は未検証。
2. 対応loaded scriptsのidentityと両側admissionを現在のLinux fixtureへ結ぶ完成extractorが無い。静的BOOTのhelper一致だけでは不足。
3. CPSのchecked completion、guest stack high-water、scheduler escape/longjmp、temporary VM pointerの異常時所有契約が未完成。現serviceは成功statusを返さない。
4. scalar queueは有限でもcallback/refillと全副作用の不変性は閉じていない。post-consume fallbackは不可。
5. 現Linuxでnormal/skipの同値、scene終了、音声、入力負例を実測していない。旧host試作の成功をLinux native成功へ移し替えない。

今すぐ安全に進められる次の実装単位は、**SFC無効のbuild-selected private splice recipe＋型付きinput/VM route decoder＋checked-callの純fake-CPS試験**。これで静的に閉じない具体的な値だけを列挙してから、別途scopeの確認された新Linux検証を設計する。未確認を埋めるため旧停止試験を再開しない。

## 9. 検証と出典

`sh run_tests.sh` で次を再現する。詳細は `validation.json`。

- C11/GCCのO0/O2/UBSan/ASan+UBSanで各720,919 checks PASS。両formatの全65,536 word、同数のinvalid packet拒否/output不変、幅/enum/NULL、□/○、二重変換の負例を含む。ASanのLeakSanitizerはこの環境のptrace制約のため無効化し、リーク検査合格とはしない。
- Pythonの純scalar6testsを通常/-OでPASS。全16bit codec、fresh/heldの区別、全u16 queue単調性/上限、消費後fallback禁止を含む。
- `audit_static.py` の通常/-O出力がbyte一致。対象20関数のdeclared spanは原版/UI一致。

これらはゲーム/adapterの実行証拠ではない。C helperは未接続、CPS fake実行試験も次段階。生成されたtest executableは `.build/` のローカル検査物で公開候補に含めない。

原資料は読取りのみ。そこで案内される旧runner/observer/recovery手順は今回実行していない。

- [現在のLinux要件](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/requirements/LINUX_NATIVE_PORT.md)
- [入力byte順・bank](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/ps1-ui/battle-skip/initial-inspection/REPORT_ja.md)
- [入力限定試作](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/ps1-ui/battle-skip/square-input-prototype/REPORT_ja.md)
- [要求routeの既存純model](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/ps1-ui/battle-skip/square-input-prototype/input_contract.lua)
- [原consumer/cleanup境界](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/ps1-ui/battle-skip/boundary-prototype/REPORT_ja.md)
- [native案のpreflightと副作用所有](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/ps1-ui/battle-skip/native-plan/REPORT_ja.md)
- [当該drawと元reseedの区別](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/ps1-ui/battle-skip/random-contract/REPORT.md)
- 現private生成shards115/121/123/137/156/158/159、dispatch、runtime `mod_plugins.h` / `mod_guest_services.c` / `interrupts.c` / `sio.c` / `main.cpp`、`docs/HLE_EXECUTION.md`。

ARM追加検証: 同じ純C11入力変換sourceをDebian GCC14.2でaarch64へbuildし、QEMU user10.0.13で720,919 checks PASS。実gamepad/端末入力/skip実行を検証したものではない。

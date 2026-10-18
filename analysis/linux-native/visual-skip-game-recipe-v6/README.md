# Revision v6: original cleanup call depth

v4 and v5 remain unchanged. Runtime v4 ABI and existing 16 insertions are reused.

The common post-animation route calls cleanup via opcode05 at 80011E87:
operand80011E88 + signed16(0061) = 80011EE9. The original 69DE0/69DF0
handler pushes return80011E8A at stack[6], then increases depth6 to depth7.
The cleanup starts 82/03/06, 90/03, then 89/05 at80011EEE. Consequently both
89/05 entry and its normal native tail must have depth7, the captured six-word
battle prefix, and stack[6]=80011E8A. v4/v5 mistakenly required depth6.

v6 corrects those two guards and models the original 05/F000 call in the
positive fixture. Wrong depth, wrong seventh return word, and prefix changes
remain cancellations. All original guest instructions/VM stores execute; no
stack or guest register is repaired by the adapter. Normal output resumes at
the same original 89/05 native tail. Subsequent guest script cleanup and original
08 at80011F50 still run normally. This is a source/test correction; actual
feature acceptance remains with the parent's comparison run.

The v5 reset at11EE3 belongs to a separate script entry before11EE9 and is not
inserted artificially into the common positive fixture. Its narrow existing
non-interactive allowance is retained and tested separately.

## Retained v5 corrections and prior design

# Revision v5: precise-slice capability guard

v4 is retained. v5 keeps the same 16 native-only semantic insertions and runtime v4 ABI.
The title-health/admission predicate now rejects nonzero `g_psx_precise_slice` without
changing it. This mode can execute a complete native block in the interpreter before
its additive notification, so native byte identity alone does not guarantee delivery.
Active host health checks and subsequent title notifications cancel if it becomes enabled.
The initial scope does not support precise slices; no interpreter observer was added.
The fixture now models both original opcode 06 and 70/05 return values as F000.

### Normal cleanup correction

v4 incorrectly classified every opcode 51 after begin as an interactive menu.
The original normal path contains non-interactive menu reset `51 00 00` before
89/05 commit. v5 admits only these two source-proven occurrences:

- operand 800138C2, depth 8, captured battle prefix[0..5], stack[6]=80011E64,
  stack[7]=80013861. Original 05 at 11E61 calls 1385E; original 05 at 1385E
  calls 13871. Their stacked returns are operand+2.
- operand 80011EE4, depth 6, the same captured battle prefix.

Both require Stage::active, uncommitted current root, original dispatch target
8006A5CC, sub 0, mode 0, and live subtable[0]=8006A610. The original bounded
reset handler reads no input and calls no guest function. It advances the
operand, resets menu arrays, then returns 6001. The return notification must
still have the same owned stack and exact 6001 value. No guest stores are
replaced, and no synthetic menu result is supplied.

Any other opcode 51, malformed argument/subtable/stack, or non-6001 return
still cancels. In particular interactive 51/01 stays outside the active scope.
This fixes a source-level obstruction to normal_end; no real guest success or
speed result is claimed by these synthetic tests.

This capability correction is not evidence for the square005 cancellation: the parent
confirmed PSX_PRECISE_SLICE was unset in that run. The remaining cancellation is under
static investigation.

## Retained v4 design

# Visual-skip game notification recipe

2026-10-18。16通知siteのhash/anchorchecked splicerと、固定容量title decoder/runtime bridge。
**純CPU/RAM試験と実C ABIのfakehost link試験を完了。全game link/操作比較は親担当で未検証。**
元のゲームC、BOOT、RAM、saveを成果物へ同梱せず、原shardは変更しない。
本作業でゲーム実行・動的logger・旧Redux試験の再開は行っていない。

## 接続の結論

- 開始: `func_800D5638` の `block_800D5660`、既存cost25 slice checkを
  通過した後、元最初の命令より前。70/05のsignal/table初期化は完了している。
- 元のVM push、depth増加、loaded scriptへのpointer切替を**全部残す**。
  直接skip案の「VM pushを飛ばす」仕様をこのrecipeへ持ち込まない。
- commit entry: `block_800957A8` のcost28 slice check後、SP減算前。
- 正常終了: `80095DA4` の元latched target、delay slot、deferred-cycle flush後、
  元interrupt check直前。直ちに同leaseでhost_endし、後続guest命令は全保持。
- C関数トップ/共通C returnへhookしない。CPS途中returnは正常終了ではない。
- VM dispatch/returnは `func_80069AAC` と `psx_alias_body_80069AAC` の
  **両方**に同じ通知が要る。JALR末尾と80069AF4は各2か所ある。

## C ABIと実装

`game_notifications.h` の `srw_visual_game_note(const CPUState*,event,a,b)` と
`srw_visual_game_confirm(const CPUState*,game_synthetic)` を提供する。
`runtime_bridge.cpp` がruntime v4 ABIに接続し、`title_decoder.cpp` がVM/input所有を判定する。
非throw、emulation thread専用、guest再入無し、
guestメモリ/PC/clock/保存policyへの書込み無し。通知の戻り値で原処理を飛ばさない。
confirmだけは戻り値1を受けたspliceがlocal S0へ0020を一度ORする。

v2で追加しv3/v4も保持する `srw_visual_skip_host_timeline_serial()` と組み合わせる。
すべてのtitle通知の先頭でこれを読む。0はgeneration枯渇で永続拒否。
以前の値と異なる場合、Coordinator.restore(new_serial)を先に行い、decode中の入力、
published sample、VM call owner、pending confirm、commit proofを全破棄する。
host_beginに渡すepochは現在のserialと厳密一致しなければならない。

このserialはscopeがinactiveでもreset/restore/session無効化ごとに進む。
active()だけではREQUESTED中のrestoreを検出できないため、v1 APIだけを使用する
adapterは不十分。80069850はVM root変更であってhardware restore検出の代用ではない。
root通知はtitleのVM-root generationを進め、現在request/scopeをcancelする。

## 16通知siteと入力の所有者

|通知|元source境界|取得する証拠|
|---|---|---|
|INPUT_BEGIN|8005499C slice後|一回のbank decoder call、entry SP/RA、epoch|
|INPUT_PORT_BEGIN|800549E0 slice後|T7=port、packet/bank pointer、pendingをinvalidで開始|
|INPUT_HEADER|800549FCの元load完了後|V1=packet status、V0=packet IDをそのままcapture|
|INPUT_VALID_BRANCH|80054A14 slice後|原packet-valid branchを実際に通ったこと|
|INPUT_WORD|80054A38の元move完了後|A0=原2byteから組立てたword、T7=port|
|INPUT_PUBLISH|80054BB4 slice後|そのportのraw/mappedの全loop終了後、port増加前|
|VM_ROOT_RESET|80069850 slice後|原root設定の開始、現在scope取消|
|VM_DISPATCH×2|80069AEC JALR末尾、flush後|実latched target、元RA=80069AF4、caller SP|
|VM_RETURN×2|80069AF4 slice後|原handler V0をmove/分類する前|
|CONFIRM_ENTER|8006A72C slice後|51/01 caller/operand、SP/RA、call occurrence|
|CONFIRM_OR|8006A7A8の元OR完了後|V0=消去前game synthetic、S0=元選択入力|
|ANIMATION_BEGIN|800D5660 slice後|同requestの確認済みroute、元70/05 admission|
|COMMIT_ENTER|800957A8 slice後|89/05のcall occurrence、SP/RA、saved register values|
|COMMIT_TAIL|80095DA4末尾flush後|元latched returnと復元SP/RA/S0..S7/FP/V0|

原入力decoder 8005499Cは2portを順番に処理する。P1 packetは80156440、P2は+22。
P1 raw bankは801557E0、P2は+8。mapped bankは各raw bank+10。
各bankの+2=edge/repeat、+4=held、+6=release/repeat。
無効packet pathでもこれらを0にclearしてから80054BB4へ進む。
したがって**bankゼロは有効releaseの証拠ではない**。

P1の初版はstatus=0、digital ID=41、原valid branch、元decoded word、
同decoder call/port occurrenceを全部要求する。rawとmappedのgenerationは
INPUT_PUBLISHで同時に一つだけ発行する。port開始時に古いpublished sampleを無効化し、
途中sliceから古いbankをeligibleにしない。重複、欠けたheader/word、別epoch、
別port、pointer逸脱、nested decoder callはinvalid通知またはcancelへ。
他portのinvalid packetをP1のreleaseと混ぜない。

INPUT_HEADER/WORDは後からpacket bufferを読み直すのでなく、元のload/組立てで
実際に使われたregister値をcaptureする。P1 raw heldはdecoded wordの16bit反転と
一致することを要求する。native active-low wordはdecoded wordをbyte-swapした値。
mapped heldはidentity table80156010の16u16がFFFF XOR(1<<i)であることと
raw/mapped一致を同occurrenceで確認する。game-bank→nativeを二度反転/交換しない。

fresh追加guardはraw/mapped双方で `edge & held & ~release_repeat` が0080、
edge/heldも0080、他ボタン無し。releaseは有効なcompleted sampleだけから認定する。
policy.sampleのgenerationはparser publishの世代であり、VBlank数、host callback回数、
handler呼出し回数ではない。eligible promptを開いた時点の既存sampleをarmに流用せず、
その後の有効release→fresh pressを要求する。row/mapping/資格変化はarmを捨てる。

### debug inputとgame syntheticは別

有効なcontroller packetとして届いたdebug pressを、明示したtest-input経路として
受理してよい。物理入力であることの証明を追加要件にしない。test結果では実操作と区別する。
Coordinator.Sample.syntheticに渡すのはこのrouteの**game command synthetic**
(8013C06Cを原handlerがloadした値)であり、単にdebug入力だから1にするのではない。
そのfieldは8006A7A4で原処理がclearするが、8006A7A8後のV0には元値が残る。
後からclear済みRAMを読んで「synthetic無し」としてはいけない。

runtime v1/v2/v3/v4のdebug-pending拒否は任意の初期host制限。単発pressが通常samplingで
expireしてから70/05へ到達する場合、requestがdebug由来でもbeginを試せる。
継続注入/長いinput_routeを受理したい場合は別の明示test profileでhost capabilityを
広げる。その際も非破壊pending照会、game入力valid/fresh、VM/epoch所有は維持する。
現recipeはruntimeのその制限を黙って解除しない。

## 確認とVM route decoderの契約

静的に確認したaddress/field:

- VM operand pointer8013BF78、opcode slotはGP+28C、期待GP=8013BCF0。
- VM depth8013BF98、return stack80150D08（各word）。admission/commit/promptのlandmarkはdepth6/7に限定。
  元loaded scriptはdepth8以上へ進むため、通常dispatchは1..32の保守的上限を設け、
  captureは先頭7wordまで。上限外は表示を戻し、このscopeを再消費しない。
- active menu ID byte8013C12C、row byte80156168+menuID。
- row→semantic byte table80152660+row。51/02の8006AE90は、このsemanticを
  左shift1して5001をORした元return値を作る。semantic0なら5001。
- opcode51 dispatcher8006A5CC、subtable8011E024、sub01→8006A72C、
  sub02→8006AE90。subdispatcher戻りは8006A600、outer VM戻り80069AF4。

初版routeを、単なる現在PCではなくhost occurrenceとして次の順で結ぶ。

1. parameter80011D56、51/01/mode0、menu11/row0/semantic0、depth6、
   stack末尾800173B1でpromptを開く。完全な6word prefix、SP/RA、VM-root generationをcapture。
   同promptのpollのたびに新battleを発行しない。非eligible rowに移ればsample資格を捨てる。
2. 有効release→fresh□単独でrequestを作る。同CONFIRM_ENTER occurrenceの
   8006A7A8後で一度だけlocal S0に0020を追加し、元○branchへ進める。
   共有bank/remap/synthetic fieldへの書込みはしない。元store/CPS/epilogueを残す。
3. 同VM callのreturn5002を確認し、その後parameter80011D5Fの51/02、
   元return5001/semantic0を確認。CPS yieldや別callのV0を代用しない。
4. join parameter80011DFC、次のanimation-root call parameter80011E5D/opcode06を確認。
5. depth7、capture済み6word prefix+末尾80011E61、parameter8001845Fの70/05、
   caller RA800D4708で800D5660を認定。通常結果計算/演出setupは既に原順で通る。
6. 同battle所有を維持し、元loaded script、70/0F、map再構成を通常実行。
   未認定のinteractive wait/別root/owner不一致はhost scopeをcancelして表示を戻す。
7. parameter80011EEF、89/05、callee800957A8、caller RA80093528、
   subdispatcher saved outer RA80069AF4でcommit entryを記録。
8. 元normal tailでSP/RA、S0..S7/FP復元、V0=6001、同occurrenceを確認して即解除。
   outer VM帰還/次map prompt完成は別の到達確認であり、このtailだけで成功を拡張しない。

VM_DISPATCHはflush後、元interrupt check前の「予定call」を記録する。
IRQでguestが割り込む場合もあるので、これだけでcallee entry完了としない。
CONFIRM_ENTER/ANIMATION_BEGIN/COMMIT_ENTERで実際のentryとcaller frameを照合する。
VM_RETURNも記録済みcaller SP/routeを照合し、同一数値addressの再訪を同battleと誤認しない。

host begin handshakeはCoordinator.can_begin→host_begin→Coordinator.begin。
failclosed host拒否なら追加guest分岐なしで元animationを続ける。□が元確認を通した後に
host拒否されても、確認を巻き戻したり、処理をreplayしたりしない。
終了時はCoordinator.normal_tail→同lease host_endを同thread上で続けて実行する。
`Host.end` / host_endを呼ぶのはこの正常tail成功の一か所だけで、invalid/root/再入/
handshake失敗などの取消は`Host.cancel` / host_cancelへ分離している。
不適合なら専用host_cancelとCoordinator.cancelへ。失敗を正常完了と数えない。

begin済battleはcancelでも再消費不可。次戦闘は新battle/prompt occurrenceと有効releaseを
必要とする。元pad入力を中立化する機能はこのrecipeにない。□保持が別の新skip要求になる
ことは防ぐが、加速中の他入力や次menuのゲーム既存repeat意味が同じとは約束しない。

## Source preparationと検証

```
python public/visual-skip-game-recipe-v4/prepare_game.py \
  --generated private/project/generated \
  --boot private/project/disc/SLPS_025.30
```

既定はmemory上だけで検査し、SHA/件数metadataだけをstdoutへ出す。
新private出力を明示すると5shardと自作bridge/headerを出力する:

```
  --output private/visual-game-bridge-v4 --private-root private
```

BOOT、dispatch、shard115/122/123/137/158を完全hash-check。関数owner内の
anchor個数、slice cost、latched returnとflushを照合する。全追加は専用marker内に置き、
marker部分を除いた出力が元shardとbyte-for-byte一致することを必須とする。
これにより全原store/guest cycle/CPS/VM pushを保持する。元のdebug記述も削除せず、
新loggerは追加しない。出力manifestは各siteのowner hashを記録する。

splicerは自作bridge/headerと依存するcoordinator header/runtime v4 ABI headerもhash-checkする。
未解決APIをinert stubで成功扱いするfallbackは入れない。Coordinator実装はruntime v4が
既に持つ1objectを共用し、二重linkしない。
生成Cは新private出力以外へ出さず、既存generated/mirror/normal binaryを変更しない。
PS1通常calculationのpristine pinsだけを受理する。既存SFC-owned splicesを含むshardへ
重ねることは拒否するため、将来の組合せは別composite recipe/hashが必要。

SFCとの合成でも各ownerを分離し、原commit-tailに両方の通知を置く。SFC側の
fail-stop/保存禁止をvisual終了で解除しない。既存SFC計算・PS1手動反撃例外は維持する。

## Build接続（新private binary専用）

出力一覧:

- `SLPS_025.30_full_{115,122,123,137,158}.c`: 元の5objectを置換する。
- `srw_visual_title_decoder.cpp`, `srw_visual_runtime_bridge.cpp`: 新たにcompile/linkする2object。
- `game_notifications.h`, `title_decoder.h`, `visual_skip_scope.h`, `srw_visual_skip_host.h`。
- `notification-manifest.json`: 入出力hash、全site owner hash、依存pin、必要runtime revision。

各shardのcompiler/flagsは同じnormal binaryのものを引き継ぎ、出力dir、元generated dir
(decls等)、v4 runtime/includeをinclude pathにする。新2cppはC++17で同じruntime ABI/feature
flagsを使う。直接compileの形は次のとおり（元compile flagsを必ず引き継ぐ）:

```
$CXX $NORMAL_CXXFLAGS -std=c++17 -I$NEW_GAME -I$RUNTIME_V4/runtime/include \
  -c $NEW_GAME/srw_visual_title_decoder.cpp -o $NEW_BUILD/title_decoder.o
$CXX $NORMAL_CXXFLAGS -std=c++17 -I$NEW_GAME -I$RUNTIME_V4/runtime/include \
  -c $NEW_GAME/srw_visual_runtime_bridge.cpp -o $NEW_BUILD/runtime_bridge.o
```

CMakeなら新targetの5shard sourceをこの新pathへ置換し、`target_sources`で2cppを追加、
`target_include_directories`で新game dirと元decls dirを追加する。
`srw_visual_skip_scope.cpp` はruntime v4に1回だけ含める。元5objectと置換5objectを同時に
linkしない。v1/v2/v3 runtimeは必要なtimeline/title-health API不足により不可。
COSIM、PGXP、overlay DLL buildはcompile-time拒否。実際のsoftware-only admissionは
runtime v4が自身のcapabilityから判定する。別rendererを推定でsoftware扱いしない。

## Native source gateとhost所有のhealth確認

bridgeは全通知で登録済みreferenceを要求し、既存 `dirty_ram_text_native_ok_ranges`
と `dirty_ram_span_get` を照合する。RAM physical `(start,length)`:

```
(5499C,254) (69850,16B8) (934F4,44)
(957A8,604) (D46D4,44) (D5638,8C)
```

広めの69850..6AF08はVM/root/confirm/semantic handlerの連続領域。
上記range不一致、dirty overlap、reference未登録ならbeginを拒否し、activeならcancelする。
MMIO経由loadやguest cycle追加はしない。既存native guardのdiagnostic counterは
不一致時に増え得るが、このbridgeに新logger/動的観測はない。

v3/v4はこのpredicateをstatic `title_health` callbackとして一度runtimeへ登録する。
登録先はstatic binaryのprocess寿命を持ち、置換/解除不可。同じpointerの再登録は無変更。
restore/resetはscopeとepochを失効させるが、static callback登録だけは保持する。
runtime自身のactive midframe audio pump/VBlank境界でcallbackを照会するため、
active後にhook対象がinterpreterへ移行してtitle通知が全部消えても、次のhost境界で
native proof失敗を検出し、same-timeline SPU catchup/drop/cancelで表示音声を戻す。
これは不一致を検知する次のhost境界までの保証であり、命令単位の即時検知ではない。
callbackはdecoder通知、guest再入/書込み、scope API変更、loggerを呼ばず、登録済み
native reference/ranges/dirtyだけを読む。hostはcallback不在・exact1以外・再入を拒否する。
このcancelを元89/05正常完了や省略成功として扱わない。
上記2つの非対話reset以外のopcode51、VM owner/root変更、invalid caller/native proofは
同leaseをcancelして表示を戻す。restore/resetはruntime timelineが先にscopeを解放し、
次通知でtitleのpending入力/要求/commitを全破棄する。

## v4の最小host監査

親担当の実比較では `PSX_SRW_VISUAL_SCOPE_AUDIT=1` をそのprocessだけに指定する。
runtimeは受理transition時だけstderrへ累積 `begin / normal_end / cancel` を一行出す。
guest RAM、入力、PC、lease値、title callback値は出力しない。
正常tailとcancelを同じend件数へ混ぜない。invalid/health/restore/reset/再入はcancel扱いで、
wrong token・二重呼出しはどの件数も増やさない。通常無□試験は受理transition無し、
当該一戦の□試験は `begin=1 normal_end=1 cancel=0` がhost側正常終端の必要な証拠。
この監査だけで結果同値・次prompt到達・全演出網羅・速度改善を宣言しない。
監査無しと0/01等はstderr無出力で、書式は三つの累積件数だけに固定する。

## 検証と残る確認

`sh run_tests.sh`:

- Python10 testsを通常/-OでPASS。元5shard byte-for-byte復元、全16site、main/alias coverage、
  局所S0 OR、BOOT上のtarget/operand、pin/anchor改変拒否、新private出力のみを確認。
- C11/C++17通知header syntax PASS。
- decoder: O0/O2/NDEBUG/UBSan/ASan+UBSanの各1088 checks PASS。
- 実runtime_bridgeとupstream CPUState headerをfakehostへlink: 同5設定の各610 checks PASS。
- 全通知/confirmでRAMとCPUの無変更を確認。実bridgeではCPUState全体を比較。
- fresh release→□、invalidゼロ非release、repeat/chord/remap/game synthetic拒否、wrongcaller、
  mutation10種のbegin拒否、restore pending/active、host拒否、active cancel、元depth8経路、
  元normal tailだけの即解除、次戦fresh要求、未terminal consumed battle再消費拒否を確認。
- 実health callbackのdirty/reference喪失判定とCPU/RAM無変更、title通知無しの照会を確認。
- ASanのleak検査は環境制約で無効。timing/performance/映像音声同値はこの純試験に含まない。

親担当の新private build/通常操作比較で、□未使用時と使用時の元commit/cleanup/次prompt、
復帰音声/pacing、次戦の通常演出を確認する。test inputと実操作を区別して記録する。
この段階で物理packet provenance不在を停止条件にしない。

元guest演出処理、FX/RNG呼出し、HP/EN drain/commit/cleanup、guest clockは原順を保つ。
一方、host実時間を圧縮すると同じ実時間のholdがより多いguest frameでsampleされ、input
repeat、入力時点に依存する分岐/RNG消費が変わり得る。元入力を中立化せず、sample数や
wall-clock同値は保証しない。一回のfresh□が新たなskip tokenへ持ち越されないことと、
ゲーム本来の後続menu入力効果は別の契約である。

# SFC ordinary final: 次の純 adapter と Linux 接続契約

2026-10-18。既存公開資料、現在の自作 C++、私有生成 C / dispatch の静的読取りに基づく。新しいゲーム実行、動的観測、旧 Redux / observer 実行、既存 source 変更は行っていない。本書は次の実装案であり、final 接続成功の記録ではない。

## 結論

次の実装単位は **PS1 の解決済み当否・自然 critical・選択 action を、既存 SFC finalizer へ変換し、PS1 結果 record 用の値へ戻す純 adapter** とする。算術 finalizer を増設しない。まず人工境界テストで、現在の core-only 固定例では現れない防御順序、倍化、最小1、HP同値、miss、古い kill flag の除去を検証できる。

これは「PS1 resolved outcomes + SFC ordinary final arithmetic」という明示的な段階である。SFC 自身の当否・critical 抽選、盾等、PRNG seed / 保存所有まで移植した段階とは区別する。

- 現 [sfc-core](sfc-core/sfc_core.hpp) に `evaluate_resolved_ordinary` は実装済み。新 adapter はこれを一回呼ぶ。
- 現 [core-only prototype](sfc-core-trial/README.md) の native x86 成功は damage core の接続証拠。通常命中・非倍化では final の数値が同じなので、同じ575/443だけを final 新規 coverage としない。
- 将来の結果公開候補は `80095758` の直前。BACC や core return に final 値を置くと、PS1 後段が再補正する。
- 現生成 C では `80095758` が本体と overlapping alias に重複する。main body 一箇所だけの編集は全到達経路を覆わない。
- 固定敵は active skill60 と盾資格を持つ。過去に半減しなかった一例から「通常中立」を恒久認定しない。純 adapter の neutral 宣言は、実ゲーム資格を証明しない。

## 1. 既存 finalizer の確定した契約

[sfc-core.cpp](sfc-core/sfc_core.cpp) の入力は core0..10200、現在HP0..65535、解決済み `hit / defend / doubled`、明示 ordinary profile。出力不変で domain / profile を拒否する。

1. 防御なら floor(core / 2)。当否・倍化より先。
2. miss は damage0 / nonlethal。最小値処理も HP0 の lethal 判定も通らない。
3. hit かつ critical **または** heat なら一回だけ `min(9999, damage * 2)`。両方あっても一回。
4. hit の damage0 は1になる。最小10ではない。
5. 現在HPで cap。cap前 damage >= HP なら lethal。同値も含む。
6. 非倍化には9999 capがなく、core10200はHPに余裕があれば10200。

SFC reference flags の miss20 / defend100 / doubled10 / lethal8000 は **PS1 record ABI ではない**。その整数を直接代入しない。特に SFC miss20 を PS1 に入れると防御 mode と衝突する。

根拠: [SFC final 原命令の限定77ケース](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/sfc-final/REPORT_ja.md)、[PS1/SFC 境界比較](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/ps1-final/README.md)。前者の反撃 critical / tail は静的対応確認であり、通常攻撃77ケースを反撃全体の実測に読み替えない。

## 2. 実装する純 adapter の仕様

提案名 `sfc-resolved-final-adapter`。RAM、CPUState、アドレス、I/O、RNG呼出し、HP / EN / 弾数 writer を持たせない。runtime extractor と分離し、人工 scalar だけで検査する。

### 入力型

| field | 契約 |
| --- | --- |
| profile | `unknown` と `ps1_resolved_sfc_ordinary_v1`。後者だけ許可 |
| ordinary_evidence | `unknown` と `declared_neutral_fixture`。後者は caller が明示した限定条件であり、live の自動認定ではない |
| ps1_result_flags | u16 domain。bit0は解釈せず保持する文脈bit、bit1 hit、bit2 natural critical、bit3は仮の旧kill、bits5:4はaction mode |
| ps1_spirit_projection | UNIT_WORK+8から別 extractor が選んだ spirit bits。受理する効果は bit17 `0x00020000` の熱血のみ。bit27魂、bit22てかげん、その他未対応bitを拒否。raw word 全体ではない |
| defender_action | 最初の限定domainは通常weapon slot0..17、FC防御、FD回避。0..17は本 adapter の受理範囲で、全ゲームの最大slot認定ではない。FB / FE / FF / その他は初版拒否 |
| linked_target | u8、FFのみ。別対象リンクによるFC/FDのmode変換は初版対象外 |
| current_hp | 明示された解決対象の現在HP、0..65535。maxHPや表示後HPではない |
| core_present / core_damage | hitなら必須、0..10200。missなら欠落を許可。presentならmissでもdomainを検査 |
| unsupported_effects | 明示的な未対応効果の集合。0だけ許可。これが0でもlive特殊能力不存在を単独証明しない |

raw status の都合のよい mask 除去で neutral を成立させない。spirit projection と unsupported effects の作成責任は別の静的 / runtime extractor 契約に残す。最初の純テストは人工の宣言付き入力である。

### 変換

- `hit = (flags & 2) != 0`。
- `natural_critical = (flags & 4) != 0`。missなのにcriticalなら、普通のmiss経路と矛盾するので拒否。
- `mode = flags & 0x30`。FCなら20、FDなら30、通常weaponなら00を必須とする。mode10とaction不一致を拒否。FD30は `defend=false`。この adapter は命中値を半減したり、当否を再抽選したりしない。
- `defend = mode == 0x20`。AI予測のceilとは別の実damage防御。
- `heat = (spirit_projection & 0x00020000) != 0`。
- `doubled = natural_critical || heat`。自然criticalとheatの出典を出力metadataでは分けて保持する。
- 許可結果bitsは `0x003f` まで、かつmode条件を満たすもの。40、80、100、200、400、その他未知bitsは拒否。old kill8は再計算対象なので許可する。
- missでcoreが欠落した場合、既存 finalizer に内部的な0を渡してゼロ結果を得てもよい。ただし `core_present=false` を出力に残し、未算出coreを「算出値0」と報告しない。`after_defend` 等も測定値として公開しない。

### 出力型と失敗

`damage`、`ps1_result_flags`、`lethal`、`hit`、`natural_critical`、`heat`、`core_present`、`resolution_origin=ps1_resolved` を返す。必要なら内部 SFC 段階値を別の診断値型で保持するが、PS1 flags と同じ型名にしない。

出力flagsは既存mode / bit0を保持し、hit2 / naturalCritical4 / kill8を意味から組み立て直す。特に旧kill8は一度除去してから、**今回の** lethal で再設定する。heatだけでcritical4を立てない。SFC reference8000をコピーしない。

全入力を先に検査し、既存 finalizer が成功してからローカル結果を出力へ代入する。エラーは列挙型で返し、全出力field不変。エラーをdamage0や中立成功として返さない。

### 最低限の境界テスト

以下は人工scalarの期待値であり、新しいゲーム観測ではない。表のHP省略時は20000。

| 入力 | 期待 |
| --- | --- |
| core651、hit、FC20、防御、critical4 | damage650。PS1後段の488とは異なる |
| core651、heat + critical | damage1302。二重倍化しない |
| core651、heatのみ | damage1302、PS1 critical4は0 |
| core3、defend + critical | damage2。順序を逆にした3を拒む |
| core1、defend + critical | damage1 |
| core0、ordinary hit | damage1 |
| core10200、通常 / 倍化 | 10200 / 9999 |
| core650、HP649 / 650 / 651 | damage649 / 650 / 650、lethal true / true / false |
| core0、hit、HP0 | damage0、lethal true。純domainの人工境界でありlive死体攻撃の許可ではない |
| miss、core欠落、HP0、flags1 | damage0、nonlethal、flags1、core_present=false |
| miss、core欠落、仮の旧kill付きflags9 | damage0、flags1。旧killを残さない |
| hit、core1、HP100、旧kill付きflagsA | damage1、flags2。旧kill除去 |
| FD30、resolved hit、core201 | damage201、mode30保持。防御半減しない |
| bit0あり / なし | 数値は同一、bit0のみ正確に保持 |

拒否テスト: unknown profile / evidence、unsupported effects、linked!=FF、魂・てかげん・未知spirit bits、未知result bits、mode10、FC30/FD20/weapon20、FB等の未対応action、miss+critical、hit+core欠落、core10201、HP65536、flags65536、byte幅超過。各エラーで多field sentinel不変を検査する。現在の `sfc-core` テストを重複実装するより、変換誤り・幅・domain・出典・stale killを中心に追加する。

## 3. 将来の runtime extractor / publication の最小契約

### 各境界の値の意味

| 境界 | 静的に確認した意味 |
| --- | --- |
| BACC | 現core-onlyの `s1/gpr17` は source-derived damage core。ここでfinal値にしない |
| 80095284 | core functionの戻り。PS1倍率・防御・特殊・最低10がこの後に残る |
| 800951EC / 800951FC | scheduler戻り。リンクFFのmissは95758へ直行し、criticalとdamage functionを呼ばない |
| 80095244 | PS1自然critical bit4をresultへ保存済み。ここでhit/criticalをsnapshotできるが、特殊helperが後でhitを消す場合がある |
| 80095758直前 | `s2/gpr18` が仮のfinal damage、`s3/gpr19` がresult pointer。既存二つのstoreが同じs2を+4/+2へ保存する |

外側 `8009510C` のframeは0x1F8。保存元caller RAは `u32(sp+1F4)`、通常caller continuationは `80094A00`。`s5/gpr21` と `s7/gpr23` は攻守 **side index 0/1**。BACCで使ったmap unit62/7ではない。`fp/gpr30` はreceiver effective object、`u16(fp+16)` が現HP、`u16(fp+1A)` がmaxHP。`u8(sp+1C8)` がリンクbyte、`u32(sp+1FC)` がincoming descriptor pointer。バインドはproducer開始時に固定し、演出後のglobal actor再読で対象を決めない。

hit側はBACCで得た値を「exchange / direction / result pointer / outer frame / source profile」のtokenへ持たせ、return後にも同一性を検査する案がある。ただしmissにBACC tokenを必須にしてはいけない。missを認識する別のprefix/final経路が必要。単一processの適用済みbitmaskだけでは保存復帰・再入・次戦闘の寿命を扱えない。

### overlapping alias と CPS

私有生成 `SLPS_025.30_full_137.c` の `block_80095758` は次の両方にある。

1. `func_8009510C`
2. `psx_alias_body_8009510C`。`func_80095468` / `func_8009546C` がこのaliasへ入る。

現在の dispatch は `800954E4`、`80095540`、`800955D0`、`800956C8`、`80095758` 等を `func_80095468` に登録する。一方scheduler / core / barrier / shieldの一部continuationはmain bodyへ戻る。直進・miss・slice再入・helper後帰還によって両bodyが候補となる。

従って将来のspliceは、両bodyの同じsemantic boundaryへ同じ自作wrapperを置くか、dispatcherと直進fall-throughを両方覆う共有boundaryへ生成方式を整理する必要がある。後者を無検証で採用しない。host callをguestの追加JALのように扱わず、guest GPR / HI / LO / SP / saved RA / load-delay状態を契約どおり保つ。元epilogueとCPS `80094A00` 帰還は保持する。既存slice checkより前の呼出しで再開時の二重適用を作らない。

### 最後の置換だけでは巻き戻せない副作用

後段には単なる計算以外がある。

- linked target rebuild / effective copy。
- barrier `80097CEC`、shield `80098140`、evasion `80098034` の呼出し。
- barrier後のresult flag writes、descriptor `+1B/+1A` byte writes（80095474 / 8009547C）。EN関連の追加状態を後からdamageだけ上書きして取り消せない。
- shield成功時halfとresult flag、evasion時hit bit消去 / 特殊flags。
- mercy、吸収flag400、HP cap / kill flag。

late final置換の安全な初版は、特殊が適用されないことをsource/live preconditionで明示した狭いprofileに限る。helper return0、最終flags、EN fieldの同値だけで「将来も中立」「SFC damageでも同じhelper判断」と証明しない。helperがdamageやRNGを入力にする場合、PS1中間値で一度走らせた後にfinalだけ替える一般化はできない。

fixed enemy の skill60 は実際に盾資格を持つため、現trialの575/443は helper全域中立の証明ではない。先に純adapterを完成させ、runtime接続時には有効資格・未対応能力を拒否するextractor、または採用する特殊規則と副作用所有を個別に確定する。

80095758で既存flag8が既に立っている場合、damageだけ変更して8を残すと後段が撃墜処理へ行く。flag修正とdamage公開は一組。flag8はcaller側でも使われ、`80094A00` の2側計算loop後、`80094A24` と `80094A54` にkill確認 / 他側kill除去がある。lethal対応を「第1発が殺せば第2結果を計算しない」という想定だけで実装しない。撃墜・支援・結果scriptの整合は純lethal算術テストとは別gate。

## 4. 表示・HP・資源の所有者

最小案では新adapterは値だけを作り、既存側が次を所有する。

- result `+4` は表示へ渡す残量。既存 `80095758` が初期化。
- result `+2` は後のcommit量。既存 `8009575C` が初期化。
- enqueue / descriptor HPアニメーションは既存表示処理。
- 実HP / EN / 弾数 / 撃墜後処理は既存 `800957A8` 系。

新adapterが先にHPを減らす、既存commitを再呼出しする、+4=0をcommit済みと扱うことをしない。+2はcommit後も残り、既存commitは冪等ではない。過去の通常一往復の各一回HP store証拠を全戦闘 / Linux全経路の exactly-once 証明へ拡張しない。新runtimeでwriter回数をまだ確認していない点はそのまま残る。

根拠: [結果producer / consumer](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/ps1/result-boundary/REPORT.md)、[自然一往復のhandoff](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/ps1/battle-handoff/REPORT.md)、[資源handoff](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/ps1/resource-handoff/REPORT.md)。

## 5. 全SFC当否 / critical / RNGへ進むための残契約

### 既に式が確定している部分

[SFC hit resolution](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/sfc/hit-resolution/REPORT_ja.md) と [SFC final critical](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/sfc-final/REPORT_ja.md) に基づく。

- adjusted_hit はu8。`raw16 % 100 < adjusted_hit`。0はmiss、100..255はhitだが通常hit抽選の1draw自体は行う。core hitを表示100%でclipした値に取り替えない。
- 回避はworking hitをfloor半減。特殊/statusによる0/100上書きは別の条件で、未同定効果をneutralへ吸収しない。
- 通常hit後、heatは自然critical drawを飛ばし共通×2枝へ。
- heatなし: `delta=max(0,min(attackerReaction,limit)-min(defenderReaction,limit))`。SFC raw flag0100時はdeltaをfloor半減。UI名の推定はしない。
- threshold=delta+1。256ならu8 wrapの確定criticalでdrawなし。それ以外は `(raw16 & 255) < threshold`。mod100ではない。
- missはcritical drawなし。heat+hitはhit用だけ。ordinary hit / no heat / no wrapならhit用とcritical用の2draw。
- SFC PRNGは64個u16 ringと偶数byte pointer0..126。`raw=words[((p-0x6e)&0x7e)/2] XOR words[((p-0x30)&0x7e)/2]`、`words[p/2]=raw`、`p=(p+2)&0x7e`。

この部分を実装する場合は、既存 finalizer と別の **explicit RNG state in/out resolution kernel** にする。PS1 memoryもBIOS randも呼ばず、入力検証失敗時はstate/output不変。新finalizerを複製する必要はない。

### まだ決める必要がある部分

1. **初期状態**: SFCのseed/initはSRAM・ROM表・初期化タイミングに依存する。PS1 randの値や任意seedから「SFC同一列」を名乗らない。固定診断用に明示stateを与える案と、campaign起動時の忠実initは分ける。
2. **保存 / 読込 / rewind**: 64word + pointerだけでなくstream version、exchangeの進行状態もownerに結び付ける。PS1既存saveがhost stateを自動保存することはない。
3. **draw所有**: PS1 `8007C798` は履歴matrixを読み書きしrandを呼ぶ。`80098224`のcritical、特殊helper、結果script `800D3108` 系もPS1 PRNGを共有する。SFCで抽選し直すなら旧combat draw / 履歴更新の実行方針を決め、単に両方を走らせない。
4. **演出stream**: 既存PS1 script乱数とSFC combat streamを独立させる方式は一つの設計案。seed/保存/skipでの継続まで明示する必要があり、既存の「原PS1 RNGを保持するskip」の契約と同一ではない。
5. **当否修飾 / heat/status mapping**: PS1 bit17熱血をSFC共通倍化に使う算術対応は可能だが、SP消費、解除タイミング、命中status、SFC0100、魂などの全状態変換は未完成。
6. **原子性**: SFC RNG state更新と、その抽選から得たpacketの一回公開を同じ交換tokenに結び付ける。preview / yield / retry / animationで再抽選しない。

## 6. source / backend / 適用資格

現在の固定trialと同じく、UI BOOT identity、対象byte span hash、registered native clean ranges、precise-slice0、lockstep0、no PGXP / COSIM、force-interpreter overlapなしを前提にする。core / outer / commitのstock-UI span一致は [binding audit](binding-audit/stock-ui-functions.json) にあるが、追加するhelperやhit/RNG依存spanは別途照合が必要。

本体 / alias / slice経路を含むdispatch coverageはsource hashと別の問題。全matching boundaryを通らず元経路が続いた場合、prototypeでは適用資格失敗であり成功として数えない。予測callerを元計算へ返す意図したfallbackと、未知profile / backend bypassによる失敗を区別する。

初版はpure adapterのみなので、unknown時は出力不変errorで閉じる。将来のruntimeでは、初回の結果公開前に両側の資格を確認することが望ましい。第1側を変更した後、第2側の未知条件で元処理へ戻るだけではmixed exchangeになる。単に試験不合格と表示することと、一般runtimeを安全に停止 / 復帰できることは別契約。

## 7. 次の担当へ渡す完了条件

1. 上記のpure adapterと人工境界 / 拒否テストを追加。既存 finalizer呼出しを使い、I/O / RNG / game sourceを含めない。
2. profile名と出典に `ps1_resolved` を残し、「全SFC final integration完了」と報告しない。
3. host testでは数値差、flags変換、missing core、幅、出力不変を検査。可能なら既存のC++ debug / optimized / sanitizer方式へ揃える。
4. runtime担当は、miss prefix、main / alias二重境界、helper副作用、旧kill除去、caller / commit所有を満たすextractor / publication契約を別に仕上げる。
5. SFC RNG seed / save / streamは次の未解決課題として維持する。今回のpure adapterを進めるために未決seedを捏造する必要はない。

補助根拠: [防御/回避action consumer](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/ps1/counter-action/REPORT.md)、[固定live入力・実際の盾資格](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/REPORT_ja.md)、[過去core-only一往復](https://github.com/nabu1979/romhack-srw3-rebuild/blob/main/analysis/sfc-ps1-rules/integration/gm-native-diagnostic/README.md)。これらは保存済みの証拠として読んだもので、旧実験を再実行していない。


## 8. 2026-10-18 続行結果

- [SFC explicit-state kernel](sfc-resolution-kernel/README.md) を追加。攻守それぞれの限界値を用いた当否・自然critical・熱血の選択とdraw数を純C++17で実装。native O0/O2/ASan+UBSan、aarch64 GCC/QEMUで各11,933,869 checks通過。保存済み240 hit/RNG投影と10 criticalケースを照合。campaign seed/save、runtime抽選置換は未実装。
- [特殊効果の静的契約](special-effect-contract/README.md) で22 source span一致を検査。固定enemyは盾skill60の資格が残るため、両方向のordinary-final実ゲーム試験は現時点で実行しない。盾が偶然不発だった観測を増やしてneutral認定する方法は採らない。barrierのdamage依存descriptor副作用、前段trait evasion、miss prefixの区別を記録。
- pure final adapterとexplicit-state kernelは独立部品として成立。これらを接続済み、全SFC戦闘再現済みとは扱わない。次はSFC側の特殊能力対応とseed/save/stream所有、全対象の武器・能力mappingを閉じる。

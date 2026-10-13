# GM固定一往復: 診断専用candidateの静的・host gate

## 結論

**診断版はactive1644B＋NOP8B＝1652B。同関数[8007B598,8007BC0C)内に収まった。**

固定新規開始入力だけに使う、配布不可の技術接続診断案。任意状態を安全にSFC化する製品実装ではない。原EXE/媒体patchは未生成、ゲーム/native CPU実行も0。

- builder1020B → 788B
- 最小guard168B
- SFC能力式の実計算68B
- 元PS1 fallback312Bは移動後もbyte同一
- tail/epilogue320B → 308B
- active1644B、padding8B。元範囲との異なるbyte数1211B、連続差分span176本（memory内比較、patchファイル未生成）

共通化した9ブロックは合計244B回収。terrain条件/slot抽出を共用し、0/40/70/100への変換を算術化、ほかload/join/delayを整理した。元builderのhelper順とside effectを削っていない。元fallbackの段階丸めも変更していない。

生成された1652BのSHA-256:
8bc32a034d0a0823941939b6aab0a88cebea9a9e19a8dabe63f1777e470e69c1

## native最小guardとobserverの分担

nativeに残す:
1. u32(sp+404)==80095284。現在raではなくsaved original callerを最初に確認
2. fp/s5/s4が62→7/slot1または7→62/slot2
3. saved original s3 u32(sp+3EC)が方向別8013C110/8013C108と一致
4. pointer一致後だけu16(result)を読み、方向別flags3/2（既知通常hit/noncritical）を要求

unknown callerではsp+404の1読取だけで元PS1へ戻る。未知result pointerはdereferenceしない。これらのguardに該当しないcallは元312Bへ戻る。追加codeはmemory store0、frame/state/table追加0。

host observerへ移した固定条件:
- half0、linkedFF、selected weapon ID825/784
- unit62/raw22/robot224/pilot322/L4、およびunit7/raw9/robot211/pilot170/L2
- 既知packed row/status0000FFFF、variant/機体改造/parts0
- mode9、両機の既知space条件、defender tile24、tile factor100
- prepared/raw気力100、既知能力profileとsource table/mountの同一性
- 現HP800/900、EN91/80、GM管理弾数8

observer_contract.pyは**host-only契約模型で、実Redux観測へは未配線**。profile/資源等が違うcallをnative guardだけで拒否できるという主張はしない。実診断時はcall前raw-inputと算術入口prepared-inputを毎回照合し、不一致ならSFC算術前で停止・破棄する。既存builderが準備中に行うside effectを「全副作用前拒否」とは呼ばない。

解決後も盾/barrier等を入口で先知りしない。最後のresultとouter modifierが中立、damage325/357、非致死、EN/弾数の既知条件であることを確認し、逸脱時はraw/resource commit前で停止・破棄する。HP/EN/ammoの唯一のownerは元writerのまま。追加HP減算やhost damage注入はしない。

## 算術・ABI

敵attack/defense係数49400/16830、GMは52200/16435。source-derived profileのTw=100/tile=100という条件で:

core = max(0, attack_coefficient × live_Ma − defense_coefficient × live_Md) // 10000

最終325/357を定数返しするmockではない。気力byte255でattack最大13,311,000、defense最大4,291,650なのでu32内。比較してから負差を0にし、積差後の/10000を守る。

tail-entryはs1=core、s2=51EB851F。guard拒否前にs0–s7/fp/sp/gp/raや保存slotを書かない。追加temporary a2/a3の旧値も、元core/tail read-before-write集合に含まれない。callee-save/stack復帰は元契約を保つ。

opaque helperは通常ABIを保ち、declared argumentsを取り、caller return PCの数値を意味判定しない前提。呼出し位置が変わるためliteral return PCは変わる。helper本体の新解析や実native同値の証明は行っていない。

## 検査

- 全EXE307,712 aligned-word scan: 既知5外部JAL→entry、外部direct encoding→interior0。unknown indirect entry不在/到達可能性の証明ではない
- 元413命令CFGおよび1652B候補のbranch/load/HI-LO delay、helper順/経路列、元stack store列を検査
- 最小guard/SFC/observer模型:17 tests、通常/-O両方合格
- 同一入力500ケースで元312B coreとcandidate fallbackが結果/live register一致。独立既存Python模型にも一致
- 保存済み同一一戦2方向: 元PS1 336/326、SFC候補325/357
- SFC coreを直接408入力で式と照合。これはruntime固定入力の拡大ではない
- 圧縮10 scalar/static testsと36,864局所host差分ケース（opaque helper9,018 calls）合格。通常/-O
- whole-function有限host結合287件（対象2、fallback285）。既知5caller、対象外方向/flags/resultpointer等を含む。helper順/宣言引数、prefix読取、全store、callee保存/sp/returnが一致。opaque helperとの結合であり全game実行ではない

原命令のbounded host意味評価は実施した。ゲームエミュレータ/native PS1 CPU/実表示/HP・資源commit/fresh bootは実施していない。

## 次工程の条件

この段階の成果は実寸とstatic/host比較まで。次に必要なのはobserverをReduxへ配線し、各対象call前・算術入口・commit前で停止できることを確認すること。その後、この実行計画の確認を経て原版不変の別名生成物からfresh bootし、既知controller手順で固定GM一往復を診断する。旧snapshotが原codeを復元するため、snapshot loadだけではcode同一性の証拠にしない。

予測4caller、選択、当否/RNGはPS1のまま。SFC戦闘全体や通常配布用patchの完成とは扱わない。

## 再現

selfcodeは配置先に依存しない。PHASE65_PRIVATEを許可済みprivate input root、PHASE65_REPOを正規repo rootに明示指定する。private入力はinputs/ps1-original.exeとresource-natural-battle/battle24-start-one-battle/initial.ram。repo入力は既存gm-native-designおよびlive-adapter資料。原EXE/RAM hashを確認してから読む。原bytes/raw listing/private URLを保存用self成果へ含めない。

generate_candidate.pyは--private-root/--repo-rootも使用可。実行はpython -m unittest test_candidate、python audit_candidate.py。-Oでも同じ検査を実施する。入力未指定のinput-backed testsは明示skipし、合格数へ混ぜない。

expanded-profile-gate/は旧広域guard案の経緯。初稿は420B超過、その後cross-base loadの短絡順を修正した最終保守案は2092B/440B超過。診断版への変更は固定入力をobserverへ移した明示的な保証変更であり、同案を単に最適化したと言い換えない。

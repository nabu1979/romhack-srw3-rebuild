# 旧広域profile guard案の容量不合格記録

## 結論

**この旧案は容量gateで不合格。完成配置2092B、許可範囲1652Bに440B超過。**

1652Bは元のlive関数であり空き領域ではない。builder/tailを意味保持で9ブロック再構成し244B回収した後の数値。単なる追加前の基準値ではなく、この圧縮案をguard・SFC計算・元fallback・tailと統合した実寸である。別領域へ逃がさず、実行可能なEXE/媒体patchは生成していない。同関数での全ての最適化が不可能だという証明ではない。

- 元builder1020B → 788B
- 限定runtime guard604B
- 能力由来係数とlive気力を使うSFC算術80B
- 元PS1 core312Bをbyte同一で保持
- 元tail/epilogue320B → 308B
- 合計2092B。self新命令1140B、保持元命令952B。追加state/table/frame/store ownerは0

in-memory配置の2092Bは測定用。範囲外に伸びるアドレスは実配置先ではない。特に隣接helperと重なるためこの案を実媒体へ適用してはならない。正当なpatch差分サイズは未成立(null)、native一戦へ進む条件は未達である。

## 検証の層

生成時/preflight:
- 原EXE SHA、元関数と既存source/dataのpinを確認する
- PS1/SFC source records、weapon mount、既知能力由来係数とsource tableの整合はこの層で保証する。大量のROM/table再検査をruntimeへ追加しない
- 原本/saveは変更しない。原EXEから関数を読み、候補全体をmemory上で構成するだけ。binary出力機能はない

runtime guard:
- 最初にsaved original ra u32(sp+404)==80095284。unknown callerからcaller local/result pointerを先読みしない
- fp/s5/s4で62→7 slot1または7→62 slot2
- saved caller s3 u32(sp+3EC)が方向別8013C110/8013C108に一致した後だけresultを参照
- flagsは方向別3/2に固定。hit/noncritical/通常の既知方向だけ
- half byte sp+3D8==0、actual caller linked byte sp+5D0==FF
- prepared weapon ID u16(s3+2C)==825/784
- 元builderが参照済みのunit/robot/pilot baseから既知rowを参照。unit packed wordでcoords/row/movementを一度に確定し、statusは0000FFFF
- robot ID/variant/機体改造/parts、pilot row/ID/level(L4/L2)を確認。30B robot strideでGM rowがword非整列になるため、GM IDはLHUを使う
- 元builderのdefender tile s1==24、damage factor s7==100、mode low nibble==9。space semantic範囲に限定
- prepared気力は双方100を確認し、そのlive byteを計算に使う
- zero-valued改造/partsはORでまとめる。hash/XORの衝突で複数不一致を相殺させない

observerの一戦受入れ条件:
- 現HP800/900、EN91/80、GM管理弾数8、元HP/EN/ammo writerのみの使用と回数
- 元special/盾等の後段modifierが中立で、result325/357、非致死、表示とpaired result/HP commitが整合すること
- 非中立ならraw/resource commit前に停止・破棄できることを、将来の実行計画で確認する

HP/EN/ammoの現在値を製品guardへ全列挙しない。変化したcurrent値でも算術経路へ入るため、「全未知戦闘をnative guardで保護する完成実装」とは呼ばない。入力adapterはこれらを書かず、後段の唯一のownerも増やさない。observer条件をruntimeが先知りしているという主張もしない。

## 算術とfallback

敵の係数は49400/16830、GMは52200/16435。元能力式のprofile特化であり、最終325/357の定数返しではない。

core = max(0, attack_coefficient * live_Ma - defense_coefficient * live_Md) // 10000

Twとtileが100というprofile条件で丸め順を保持する。最大気力byte255でもattack最大13,311,000、defense最大4,291,650でu32に収まる。減算前のsltuで負を0へ分岐する。tailへs1=core、s2=51EB851Fで合流する。

guardの拒否経路はs0–s7/fp/sp/gp/raと保存slotを変えず、元312B coreへ戻る。このcoreは移動後もbyte同一。guardのvolatile register変更は元coreのread-before-write/live集合に含まれない。新しいflag保存やstack bit借用はない。

## 静的・host検査

- 全EXE307,712 aligned-word direct encoding scan: 外部→entryの既知5JAL、外部→interior0。unknown indirect entry不在やreachabilityの証明ではない
- 元関数413命令のdelay-aware CFG、既知helper列8/9件、元callee保存slotを確認
- 統合候補523命令: branch delay、load delay、MFHI/MFLO後の2命令、helper target順/可能列、元stack store列を確認
- 原coreをbounded自作host interpreterで意味評価。同一入力500ケースで追加guard後fallbackと結果/live register一致。独立Python模型とも一致
- 保存済み一戦の同一入力: 原PS1 core336/326、SFC候補325/357
- 自作SFC core408入力で係数式と一致。気力100以外の直接core検査は算術検査であり、runtime profile範囲の拡張ではない
- unknown caller時はsp+404の1読取だけでfallback。方向違い/不正result pointer/critical/half/linked/profile不一致を拒否
- 追加コードにmemory store0。HP/EN/ammo値を変えたhost入力でもadapterは書かず、元ownerを保持
- 圧縮局所検査と件数はcompaction/validation.json、原境界監査はentry-audit/audit.jsonを参照

これはゲームエミュレータやnative PS1 CPUの実行ではない。原312B coreのhost意味評価は行ったため「原命令の意味評価も0」とは言わない。全ゲーム、fresh boot、実表示、HP/資源commitの実行は0。

opaque helperは通常ABIを保ち、呼出し元return PCを意味判定に用いないという前提。helper本体の追加解析はしていない。圧縮によるhelperの呼出し位置は変わるが、順序と渡す値/元local store列は保つ。

## 次へ進む条件

この案は容量不成立のため採用しなかった。別案を採る条件は、同じ1652B以内の完成1案を再度生成・検証し、全fallback/ABIと上のobserver停止可能性を確認してから、実媒体・native一戦について別途判断する。fresh bootで候補codeを確認し、旧snapshotが原codeを復元する問題を避ける。予測4caller、当否/RNG、選択はPS1のままであり、SFC戦闘全体の完成とは扱わない。

この履歴directoryに保存するのはREADMEと数値・hashのauditだけ。旧generator/model/testsはprivate作業記録に保持する。採用候補のselfcodeと再現手順は上位directory、共用の局所compaction/entry監査はその配下を参照する。原bytes/raw listing/privateURLは含めない。

補足: 初稿420B超過案のcross-base speculative loadを修正し、pilot-row一致等に依存する次pointer/rowのloadをreject delayへ置かない版が440B超過。診断版は上位directoryに別契約で保存する。

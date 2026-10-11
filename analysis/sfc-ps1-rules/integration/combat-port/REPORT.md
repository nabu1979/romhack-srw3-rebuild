# 限定戦闘移植: 共有consumerの監査とSFC damage coreのPS1実行

2026-10-11。PS1のマップ・配置を維持し、SFC戦闘能力値・計算へ範囲を絞った後の、**独立した小fixtureによる検証**。原ROM/EXE、既存save/card/snapshotは入力として変更していない。通常ゲームへ常設patchを適用した成果ではない。

## 結果

**準備済みSFC能力を自作MIPS計算へ渡し、PS1上の命令実行でdamage core650を得て、既存表示と実HP確定まで接続できた。** 実ゲームの自動入力変換、命中式、全SFC戦闘仕様の移植まで成立したという意味ではない。

- 42入力のcore/既存tailが一致。39入力は既存SFC modelの範囲、3入力はPS1表現幅のstress。
- 対応済みrecordから作ったアムロ/ガンダム/ビームライフルL8の人工対称入力はcore650。係数100や現在HP1500は明示したfixture条件で、自然に同じ戦闘が存在するとは扱わない。
- 実際に計算した650が元の結果storeへ渡り、表示HP1500→850の間はraw HP1500を維持。その後、元commit sliceを1回呼んでraw HP850になった。
- +4から表示queueへの転送と消去は**自作routing**。元の自然enqueue全体、元の入力builder、save/loadは今回実行していない。
- 元PS1末尾を残すとcore0→return10、半減650→325、表現stress531267→65000になる。中核式だけの変更に残るPS1仕様を実測した。

[入力対応と境界](dependencies/DEPENDENCIES_ja.md)、[実行・再現](runtime-prototype/README.md)、[独立監査](runtime-review/REPORT.md)。

## 1. 対象データと、移していない部分

SFC pilot3/unit39/weapon56、PS1の名前対応候補181/1/2を固定入力から照合した。SFC L8のrecord +0D/+0E/+0F/+10/+11は47/77/34/73/86。攻撃用340、合成防御240、命中入力277、回避入力320になる。全係数100のcoreはdamage650/hit57。

このうち**今回MIPSへ実装・実行したのはdamageだけ**。hit57は既存SFC modelの値で、PS1上で命中式や当否を移植した値ではない。地形slot、実roster slot、live level、元のbuilder特殊bonusは未接続。能力名は既存の意味ラベルであり、offsetとconsumerの役割を契約とする。

SFC能力を入れたfixtureと、PS1能力のまま式だけ変える診断は別に扱う。後者は異なる入力条件となり、自然戦闘を不用意に撃墜経路へ進め得る。元PS1の自然観測336/326とも同条件ではない。

入力は[生成器](dependencies/build_pair.py)で再生成し、[独立直接抽出](input-review/REVIEW.md)でも照合した。既存bsnesの原SFC core検査を根拠として再利用したが、この650/57の組を新たに原SFC CPUで実行したわけではない。

## 2. 予測・反撃への波及

同じdamage routine8007B598への直接callは5箇所。元の命令とdataflowを限定監査した。

|呼出し|確認した利用|
|---|---|
|8007C694|防御/回避の二択核。第1引数bit7による予測半減が残る|
|8008D5A0|武器・対象ごとのpacked予測recordを生成。反撃武器selectorがdamageを取り出してrankingへ使用|
|80093F04 / 8009402C|反撃policyの致死予測条件|
|8009527C|実際の結果builder。後段に精神/critical/防御等が残る|

したがって同じ場所を常設変更すると、AIのcodeを変えなくても予測値を通じて判断が変わり得る。今回それらの政策をSFCへ置換したり、選択結果を実戦観測したりしていない。古い予測recordも自動的に書き換わるわけではなく、再生成が必要である。

画面予測routine8009B248で直接確認したのは命中routineへのcallで、**数値damage予測UIは未証明**。「共有damage予測」と「画面表示」を混同しない。[67命令gate・11範囲hash・境界](consumer-audit/REPORT.md)。

## 3. サイズと状態所有

自作candidateは208有効bytes＋104 NOP bytes、既存算術範囲8007B994..8007BACCの312bytesに収まる。candidate自体にstore、追加stack、subroutine callはない。元tailが期待するs1=core、s2=51EB851Fを保って再開する。

42回ともcandidate入口→resumeで1032-byte frameと許された7GPR以外の25GPRを保持。HI/LOはclobberする。候補と6原sliceを85箇所でloaded RAM byte比較した。これは全RAM・全実行phase・実機timingの証明ではない。

**追加常駐領域不要という根拠は、この算術candidateだけに限る。** 試験bootstrapは独立fixtureの別領域にあり、元ゲームで空きと認定したものではない。live能力adapter、乱数state、save接続の容量は未見積り。元ゲームにこの312bytesを安全に常設置換できることも、間接入口・overlay・全consumerまで保証したわけではない。

## 4. HP接続で確認したこと

最初の実return650を保存し、その値から結果+2/+4を作った。固定650を結果として注入した観測ではない。

1. +2/+4=650。
2. 自作routingが+4をqueueへ渡して0へ。
3. 元表示sliceの初回は表示HP1338、残量488、raw HP1500。
4. 固定41回呼出後は表示HP850、残量0、raw HP1500。
5. 元の負差分準備とraw commitを一度だけ呼び、raw HP850。+2は650のまま。
6. 追加4表示呼出後も表示/raw850、残量0、隣接guard不変。

独立drain modelでは23有効stepとなるが、今回のruntimeは上記checkpointを観測したもので、23回全てを個別traceしたものではない。合格範囲は非撃墜の1つの**人工HP表示接続**。元commit全体の副作用、自然戦闘のexactly-once、命中/精神/吸収/撃墜は保証しない。

## 5. 再現と失敗履歴

最初のobserverはGPR名zeroを使い、入口で失敗した。このrunはpassに含めない。Redux側のr0/s8へ修正後に42件が完了し、code identity観測を加えた最終runと同一条件の最適化再現が一致した。

公開layoutへの相対path化と明示gate化の後にも、同じ42件を再生成・実行した。fixture、observer設定、観測JSONは元の最終runとbyte一致。manifestは変更された自作sourceのhashだけ更新され、新実行として記録した。繰返しrunを新しいcaseとして数えない。

公開JSONだけの検査:

```sh
python -B verify_saved.py
python -B -m unittest test_saved
```

元入力を持つ再生成・CPU検査は[runtime README](runtime-prototype/README.md)。ゲーム/BIOS/派生EXE/card/snapshot/RAM/fontは公開しない。

## 6. 到達点と次の止めどころ

今回の条件「共有consumerへの波及を絞る」「明示したSFC準備値のdamageをPS1命令で計算する」「既存の結果/表示/HP所有へ限定接続する」は達成した。

残る大きな技術点は、live能力/地形の入力adapterと、元PS1 tail/外側に残るSFCとの差である。関連する資金・改造費・2回行動・使用資格・改造引継ぎ等の方針は未採用のまま。map/配置を変えずに計算を移す方針を維持し、未決仕様を埋めるための全AI・全scenario解析や常設patchへ自動拡大しない。

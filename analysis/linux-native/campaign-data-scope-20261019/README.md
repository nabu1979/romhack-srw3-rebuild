# 全人物・機体・武器と全マップ敵データの対応調査
2026-10-19。対象は残作業一覧③のデータ対応であり、戦闘エンジン全体の工数評価とは分ける。

## 結論
本人の「SFCデータをまとめて抜いてマッピングする」という方針は、共通能力マスターには合理的である。既存のポインタ解決・能力フィールド・成長デコード・限定lookupを再利用できる。全レコードを一件ずつ動的解析する必要がある、という証拠はない。

ただし現在の成果は選択サンプル中心で、全名前辞書・全マウント・全話出現表の一括抽出完了ではない。**全体の対応済み率、未対応数、例外総数は未算定**。資料が未整備で数えられないことと、実際に難しい例外が多数存在することを混同しない。現時点で③を「重すぎる」とも「表をコピーするだけで完成」とも断定できない。

今回、既存資料と自作parserを読んで不足を特定したところで区切った。新しいROM解析、ゲーム実行、build、戦闘実装は行っていない。保存済みJSONの集約のみ実施した。

## 維持する要件と検討中の選択肢
- 全マップの敵機体・敵パイロット・装備武器も対象。SFC能力・成長・適応・射程・消費等、登場時レベル準拠、両軍武器改造除外は現行要件。
- PS1のシナリオ、マップ、配置、出現数、演出を維持する。座標差・個体数差をそれだけでデータ対応の例外と数えない。
- 同じSFC能力元を複数のPS1個体で共有できる。必要なのは能力元と出現時設定の対応で、盤面上の一対一対応とは限らない。
- 本人 message1792404183.653639「3は調査からだね。重すぎるようなら、今回改修の対象を今できている演出の変更と、戦闘スキップに再度見直したっていいんだし」は、縮小を検討可能としたもの。現行SFC要件を削除・取り消す決定ではない。
- 出現時の機体改造段階・特殊補正などは各フィールドの意味と対応根拠を確認する。武器改造は元値を移すのでなく効果を除外する。対応のない値をPS1値・平均値・架空値で埋めない。

## 既存成果から数えられる範囲
基準main: ab11e680c7ca4d6f2e48cad7e8e944e8f8bef8df。

|項目|既存証拠に基づく数|意味と限界|
|---|---:|---|
|PS1能力ポインタ表|機体408、pilot400、武器1331 slots|境界・alias検査済み。使用中の敵種類数ではない|
|上記unique record|408 / 399 / 1330|別名・未使用・全フィールド意味・登場範囲は別|
|SFC unit decoder受付範囲|ID1..0xcf（207）|decoderの範囲。全登場機体の意味的棚卸し完了を表さない|
|SFC初期scenario0の敵配置|16 rows|既存抽出済み。増援・他話を含まない|
|同16rows内のpilot ID / unit ID|6 / 5|能力マスター再利用の単位。名前対応済み件数ではない|
|同16rowsのpilot-unit組|8|個体数16より少ない。座標はキーにしない|
|同16rowsのpilot-unit-level組|10|同一pilot-unitで複数levelを持つ組が2組|
|PS1 selector1のCA/02生成記述|16 rows|公開済み証拠は集約数/hashで、全敵tupleの出力なし。SFC16件との個々の一致は未確定|
|敵側の明示された限定対応|Dra-C / DC兵 / saberの1 tuple|PS1 224/322/825 → SFC135/{161,169}/51。全話への一般化は未完了|
|既存pure lookup全体|2 actor tuples|味方GMの組を含む。敵2件とは数えない|
|全campaign敵出現/unique master/例外|不明|分母と全域crosswalkがまだない。0件とはしない|

集約方法: 保存済み sfc/first-scenario/evidence.json の deployment.enemy_rows を読み、row数とdistinct(pilot_id)、distinct(unit_id)、distinct(pilot_id,unit_id)、distinct(pilot_id,unit_id,level_raw)を計数。ROMの再読取りは0。座標、AI、flagsは個体設定の別項目であり、この集約に混ぜていない。これは保存資料の算術集約で、新規の原CPU検証ではない。

## 機械化できる部分と未完成部分
1. **能力マスターの取り出し**: SFC unit/pilotのpointer・主要能力・5能力群×8成長パターン、武器power/命中/適応、PS1の自己相対table走査は既存。名前やmount対応を得た後のSFC値選択は scene1-source-adapter で実装例がある。すべてのフィールドを全レコードへ対応済みとはしない。
2. **名前候補の突合**: 両版の名前resolverはあるが、現デコーダは選択glyphのみの疎な辞書。未解釈control/文字で停止する。全名前codecを補うか、未読名を隔離した候補一覧が必要。未知文字を推測で補完しない。
3. **搭載武器の突合**: 名称だけでなく機体→mount関係を併用する。Gundam実搭載3武器の対応は既存。可変長・条件付きmount全域は未完了。同名だから全weapon IDを同一視しない。
4. **出現時の設定**: SFC初期敵は8byte recordからpilot/unit/level等を読む形式が既知。現在のparserはindex0固定、32敵上限、条件付きrecordを拒否、中立listが空との前提を持つ。このまま全話loopへ変更するだけでは検証済みにならない。
5. **PS1側の出現候補**: CA/02の12byte生成record、CA/01の既存roster配置、C7登録consumer等の知見がある。全scenarioの命令境界付き抽出・増援の列挙は未完成。任意byte検索は実命令の証拠にしない。ただし全ゲームの完全CFGや全戦闘実行を共通マスター対応の必須条件にはしない。
6. **現在のUI入力との整合**: 過去の原版scenario資料と現UI scenarioはhashが異なる。最新UIのscene1/9 event11資料は局所契約で、全敵配置表の同一性証明ではない。既存旧資料を全UI出現表へ無確認で適用しない。

## 既に具体例のある曖昧さ
以下は重複し得る例で、全体の例外件数ではない。
- 同一表示名の複数PS1 pilot key: Amuro151/181/10。第1話181への対応は既得。他keyを未使用と決めつけず、人物名と使用文脈で分類する。
- 同じSFC能力レコードを参照するalias: DC兵161/169の1組。能力共有は可能だが、イベント/人物keyの統合とは別。
- 同名weaponの複数ID: 既存報告のsaber51/52/53/54/55/107、rifle56/262。実mount関係で絞る。これらを全部「未解決6件」等と数えない。
- 形態・進行条件: Mazinger36/37の1組。初期36は確定、任意phaseへの拡張は未確認。
- 同一pilot-unitの出現level差: 第1話保存済み16row中2組。これは異常ではなく、個体別設定のキーが必要という証拠。
- PS1固有でSFC対応のない対象の件数、条件付きmount件数、増援種類数は未集計。存在と件数を推定で追加しない。

## 件数を確定するために不足する情報
最小の次段階は「実装前のデータ台帳」であり、戦闘エンジン再開ではない。
- 両版の名前・master ID・実mountの抽出成功範囲と未解釈field一覧。
- SFC scenario配置tableの範囲と可変/条件付き形式、増援を含む出現源一覧。
- 現UI PS1の対応する生成/登録命令の範囲、scenario対応。場面番号が同じだとは仮定しない。
- 各候補について一意対応／複数候補／対応なし／未抽出を分離した件数。共通masterと登場level等の個体設定は別集計。
- 座標・個体数の差だけなら保留理由にしない。同じ名前・機体でも複数level/形態候補が残る時にだけ個体文脈を追加確認する。

まず共通マスターの抽出率と候補重複率を測れば、単純なETL部分の規模が見える。全話出現設定は別集計にする。未知形式が多くなり追加のschema解析へ広がる場合、その時点で未抽出件数と必要な形式だけを報告し、無期限の全script解析へ拡張しない。

## 今回の判断
共通データの一括抽出・対応付けを先に行う考え方を支持する。runtime、UI、AI、セーブ接続の残工数を③のデータ対応の難しさとして混ぜた以前の説明は広すぎた。一方、既存資料だけでは全体の自動対応割合を示せないため、③が軽い/重いという最終判定はまだできない。

現在の調査で、何を数えれば判断できるかと、既存parserのどこが全域対応を妨げているかは特定できた。本人 message1792404297.302049 により、今回ここで調査を区切る。次は既存UI統合版の□スキップを最低限完成させ、その後に③のデータ対応・例外調査へ戻り、残りの採否を本人が判断する。SFC run005の通常復帰修正は保留する。期限・必要利用量の見積りは出していない。

## 出典
- requirements/LINUX_NATIVE_PORT.md（現行ゲーム仕様、追加確定）
- analysis/sfc-ps1-rules/ps1/REPORT.md（table slotsとconsumer）
- analysis/sfc-ps1-rules/sfc/sfc_rules.py（既存field/growth decoder）
- analysis/sfc-ps1-rules/sfc/name-mapping/name_evidence.py
- analysis/sfc-ps1-rules/ps1/name-mapping/scripts/inspect_names.py
- analysis/sfc-ps1-rules/sfc/first-scenario/REPORT_ja.md、inspect_first_scenario.py、evidence.json
- analysis/sfc-ps1-rules/ps1/first-scenario/REPORT.md
- analysis/sfc-ps1-rules/integration/first-scenario/comparison.json（旧方針のsource_authorityは現行要件に優先しない）
- analysis/linux-native/campaign-mapping-review/README.md
- analysis/linux-native/scene1-source-adapter/README.md
- analysis/linux-native/sfc-scenario1-event11-source/README.md
- analysis/linux-native/sfc-scenario9-event11-source/README.md

原ROM、全抽出table、script、ゲームアセット、セーブ本体は本調査に追加していない。既存の実装・要件・検証資料を変更していない。

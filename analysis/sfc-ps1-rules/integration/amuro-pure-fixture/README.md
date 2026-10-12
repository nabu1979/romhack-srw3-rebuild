# アムロL8の独立純計算fixture

2026-10-12。保存済み自作modelと[入力資料](../amuro-input/README.md)だけを用い、準備値→core→通常最終補正をhost上で固定した。**新しい原コード/ROM/RAM解析、CPU/emulator実行、ゲーム起動はない。** 原ゲームから独立して実行できる計算fixtureであり、既存modelとは別に原仕様を再発見したoracleではない。

## 結果と件数

- 新規自作テスト23件を通常Python/最適化Pythonの双方で確認。
- 保存済みcore18ケース、最終部77ケースと再照合。後者の内数としてcritical選択10件・L8接続4件も照合した。以前の実CPU観測を増やした件数ではない。
- 準備値は攻撃340、武器550、防御240、命中側277、回避320。coreはdamage650 / hit57。
- 命中を解決済み入力として与える4条件は、通常650、防御325、熱血1300、防御＋熱血650。保存済みの段階値・結果flagsとも一致した。
- 現在HPの書換え、PRNG本体の実行、PS1の表示/状態更新への接続はしない。

[集約結果](results.json)、[今回の検査記録](validation.json)。`check_saved.py` は出典hashと保存数値を読むだけで、原入力を読むextractorをimportしない。

## 入力境界

`fixture.py` は既得のアムロ3／ガンダム39／ライフル56、表示L8の対称人工sampleだけを受け付ける。成長後5値47/77/34/73/86と直感200は保存入力であり、今回growthを再生成していない。装甲raw12×10、能力ごとの限界capを使って既存の準備値へ組み立て直す。

この保存例では現在HPも1500と明示仮定する。現在HPが常に最大HPに等しいという仕様ではない。機体改造0・パーツ加算0・気力100・地形/サイズ/tile係数100はfixtureの条件。実際の機体適応やmapを表すものではない。別level・武器・未確認値・非中立係数は明示的に拒否する。これは限定fixtureの入力制限であり、原ゲームの操作可能範囲ではない。

当否と自然criticalは外から与える解決済みbool。core命中57だけから当否を決めない。熱血はcriticalと同じ倍化枝を一度だけ選び、熱血がある場合は外から渡した自然critical値で追加倍化しない。実際にcritical抽選を飛ばす順序は、保存済みの独立した `critical_outcome` 契約とも照合するが、PRNG状態・抽選列を作ったわけではない。

`pure_model.py` の5関数は以前の自作modelとAST同一。その他のextractor・原命令interpreter・工具は読み込まない。coreの旧host整数検査がboolをintとして受け入れる性質も変更していない。新規named fixtureの数値入口は厳密intに制限する。このhost入力検査をゲームの仕様変更とは扱わない。

## 丸めと、勝手に直さない挙動

1. 武器威力×武器係数を100で割って切捨て、その値にpilot攻撃を加える。
2. 攻防の係数/気力を反映し、差が負なら0、10000で切捨て。続くtile倍率でも別に切捨てる。
3. core命中は差を0以上にしてからsize、tileの順に各々切捨て、最後に255cap。100capへ変えない。
4. 最終damageは防御のfloor半分が先。missなら0で終了。命中critical/熱血は同じ一度だけの倍化と9999cap。その後0→1、現在HPcap。

固定した代表境界:

|入力|保存仕様に沿う結果|
|---|---|
|core3、防御＋critical|2。倍化後半分の3にはしない|
|core1、防御＋critical|1。0→1は命中経路のみ|
|core4999 / 5000、critical|9998 / 9999|
|core10200、非critical / critical|10200 / 9999。上限を全経路へ広げない|
|core650、HP649 / 650 / 651|649 / 650 / 650、撃墜flagはtrue / true / false|
|HP0、命中 / miss|damageは双方0だが撃墜flagはtrue / false|
|core武器適応0、既得pilot項180|core damage180。武器使用可能性の判定とは別|
|critical raw word256、反応同値|下位byte0でcritical。mod100の56へ置換しない|
|critical threshold256 / 熱血|critical抽選0回という既得契約|

u16 carry用の32768等は人工境界flagを明示した場合だけ受け付ける。通常coreの確認済みdomainは最大10200で、人工値を自然プレイ可能としない。SFC結果flagsも、そのままPS1へ格納してよいという対応表ではない。

## 再現

このdirectoryで:

```sh
python -B check_saved.py
python -B -m unittest -v test_fixture
python -B -O -m unittest -v test_fixture
```

Python標準libraryのみ。`source-pins.json` は基準commit `8545decaa7bb55b86535f5b71cddab36e393ed57` の7出典とhashを固定する。算術関数の出典一致と、過去の数値結果への一致を別に検査する。私有の原ゲームファイルや外部toolの指定は受け付けない。

初回のhost照合は、保存caseで省略された `critical` keyを必須扱いして停止した。既存 `ordinary_final` の既定値falseに合わせた読取を採用し、全77件の保存stage/actual結果が一致することを再確認した。ゲームの規則を補完したものではない。

## 自然接続へ残る依存

- アムロ/ガンダムのlive slot、実level・機体改造・気力・選択武器・状態。別2武器も威力だけ差し替えて代用しない。
- 実地形/移動mode、pilot＋機体/武器の適応、tile補正、分類/資格、特殊能力。100係数から実地形へ自動一般化しない。
- 当否/criticalを生成する乱数の所有・順序・保存、全flags、予測/反撃/AIの共有入力。
- 消費、報酬、唯一のHP確定、表示・event、変更fieldのsave/load。今回の計算結果はどこへも書き込まない。
- 初期level/機体改造段階、機体改造項目/費用/引継ぎ等は未選択。武器改造全除外は確定済みで、購入/表示を含む実装は別途未完了。

この単位は既得入力・丸め・最終補正のhost契約を固定したところで完了とする。自然能力adapter、常設配置、TIM解析や依存native skipの再開を成立扱いしない。

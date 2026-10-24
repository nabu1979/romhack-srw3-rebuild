# v12 — 非実行反撃action別の正・非致死数字表示

v11の共通元計算receipt consumerをFB/FDへ拡張。FCと同じflagsと推測せず、counter actionごとにprimaryの許可集合を区別する。

| counter action | primary positive hit flags | 境界 |
|---|---|---|
|FB|02/03/06/07|10系の原特殊分岐は除外|
|FC|22/23/26/27|v11の防御集合を保持|
|FD|32/33/36/37|今回通常UIの「回避」でFD選択を実確認|

全てcounter flags/damage=0、primary有効ordinary slot、正・非致死damage、元publicationとrecipient/owner/alias不変を要求。FB/FC/FDは原94928..9493Cが攻撃計算を省き、94700/9470Cがdamage/scratchを初期化。945C4/945CCはFC20分類、945D8/E0はFD30分類。FBの10分岐は勝手に通常扱いしない。原計算/HP/RNGを書換えない。

38 focused O2 checks pass。実ゲームのFD代表は元計算がmissとなり、この版では期待どおり元アニメfallback→commit→MAP操作・exit0。positive表示の実成功には数えない。同結果が出るまで再試行せず、その取得済みmissを次の表示mask工程へ引き継ぐ。missと命中0は別であり、0数字やhit effectを捏造しない。

- [集約結果](RUNTIME_SUMMARY.json) / [build](BUILD_SUMMARY.json)
- [前版の共通guardと復元手順](../numeric-guard-v11/README.md)
- [カテゴリ計画](../COMPLETION_PLAN.md)

内部binaryのみ。Binding/Machine/source/slotはv10の証明を不変更で再利用、bridge1TUをv11基準で隔離再build。旧候補と元save保持。ソースだけでは元媒体・private生成物を復元できない。

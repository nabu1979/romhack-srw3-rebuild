# 戦闘skipの残カテゴリと終了判定

2026-10-24。本人指定：検証のための検証にせず、最低限の確認で完成を目指す。検証件数を完成率としない。v9までの有限ケースは基盤の証拠であり、個体を列挙し続けて全対応と呼ばない。完了日は未確定。

## 共通契約と現在地

戦闘を計算してjoin/commitする権限と、結果をMAPに描く能力を分離する。元計算code認証・同owner/epoch/token/計算receipt、participants/actions/resultの不変snapshot、両sideが実行された証明、recipient mapping、正のprecommit HP、valid bounds/presence/非aliasを共通proofにする。表示leaseを退役・復元してから元commitを一度だけ通す。未知categoryは元routeで安全に完走するが、これはskip実装済みとは数えない。

通常の正の非致死pairで数字/HPだけを描く場合、特定unit/weapon/slot列挙は段階導入制約でありrendererの本質的条件ではない。v9の有限resolverは保持しつつ、v10以降は原producer/両side計算/結果receiptを根拠に一般numeric descriptorを使う。武器effect全体の意味を勝手に推定しない。

具体的な入口は既存Machine publicationである。原89/04の結果初期化・各side計算経路・recipient publicationをsourceで追い、計算済みreceiptをBindingからowner/epoch/root/token/計算回数付きでread-only公開する。slotはsentinel除外だけでは足りず、元tableの境界・unit record・slot<count・有効entry解決を一般的に証明する。特定weapon ID/hashは要求しない。原計算された両sideの証明が得られるまでは一般化を実装済みとしない。

v10–17で通常numeric、action別の非反撃、miss、命中0、致死・撤退を同じ元計算receiptへ接続した。代表結果と原commit・操作継続は各版READMEに記録する。個別weapon許可表を増やす方式には戻さない。

変更したconsumerの代表と重要境界を必要最低限確認する。旧結果／別token・epoch／計算未完了／結果改変は拒否し、変更に影響しない旧試験は再利用する。カテゴリ状態は「表示省略対応」「元route fallbackのみ」「未検証」を区別する。

## 残カテゴリ

|カテゴリ|残る共通契約|代表・境界の終了条件|
|---|---|---|
|正の攻撃＋反撃（v10共通化・代表確認済み）|原両side receipt→numeric descriptor、slot個体依存除去を実装|両positive非致死、別source/slot、critical数値の既知分類、資源/元結果/次操作一致|
|zero（v14共通実装）|primary/counter/both/guardのhit-zero分類、root所有/順序を実装|counter-zero代表実確認、両zeroは有限sound proof/host確認。全sound slot使用中は保守的fallback|
|miss/evade（v13）|hitなしとzero hitを分離、元miss表示の最小部品|missとzeroが混ざらず当否/資源/反撃実行/復帰を保持。長い探索でなくsource contractを先に確定|
|guard/critical|v11で正・非致死22/23/26/27を共通receiptへ実装|23代表runtime、4集合host確認。zero/lethalは別契約|
|lethal/撤退（v15–17共通実装）|sealed callback receiptとnumeric結果、primary致死のcounter impact抑止を分離|単側/反撃/primary致死の代表・原commit/資源/操作確認済み。未知callback形状は未対応|
|反撃なし（v12以降）|FB/FC/FDと原side計算スキップを別証明|action別flags分類を実装、guard/撤退等の代表確認。UI名だけから効果を推定しない|
|special/link/substitute|v18の半減正値は通常対照済み。v19は取消80/100と半減zero/致死をsource/hostで接続。残る分類とrecipient/資源所有は別契約|v19新組合せはruntime未観測、既存致死回帰のみ。v20直接linkの正非致死はsource/host実装、実link未観測。v21 helper bit4分岐は同recipient条件＋非回復weapon guardでsource/host実装。v22でcalc/commit別recipientの正非致死をsource/host/buildまで接続、実入力未取得。v23 bit40正非致死はsource/host/buildまで接続。v24 no-link回復は符号付き元rootでsource/host実装・通常ABI実回帰、実回復未取得。v25でlinked miss/zeroを原feedback位置とfinal HP recipientに分離しsource/host/buildまで追加。実link未取得、linked致死/回復等はfallback|
|mission後続|外部script入口/範囲/CFGとdynamic continuation|未知missionを認証済みと呼ばず、元commit/outerexit/再受付が合法に閉じる一般証明|

## 最低完成とproject全体の違い

最低目標は□単押しで対象戦闘の長いアニメを省略し、原結果・消費・報酬を変えずMAPへ戻って次戦/保存を続けられること。表示を隠した待機や未対応時の元長アニメfallbackを全対応とはしない。カテゴリを閉じた後に連続phase/保存cold load/ARM最新統合の回帰を行う。物理端末未確認は別に記し、本人検証待ちで停止しない。音は本人指定で後回し。

全projectのSFC能力・計算式・成長・射程/消費/行動制約・精神特殊・武器改造全除外等は取消していない。現順序はskip最低完成→全人物/機体/武器と全MAP敵の対応/例外調査→残るSFC移植範囲を本人判断。今その全実装を再開したとはしない。PS1固有要素の対応判断と未調査処理が残り、全体の日数見積はまだ根拠不足。

## 検証量の運用

残機能の実装→必要最低限の代表/重要境界確認→保存→次工程を基本とする。同一試験の全mode反復、既に確認した条件の細分化、毎段階の独立監査を完了条件にしない。新しいメモリ所有/計算/保存の危険や実失敗が出た場合に限り、その原因へ絞って追加確認する。原結果の正しさ、操作継続、元save/入力保全は省略しない。

## v17後の優先工程

v17でprimary致死によるcounter HP-impact抑止を元commit源と実○対照へ合わせた。counter結果/資源処理全体を省略するのではなく、虚偽のcounter数字/HP変化だけを出さない。代表実行はHP0表示・復元・元commit・MAP方向操作まで確認した。

v17はx86の[連続・保存/cold回帰](post-v17-regression/README.md)と[ARM代表・保存確認](post-v17-arm-regression/README.md)まで閉じ、本人指示の対応範囲付き固定成果をprivate Driveに保存・全byte読戻し済み。途中からreloadなし2戦→次player MAP→中断保存→別process通常Continue→操作を確認し、撤退機ammo再構成などのraw差を保持した。全戦闘／全project完成という意味ではない。

現在は固定版を保ったままx86の残機能を実装する。機能確定後にARM更新をまとめ、途中候補ごとのARM再buildや本人向け試用生成物は作らない。本人の検証を前提に停止しない。

v25保存後は要件正本の③全人物・機体・武器と全MAP敵の対応/例外棚卸しへ移る。固定v17と追加候補v25の対応範囲を保ち、未実観測・linked致死/回復等のfallbackを全skip完了へ言い換えない。一方、全campaign／全CFG／全端末の事前証明を新たな完成条件にはしない。未対応の元長アニメfallbackは、表示省略完了とは数えない。

## ③棚卸しへの工程境界

本人1792404297.302049の順序は、skipを最低限の成果点として、その後に全データ対応・例外調査を行い、残るSFC仕様移植か範囲見直しかを本人が判断するもの。固定v17のARM/連続/保存成果を保持したうえで、追加候補v25までを保存し③へ移行する。全特殊/全campaign/全CFG事前証明は③開始条件に追加しない。

調査は既存parserと入力の可用性を確認し、共通master/mountと全MAP出現設定を別に測る。原入力・全抽出tableは私的環境内、repoは自作parser・集約・未解決条件のみ。SFC計算式/成長/武器改造除外の大実装は本人の次の判断前に行わない。要件自体は取消していない。

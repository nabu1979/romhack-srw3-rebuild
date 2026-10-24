# 戦闘skipの残カテゴリと終了判定

2026-10-24。本人指定：検証のための検証にせず、最低限の確認で完成を目指す。検証件数を完成率としない。v9までの有限ケースは基盤の証拠であり、個体を列挙し続けて全対応と呼ばない。完了日は未確定。

## 共通契約と現在地

戦闘を計算してjoin/commitする権限と、結果をMAPに描く能力を分離する。元計算code認証・同owner/epoch/token/計算receipt、participants/actions/resultの不変snapshot、両sideが実行された証明、recipient mapping、正のprecommit HP、valid bounds/presence/非aliasを共通proofにする。表示leaseを退役・復元してから元commitを一度だけ通す。未知categoryは元routeで安全に完走するが、これはskip実装済みとは数えない。

通常の正の非致死pairで数字/HPだけを描く場合、特定unit/weapon/slot列挙は段階導入制約でありrendererの本質的条件ではない。v9の有限resolverは保持しつつ、v10以降は原producer/両side計算/結果receiptを根拠に一般numeric descriptorを使う。武器effect全体の意味を勝手に推定しない。

具体的な入口は既存Machine publicationである。原89/04の結果初期化・各side計算経路・recipient publicationをsourceで追い、計算済みreceiptをBindingからowner/epoch/root/token/計算回数付きでread-only公開する。slotはsentinel除外だけでは足りず、元tableの境界・unit record・slot<count・有効entry解決を一般的に証明する。特定weapon ID/hashは要求しない。原計算された両sideの証明が得られるまでは一般化を実装済みとしない。

v10では共通publication receiptと通常positive pair consumerを実装し、個別weapon許可表外の代表slotで表示・commit・MAP操作を確認した。通常○と元criticalが分かれた試行は比較不成立として保持し、全caseの無条件同等とはしない。

v11では同じreceiptを正・非致死guardへ共通化し、数字/HP・復元・元commit・MAP操作を代表確認。v12はFB/FDの正非致死をaction別分類で実装。v13はmissだけを表示maskから外し、実miss-onlyを元commit/MAPまで確認。zero/lethalは別の原分類として次に閉じる。

通常pair工程の判定基準：固定actor/unit/weapon/ordinary slotへの依存を新通常positive pair契約から除き、両side正・非致死・認証済みflags集合、原計算実行とrecipient対応をsource/host/実例で証明する。異なるsource/slotを含む既存代表入力で通常対照・数字/HP・復元・commit・次操作を検証し、未知flags/zero/lethal/guard等が混入しない境界試験を通す。旧zero/guard/lethal/fallback次□の既存証拠と影響範囲を確認し、変更が及ぶものだけ必要な回帰を行う。共通receiptの旧/別token・epoch・計算未完了・結果改変拒否、flags分類とaction/HP/aliasの重要境界を確認する。既存証拠を再利用し、同じconsumerの代表正例と変更で壊れやすい境界を必要最低限だけ検証する。カテゴリ状態は「表示省略対応」「元route fallbackのみ」「未検証」を分ける。

## 残カテゴリ

|カテゴリ|残る共通契約|代表・境界の終了条件|
|---|---|---|
|正の攻撃＋反撃（v10共通化・代表確認済み）|原両side receipt→numeric descriptor、slot個体依存除去を実装|両positive非致死、別source/slot、critical数値の既知分類、資源/元結果/次操作一致|
|zero（v14共通実装）|primary/counter/both/guardのhit-zero分類、root所有/順序を実装|counter-zero代表実確認、両zeroは有限sound proof/host確認。全sound slot使用中は保守的fallback|
|miss/evade（v13）|hitなしとzero hitを分離、元miss表示の最小部品|missとzeroが混ざらず当否/資源/反撃実行/復帰を保持。長い探索でなくsource contractを先に確定|
|guard/critical|v11で正・非致死22/23/26/27を共通receiptへ実装|23代表runtime、4集合host確認。zero/lethalは別契約|
|lethal/撤退（v15–17共通実装）|sealed callback receiptとnumeric結果、primary致死のcounter impact抑止を分離|単側/反撃/primary致死の代表・原commit/資源/操作確認済み。未知callback形状は未対応|
|反撃なし（v12以降）|FB/FC/FDと原side計算スキップを別証明|action別flags分類を実装、guard/撤退等の代表確認。UI名だけから効果を推定しない|
|special/link/substitute|v18の半減正値は通常対照済み。v19は取消80/100と半減zero/致死をsource/hostで接続。残る分類とrecipient/資源所有は別契約|v19新組合せはruntime未観測、既存致死回帰のみ。v20直接linkの正非致死はsource/host実装、実link未観測。v21 helper bit4分岐は同recipient条件＋非回復weapon guardでsource/host実装。calc/commit別recipient等は未対応|
|mission後続|外部script入口/範囲/CFGとdynamic continuation|未知missionを認証済みと呼ばず、元commit/outerexit/再受付が合法に閉じる一般証明|

## 最低完成とproject全体の違い

最低目標は□単押しで対象戦闘の長いアニメを省略し、原結果・消費・報酬を変えずMAPへ戻って次戦/保存を続けられること。表示を隠した待機や未対応時の元長アニメfallbackを全対応とはしない。カテゴリを閉じた後に連続phase/保存cold load/ARM最新統合の回帰を行う。物理端末未確認は別に記し、本人検証待ちで停止しない。音は本人指定で後回し。

全projectのSFC能力・計算式・成長・射程/消費/行動制約・精神特殊・武器改造全除外等は取消していない。現順序はskip最低完成→全人物/機体/武器と全MAP敵の対応/例外調査→残るSFC移植範囲を本人判断。今その全実装を再開したとはしない。PS1固有要素の対応判断と未調査処理が残り、全体の日数見積はまだ根拠不足。

## 検証量の運用

残機能の実装→必要最低限の代表/重要境界確認→保存→次工程を基本とする。同一試験の全mode反復、既に確認した条件の細分化、毎段階の独立監査を完了条件にしない。新しいメモリ所有/計算/保存の危険や実失敗が出た場合に限り、その原因へ絞って追加確認する。原結果の正しさ、操作継続、元save/入力保全は省略しない。

現時点のmiss-onlyは実省略済み、片missのrecipient保持はfocused host確認。元fallbackで完走したv12をv12のpositive表示成功とは数えない。v14で共通zero分類と既存hit-effect/SE所有を接続し、counter-zero代表の原計算・復元・MAP継続を確認した。全音slot使用中等は保守的fallbackで、可聴音確認は延期。v15で固定caller列挙ではない元callback receiptと単側致死表示を接続し、代表撤退台詞・HP0表示・復元・原commit・MAP操作を確認した。v16で反撃側致死を共通consumerへ接続し、元○対照の同結果・資源・MAP復帰を確認。次はprimary致死でcounteraction/計算damageが残っても原commitが反撃を抑止する実行maskを閉じ、その後に特殊recipientの必要範囲と最終継続/保存/ARM統合を閉じる。固定B9 siteではなく実呼出spanのsealed leaseを検証するが、全mission CFG認証を達成したとはしない。

## v17後の優先工程

v17でprimary致死によるcounter HP-impact抑止を元commit源と実○対照へ合わせた。counter結果/資源処理全体を省略するのではなく、虚偽のcounter数字/HP変化だけを出さない。代表実行はHP0表示・復元・元commit・MAP方向操作まで確認した。

次は最新ARM統合→代表連続戦闘/次操作→ゲーム内中断保存とcold Continue。特殊/linkや未知後続は確認済みとしないが、全campaign/全CFG証明を最低完成条件として際限なく追加しない。元結果とMAP表示を保持する方針であり、未知recipientを無表示skipへ勝手に変更する案は不採用。内部検証で実際の阻害が出たものだけ具体的に修正し、必要最低限を閉じる。物理ARM未検証と本人向け生成物の保留は別に明記する。

最新v17のx86回帰は[連続・保存/cold回帰](post-v17-regression/README.md)で閉じた。1回の初期load以後reloadなし2戦→撤退後次□→次player MAP/メニュー→新規私的カード中断保存、別processの通常Continue→方向/メニュー/取消を確認。意味的永続値は一致し、元保存仕様に整合する撤退機ammo差1件をraw=falseのまま保持。工具再取得は本人承認済み。2026-10-24の最新指示に従い、現在の対応範囲付きv17を同一sourceのARM build・最少回帰後に版固定成果として保存し、その後に残機能実装へ戻る。これは全戦闘/全project完成を意味しない。未対応recipient/特殊分類を消さず、本人の試験を待たない。

固定v17のARM回帰も[ARM代表・保存確認](post-v17-arm-regression/README.md)で完了。2戦→次player MAP→中断保存→別process通常Continue→操作まで、元資源/意味的永続値と復元を確認した。版固定保存後は残recipient/特殊分類の実装へ戻る。

# v10 — 元計算receiptに基づく通常pair

通常positive pairの共通実装と代表実ゲーム経路を確認済み。全戦闘完成ではない。v9以前を保持する。

## 変更の目的

特定actor/unit/weapon/slotの許可表を増やすのでなく、元89/04が実行し確定したpublicationを同tokenで読取り、通常の正・非致死2hitを数字/HPに描く。元計算・branch・commit・callbackの遷移は変更しない。

Machineの既存publication/計算occurrenceから読取専用receiptを公開する。Bindingは既存source proof、input owner、epoch/root/token、現在のresult16byte一致を照合する。新たな元結果を作らず、未計算・原animation route・cancel/commit後には無効。表示consumerはreceipt、selected actor/raw行、resultとrecipient HPを保持し、entry/tick/復元まで一致を検証する。

表示分類はflags2/3/6/7のみ（hit＋任意bit0/critical）、両側0<damage<recipientHP。ordinary actionはsentinel除外だけでなくunit→slot<count→weapon entryの有効な解決を要求する。特定weapon IDやrecord hashは不要。元結果に合わせたcriticalを数値として表示し、追加bannerは作らない。zero/miss/guard/lethal/specialはこの分類に含めない。旧分類・zero/致死防御の経路は保持する。

actor/raw表とmaster tableの配置は固定入力版の範囲を保持し、全版の万能resolverではない。entry0 offset660/14CCとtable-index上限408/1331を固定版の保守的構造前提として検査し、一般的ファイル仕様や全record数を解析済みと主張しない。code開始54830は読取の保守上限であり全域をweapon領域と認定するものではない。record pointer/slot count/encoded値の変化は表示中に拒否する。

## 必要最小限の確認

既存回帰を無条件全modeで繰り返さない。新receiptの未計算/owner/source/改変/commit後境界、通常分類の代表と危険な入力境界をfocused O2で確認。元入力・旧binaryを保持して代表実ゲームの数字/HP、復元、元commit、MAP操作を確認する。新たな実失敗が生じた場合だけ原因に絞って追加する。

全mission/全campaign、全RAM/RNG不変、実機・音、全skip完成をこの1工程で保証しない。

## 共通化の根拠（固定版の元source）

89/04 (`8009426C`) の `94298..AC` はresult pointerをside0=`8013C110`、side1=`8013C108`へ置く。各side loop内の `946F8..9470C` がdamage+2と表示scratch+4をゼロ初期化する。`943C8..D8` はsideとopponent=1-side、`94944..6C` はopponent actor/rawを解決し、`949D8..949F8` は対応resultを元計算 `8009510C` へ渡す。`94A00..08` が2側を処理する。したがって完了receiptの両正damageを前戦の残り値と同一視しない根拠がある。flags全wordをゼロ初期化するとは主張しない。`94928..40` のFB/FC/FD除外だけでordinary武器が有効とはせず、consumer側のslot解決も必要とする。

元Machineが認証する計算dispatch/returnとpublication不変性を再利用したので、特定武器のhashを「計算が本物である」証明の代用品にする必要がなくなった。元計算そのものをホストで再実装したわけではない。

## 結果

[host](HOST_TEST_SUMMARY.json)は新receiptとconsumerのfocused O2・bridge所有境界だけを確認。[build](BUILD_SUMMARY.json)は全候補headerを統一して4TUを構築し、その後実不具合修正のbridgeのみ更新。旧693対象hashを保持した。

[runtime](RUNTIME_SUMMARY.json)では有限武器許可表に無かった反撃slotを通常UIで選び、元計算の両側critical数字とHPゲージ→pool/metadata復元→元commit1→MAP方向操作を確認。同一binaryの通常○は非criticalとなったため同outcome対照ではなく、両runそれぞれの元damageと最終HP対応を確認し、EN/弾数/気力/撃墜数・金/EXP等の一致を区別して記録した。後選択で合う試行を探す反復は行っていない。raw actors/result_recordsはfalseを保持。一般的RNG/timing不変は未証明。

初回prototypeは別D0 predicateでprofileを再初期化し数字が出なかった（元結果/commit/MAPは保持）。captureを所有中の計算testだけに限定する修正で再現経路を解消した。これは検査を緩めたのでなくcontext lifetimeの誤りの修正。旧zero/guard/lethal本文は保持、全経路を改めて実行したとはしない。

次は共通receiptからguard/反撃なしの分類と表示へ進め、zero/miss/致死/特殊を混ぜず[完了計画](../COMPLETION_PLAN.md)の残機能を閉じる。

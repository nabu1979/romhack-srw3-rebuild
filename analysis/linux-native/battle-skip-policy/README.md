# Linux側・一戦闘skip要求の独立policy

2026-10-18。新しく作成したC11の純粋なhost state machine。ゲームへは未接続で、アニメーションを省略する実装そのものではない。旧Redux observerや停止したnative媒体試験は実行していない。

## 契約
- session epoch / battle occurrence / final-confirmation prompt occurrenceを全て非zeroで明示する。activeなcontextをbeginで上書きできない。
- eligibleな同一promptで□のreleaseを見て初めてarmする。raw/mappedともfreshな□単独、identity mapping、synthetic=0のとき1要求だけ受ける。
- 対象context/identity/eligibilityの変化、cancel、reset、savestate restoreではresetする。restore時にはepochも更新すること。
- 通常の確認・戦闘setupが完了した後、同じtokenでconsumeする。consumeは1回だけ。戦闘終了時にもresetする。
- 入力wordはactive-high。runtimeのactive-low PS1 padとは異なるので、接続時に明示変換が必要。
- RAM/レジスタ、乱数、時間、HP/EN/弾数、結果確定、保存にアクセスしない。要求を受けただけでそれらの処理を飛ばしてはならない。

## 未接続のgate
promptの意味・occurrenceを実runtimeから一意に取る方法、原確認routeの維持、通常計算/結果/cleanupと表示だけの分離、player側/反撃側/特殊戦闘のhook、同時入力・remap・reset/restoreの実接続は未完成。呼出側が不正tokenを供給しないことはこのmoduleだけでは証明できない。既存の代表反撃host試作を全場面へ一般化しない。

## 検証
既存GCC14.2で -std=c11 -Wall -Wextra -Werror のO0/O2、UBSan、ASan+UBSanで各393273 checks PASS（57基本checks＋16bit入力word全65536通り×2種類の全数検査）。ASanのLeakSanitizerはこの実行環境でptrace制約エラーとなったため、ASAN_OPTIONS=detect_leaks=0で再試験した。moduleは動的allocationを使わないが、リーク検査成功とは記録しない。

全数検査はraw=mappedの全wordと、raw=□固定時の全mapped wordについて、□単独だけが受理されることを確認する。UBSan単独は基本57 checksで確認した。

試験はentryからの保持、fresh単独、連続consume拒否、同時方向、synthetic、wrong battle、epoch/prompt/eligibility/mapping変更、reset、NULLを含む。ゲーム結果同値・skip成功・ARM実機の証拠ではない。

再現: gcc -std=c11 -Wall -Wextra -Werror -O2 skip_request.c test_skip_request.c -o test_skip && ./test_skip

根拠: analysis/ps1-ui/battle-skip/square-input-prototype/REPORT_ja.md（既存限定試作の入力/寿命条件）、requirements/LINUX_NATIVE_PORT.md（現行目的）。ゲーム由来コード・データは含まない。

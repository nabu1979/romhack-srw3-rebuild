# Android v5 — 共有後処理と速度計測の診断修正

2026-10-24、本人提供の起動ログを全318行確認した。通常戦闘を挟むことが条件という当初の推測は本人が撤回しており、前提にしない。原ログは私的作業環境だけで保持し、ここには集約のみ記録する。

## 実ログで確認したこと

- 初回□は受理→元計算→2側数字→pool/metadata復元→commit1→outer完了1。表示176tick/約2.925秒の記録があるが、全体の端末性能保証ではない。
- 一度await-next-promptで拒否した後、次の□はserial2で再受付された。confirmed/calculation/branchも2へ進んだ。その約13ms後に`shared_scope_dispatch`で拒否され、phase6/locked1を保持。以後の□拒否はこの未完了戦闘の安全ロックによる。
- 本人の追加説明「1度目だけHPメーター、2度目はメーターなし、3度目は□で決定不能」とログの順序は一致する。2度目を入力拒否と誤分類せず、受理後・表示前の拒否として扱う。
- このエラー名だけでは、B9捕捉拒否と共有stage拒否を区別できない。opcode・operand・深さが未記録のため、特定の原因分岐を確定していない。source_rejectの増加はこの拒否点ではない。
- GameSir-X5 Lite、software renderer、60Hz panel/driver-vsyncの設定が記録されている。APK revisionは起動行になく、ログ単体からv3/v4の厳密な識別はできない。
- 261件のFPS行が全てframes0なのに戦闘が進んでいる。Androidのno-listener構成はdebug初期化を省いた一方、旧FPSが未初期化debug履歴へ委譲したcounterを読んでいた。これは計測系欠陥であり、実ゲーム速度0の証拠ではない。
- 画像は本人が「期待したものに変わっていた」と確認。nearest/整数倍率を変更しない。速度の改善確認とは別。

## 修正範囲・境界

共有処理の拒否直前を2siteに分け、現在tokenのopcode/深さ/stageだけを一度記録する。受理条件・結果・取消・未完了ロックを緩めない。速度は独立vblank callback数と通常software Present完了数を同じ単調時刻の1秒窓で測定し、ゲーム側counterと速度制御を変えない。停止やmenu pauseを含む壁時計窓であり、ディスプレイ実測FPSとは区別する。

既存player入力でのx86再現試行は、□の受付自体に未到達で不成立。run264は入力前stdin終了、run265はprompt保持のまま。allowlist外status要求は送信前拒否として保持し、制限を変更していない。この試行を本人のshared_scope_dispatch再現成功とはしない。

v5は原因箇所を特定するための診断修正版で、途中□不能／FPS低下の解消版とは呼ばない。新しいゲーム機能、SFC移植、PS1エミュレータ対応、PortMaster改修は行わない。

## 本人による比較観察（追加）

本人から、同CHDはDuckStationで動き、音楽が遅くなったり途切れたりする現象は起きなかったと報告を受けた。先の一般エミュレータ起動不可という観察は更新する。DuckStationの版や使用端末はここでは確認できていない。媒体破損ではなく本Android runtimeの速度・音声buffer経路を疑う根拠にはなるが、原因の確定や他のハードウェア条件の同一性を保証しない。PS1エミュレータ対応の改修は再開せず、現在のAndroid診断範囲だけで扱う。

## 音声の観測

同じ約1秒窓に既存音声bufferの残量/目標ms、underrun累計、overflow dropped frames累計、DRC補正率、host sample rateを記録する。SDL callbackと共有する統計は既存audio lock内でコピーだけを行い、解放後にログへ出す。fillはlast observed値であり瞬時の実音遅延とは言わない。音生成・buffer目標・速度制御は変更しない。

## 生成・確認結果

同署名のversionCode5 APKを生成し、署名/ABI/16KiB配置/CRCを確認。65,559,529 bytes、SHA256 `152d149d900507aa2c68aa70ea8816bbe9b9a349cd83e5a6694441c25e30237a`。v4と27件のassets・Java DEXが同一。共有guard/取消は同じで、focused host検査は監査無効・同token重複抑止・次token・guest不変・失敗後locked維持を確認した。音声statsは短いSDL lockでコピーし解放後ログ、native compile/link/ELF監査成功。本人承認後にDriveへ保存し、全byte読戻し一致を確認済み。端末でのv5実行・症状解消は未確認。

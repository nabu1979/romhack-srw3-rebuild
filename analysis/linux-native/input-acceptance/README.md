# UI統合版入力の受入れとLinux移植の初期障壁

2026-10-18 UTC。今回の主入力は既存UI統合版。原版や過去セーブを変更していない。

## 実測したこと

- Drive指定フォルダの4分割ZIPを取得し、全4 SHA-256が同フォルダSHA256SUMSと一致。
- 番号順に結合し、ZIP全収録項目のCRC検査が正常。絶対パスや親ディレクトリ参照がないことを確認して別の非公開作業領域へ展開。
- CHDは347,569,213 bytes、SHA-256 `f5da2a09288cbc89bf639a59b478913179dea7581787d0f807bd85f739b93b97`。本人指定と一致。
- 同梱READMEは2,461 bytes、SHA-256 `5bf80727e8c5c386fd05cab8249b4040419427ee78247dd8707152ec0f1a08c3`。Driveの照合値と一致。
- CHDヘッダはv5/124 bytes。logical bytes 602,844,480、hunk 19,584 bytes、unit 2,448 bytes。これはCHD内部の展開済みraw-sector表現で、元BINの579,191,760 bytesとは単位が違う。長さの相違を破損と判定しない。

再検証: `python3 verify_ui_input.py PARTS_DIRECTORY EXTRACTED_DIRECTORY [--bin RESTORED_BIN]`。入力はrepo外に置く。

## 現在の障壁・未実行

1. 現環境のGCC/G++/Pythonは使用可能。CMake/Ninja、SDL2開発ヘッダ、chdmanは未導入。既存環境での過去ツール成功を今回の利用可能性と混同しない。
2. CHDのコンテナSHAは確認したが、内部圧縮block検証・復元BIN SHAの再照合は未実施。復元期待SHAは `fba8015bf57cd41f214300d2f56976f1e8a811bc1ccc65d18516a883f49f097f`。
3. psxrecomp固定候補 `53a057f548cd1f93f1b4d8300caaeded72f4160d` を読み取り取得。ビルド・付属script実行・ゲーム実行は承認確認前のため未実施。現時点でLinux起動成功なし。
4. 同候補はMIPS→Cの静的変換と互換runtimeを持つが、未知overlayや変更RAMをinterpreter/TCC/GCC shardへfallbackする設計。実際の未変換範囲を測定し、完全AOTと誤記しない。UI版から作ったEXE・seeds・cacheを一組で管理し、原版のものを混在させない。
5. PolyForm Noncommercial 1.0.0および上流provenance議論を確認対象とし、当面ローカル試作。変換済みゲームコードやゲームデータをrepo・第三者配布に含めない。

## 保全する停止境界

以前のshifted-runtime TIM読取り解析とobserver-diagnosis-stop/live-stat-adapter再試行は再開しない。今回入力のREADMEは、戦闘skip/SFC移植診断/武器改造除外を含まない既存UI版と明記している。未採用の再配置版を入力に替えたり、過去のguardを緩めたりしない。

## 次の通過条件

承認済みの範囲で工具をビルドし、自作fixture、UI版boot、タイトル、第1話操作、代表戦闘、新規saveとcold loadを順に実測する。各段階の失敗・未到達・fallbackを残す。入力照合と計画保存だけを移植完成とはしない。

資料: [現行計画](../../../requirements/LINUX_NATIVE_PORT.md)、[上流実行モデル](https://github.com/RetroPortingToolKit/psxrecomp/blob/53a057f548cd1f93f1b4d8300caaeded72f4160d/docs/EXECUTION_MODEL.md)、[上流provenance議論](https://github.com/RetroPortingToolKit/psxrecomp/issues/443)。

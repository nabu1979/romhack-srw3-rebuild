# Android baseline — 本人報告に基づく不具合修正中

## 最新版 v7

武器menu背景の共有sprite形式再利用を修正し、同入力2skip後のローカル対照で正常化を確認。Android統合build・同鍵署名・構成検証済み。既存private Driveへ旧版を残して保存し、全bytes読戻し一致を確認。□再受付と音声遅延は追加診断段階で、端末上の解消確認ではありません。画質・音声アルゴリズム不変更。[v7の変更・配布記録](MENU_REPAIR_V7.md)。

2026-10-24。本人指定の「APK＋別CHD＋外付けパッド」を以後の開発基盤とする。固定PortMaster v25（main `6663090a`）と旧saveは変更しない。最終完了時にPortMaster化を再検討する。

## 最新の要件

[現行要件](../../requirements/CURRENT_SCOPE.md)を優先する。SFC戦闘・育成移植は全面中止、PS1ゲームシステムを維持。既存演出を保持し、現在のskip不具合・速度/音声対応を優先、カイLv1「根性」→「偵察」は修正確認後に着手する。カイは未実装。v5は本人承認後にDrive保存・全byte読戻し確認済み。

## 成果と未完

- **v2の起動・初期省略は本人確認済み、v4は保存/配布済み。画像は本人受入れ済み。2回目の表示前guard拒否と後続□受付不能、速度/音声問題は未解決。v5診断版は生成済み・本人承認後に保存・全byte読戻し確認済みであり解消版ではない。** Linux/QEMUの既存成功をAndroid成功へ読み替えない。
- 既存Javaのcompiler/jartool moduleを利用可能。Google SDK規約同意・取得は本人承認済み。公式NDK r30（30.0.16248370）／API35／Build-tools35.0.0／platform-tools37.0.1を専用環境へ展開、公式hash・CRC照合とclang/aapt2起動を確認。追加OpenJDK/Gradleの取得は不要。
- v25自作code・変換済みprivate game sourcesをAndroid NDKで全TU再build済み。Linux ARMのobject/binaryは流用しない。

自作CHD取込のfocused試験では、不一致・失敗・取消時の旧入力保持と正常atomic置換を確認。Android Activity/SDL Java計13ソースはAPI35＋SDK lambda stubでコンパイル成功。SAFや物理パッドの実動確認とは区別する。

## 最小構成

1. Android Activityから本人所有の対応UI統合CHDを選択する。URIを通常pathとみなさず、アプリ専用領域へ容量上限付きでコピーしSHA256照合。失敗・取消時は既存の有効入力を保持する。
2. SDL2 Activity/JNIでnative shared libraryを開始。software PS1 renderer・SDL映像/音声・外付けgamepadを使用する。ゲーム用仮想パッドは対象外。初期画面・ゲーム外メニューだけタッチに対応する。
3. BIOS/実行profile等の必要companionはprivate build時に検証して梱包する。ROM/CHD、retail BIOS、既存saveをAPKへ同梱しない。Gitは自作recipe/コード/集約だけ。
4. カード・設定はアプリ専用領域で保持し、再起動後もContinue可能にする。更新でsaveを上書きせず、Activity休止復帰と正常終了を確認する。アンインストールでアプリ専用saveが削除される制約は説明する。

## 必要最低限の完了判定

- NDK全TU/依存ABI・APK構造・署名・native library alignmentが正しい。
- CHD不一致/途中失敗を拒否、有効入力とsave保全。
- 可能なAndroid実行環境で起動→外付け入力経路→通常/省略戦闘→中断保存→別process Continue。未利用の実機・物理パッド・性能・音は未確認と明示。
- source/集約をmainへ保存・全本文readback、APKをprivate保存・byte検証。未取得の実行証拠を成功にしない。

## 参照

- [固定v25 source](../../analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/skip-final-v25/README.md)
- [既存配布物](../../analysis/linux-native/checkpoints/portmaster-v25-20261024/README.md)
- [SDL2 Android](https://wiki.libsdl.org/SDL2/README-android)
- [Android NDK](https://developer.android.com/ndk/downloads)
- [Storage Access Framework](https://developer.android.com/training/data-storage/shared/documents-files)

SDK、Android Studio、第三者source、秘密鍵や媒体はこのディレクトリへ保存しない。生成物はprivate環境へ分離する。

## 停止条件

最新指示により、現在のskip不具合修正・必要最小限の確認を先に閉じ、その後にカイの指定精神変更へ着手する。SFC移植と対応データ棚卸しは全面中止。その他の新機能・PortMaster再調整へ拡大しない。以下の過去段階の停止記述は当時の履歴で、現行順序は本節と要件正本を優先する。

## 初版v1の出力記録と検証の境界

`SRW3_Android_v25_20261024.apk`、65,547,241 bytes。SHA256 `0d6c908835ab5ea38eaa34baedc9226fe9685298aed5c2806a15c45415b81fc1`。Android 8.0/API26以上のarm64-v8a用。署名・ZIP/ELF 16KiB alignment・CRC・全native/companion内容一致を確認。CHD/セーブ/署名秘密情報は含まない。

NDK/Bionic用の協調fiber backendは独立スタック・callee-saved/FP state・owner復帰をLinux AArch64/QEMUでfocused確認。これはAndroidでの起動・戦闘・保存成功を意味しない。この環境にAndroid実機/実行emulatorはない。本人からv2のCHD取込・起動・初期省略の成功報告を受けたが、音・速度・Activity休止復帰・Android上の保存/Continueの完了確認ではない。既存v25のLinux/QEMU回帰は保持。

初回署名は同じpassword fileをstore/key用に二度指定したためEOF失敗。重複指定を除き、承認済み同じ鍵で成功した。鍵/パスワードはprivateローカルのみ、Git/配布物/Driveへ含めない。詳細集計は [BUILD_STATUS.json](BUILD_STATUS.json)、使い方は [USAGE.md](USAGE.md)。

保存先は既存private `agent-work / SRW3_Android_v25_20261024.apk`。Driveから全bytesを再取得しローカルAPKと一致確認済み。この初版保存後、本人の不具合報告に基づき限定修正へ再開した。

## 起動不具合の対応

v1で「CHD取込後プレイで終了」の本人報告あり。[v2起動修正](LAUNCH_FIX_V2.md)を実装・署名・構造検証した。個別の原因は未確定。v2で本人から起動成功の報告あり。v2は本人承認後に同じprivate保存先へ保存し、全bytes再取得一致を確認済み。追加機能へは進まない。

2026-10-24、本人からv2で「動作した。少し試してみる」と報告あり。Android起動は本人報告で確認。その後の途中□受付不能・FPS低下・メニュー導線の報告を受け、現在は限定不具合修正中。戦闘/保存/パッドの安定性・長時間動作は未確認。

## v3再受付・画質の修正

本人がv2で省略動作を確認した一方、途中から□が使えない・フレーム低下・ぼやけを報告。限定再受付修正とnearest整数表示を統合したv3 APKを生成。FPS低下は未解決で、今回有効化したログによる切分け待ち。端末でのv3改善は未確認。[対応記録](REARM_PIXELS_V3.md)。v3は未配布のまま、追加のメニュー問題を含むv4へまとめる。次機能へは進まない。


## v4 ゲーム外メニューと初期画面復帰

Android system Back／右上⋮から、再開・初期画面へ戻る（未保存警告）・ログ保存を扱う。専用`:game` processで既存SDL正常終了経路を使い、旧processの終了後に新たなPlayを許可する設計を実装した。SDLのsuper.onDestroy（quit／join／nativeQuit）完了後に専用processを通常終了し、同process native再起動や強制killは使わない。F7見出しとデスクトップ専用キーボード行をAndroidから除去する。[設計・未確認条件](MENU_V4.md)。

以前ログ保存を案内した際、ゲームから初期画面へ戻る経路を先に確認していなかった。導線を含めて修正する。v4の署名APK生成・構造/署名検証・navigation gateの18確認は成功。本人承認後に旧版を残してDriveへ保存、全bytes再取得一致を確認した。端末での戻る／再Playは未確認。今回の修正・最小確認・保存後に停止する。

## v5 診断修正（生成済み・本人承認後に保存・全byte読戻し確認済み）

本人ログで2回目の元計算後`shared_scope_dispatch`による停止を確認。再受付そのものではなく後処理の拒否が起点です。拒否箇所の詳細と、更新されていなかった旧FPS counterの計測を修正しました。既存音声buffer統計も同じ低頻度窓に追加。署名APK生成・構成検証済み、本人承認後に保存・全byte読戻し確認済みです。[所見](LOG_DIAGNOSIS_V5.md)。実際の□停止／FPS低下の解消とはしません。画像は本人確認済みで変更しません。

保存済み診断版：`agent-work / SRW3_Android_v25_v5_diagnostics_20261024.apk`（65,559,529 bytes、SHA256 `152d149d900507aa2c68aa70ea8816bbe9b9a349cd83e5a6694441c25e30237a`）。旧版を保持し、再取得全bytesと37 ZIP memberのCRCを確認。共有設定は変更していない。v5の端末実行・症状解消は未確認。

## v6 自軍側撤退処理の修正

v5端末ログで特定したplayer側B9の絶対深さ拒否を修正。既知player/enemyだけのbase相対契約へBindingとMachineを揃え、元の結果・owner・prefix・取消/lockを保持しました。旧版player失敗→新版focused成功と独立scopeレビュー、NDK再build/ABI監査を確認。端末での解消は未確認です。[修正と残る制約](SKIP_FIX_V6.md)。音声・画像設定・Javaメニューは変更していません。ゲッター選択画面の乱れは未再現、カイ変更には未着手です。

保存済み修正版：`agent-work / SRW3_Android_v25_v6_player_withdrawal_20261024.apk`（65,559,529 bytes、SHA256 `f4e4cd136dbb163a6a5fe4c782adcc2c8761c35a49c2e3c073b39d811dc74d5b`）。同署名versionCode6、全bytes再取得一致・37member CRC正常、旧版保持・共有変更なし。v5と27assets/Java DEX一致、端末での修正成功は未確認。

## v6追加報告の対応中

3skip完了後の再受付不能・音声遅延・武器menu背景破損を調査中。描画は同入力通常○対照との違いをローカル再現済み、原因修正は未完了。観測専用v29と4区分timingを準備したがAndroid統合/新APK生成はまだ実施していない。[現在の所見](V6_FOLLOWUP.md)。カイ変更は未着手。

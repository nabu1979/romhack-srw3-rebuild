# Android baseline — 署名APK生成済み

2026-10-24。本人指定の「APK＋別CHD＋外付けパッド」を以後の開発基盤とする。固定PortMaster v25（main `6663090a`）と旧saveは変更しない。最終完了時にPortMaster化を再検討する。

## 成果と未完

- **署名APK生成・構造検証済み。v2は本人からAndroid起動成功の報告あり。戦闘・保存等の安定性は未確認です。** Linux/QEMUの既存成功をAndroid成功へ読み替えない。
- 既存Javaのcompiler/jartool moduleを利用可能。Google SDK規約同意・取得は本人承認済み。公式NDK r30（30.0.16248370）／API35／Build-tools35.0.0／platform-tools37.0.1を専用環境へ展開、公式hash・CRC照合とclang/aapt2起動を確認。追加OpenJDK/Gradleの取得は不要。
- v25自作code・変換済みprivate game sourcesをAndroid NDKで全TU再build済み。Linux ARMのobject/binaryは流用しない。

自作CHD取込のfocused試験では、不一致・失敗・取消時の旧入力保持と正常atomic置換を確認。Android Activity/SDL Java計13ソースはAPI35＋SDK lambda stubでコンパイル成功。SAFや物理パッドの実動確認とは区別する。

## 最小構成

1. Android Activityから本人所有の対応UI統合CHDを選択する。URIを通常pathとみなさず、アプリ専用領域へ容量上限付きでコピーしSHA256照合。失敗・取消時は既存の有効入力を保持する。
2. SDL2 Activity/JNIでnative shared libraryを開始。software PS1 renderer・SDL映像/音声・外付けgamepadを使用する。タッチパッド新設は対象外。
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

本人の追加指示に従い、APK化・必要最小限の検証・保存で停止する。スキップ後の改修は本人検討中。次の改修、SFC仕様、データ棚卸し、PortMaster再調整には着手しない。

## 出力と検証の境界

`SRW3_Android_v25_20261024.apk`、65,547,241 bytes。SHA256 `0d6c908835ab5ea38eaa34baedc9226fe9685298aed5c2806a15c45415b81fc1`。Android 8.0/API26以上のarm64-v8a用。署名・ZIP/ELF 16KiB alignment・CRC・全native/companion内容一致を確認。CHD/セーブ/署名秘密情報は含まない。

NDK/Bionic用の協調fiber backendは独立スタック・callee-saved/FP state・owner復帰をLinux AArch64/QEMUでfocused確認。これはAndroidでの起動・戦闘・保存成功を意味しない。この環境にAndroid実機/実行emulatorがないため、SAF・物理パッド・音・速度・Activity休止復帰・Android上の保存/Continueは未実測。既存v25のLinux/QEMU回帰は保持。

初回署名は同じpassword fileをstore/key用に二度指定したためEOF失敗。重複指定を除き、承認済み同じ鍵で成功した。鍵/パスワードはprivateローカルのみ、Git/配布物/Driveへ含めない。詳細集計は [BUILD_STATUS.json](BUILD_STATUS.json)、使い方は [USAGE.md](USAGE.md)。

保存先は既存private `agent-work / SRW3_Android_v25_20261024.apk`。Driveから全bytesを再取得しローカルAPKと一致確認済み。以後の改修は停止。

## 起動不具合の対応

v1で「CHD取込後プレイで終了」の本人報告あり。[v2起動修正](LAUNCH_FIX_V2.md)を実装・署名・構造検証した。個別の原因は未確定。v2で本人から起動成功の報告あり。v2は本人承認後に同じprivate保存先へ保存し、全bytes再取得一致を確認済み。追加機能へは進まない。

2026-10-24、本人からv2で「動作した。少し試してみる」と報告あり。Android起動は本人報告で確認。戦闘/保存/パッドの安定性・長時間動作は未確認のまま、追加作業は停止中。

## v3再受付・画質の修正

本人がv2で省略動作を確認した一方、途中から□が使えない・フレーム低下・ぼやけを報告。限定再受付修正とnearest整数表示を統合したv3 APKを生成。FPS低下は未解決で、今回有効化したログによる切分け待ち。端末でのv3改善は未確認。[対応記録](REARM_PIXELS_V3.md)。v3のDrive保存は本人承認待ち、次機能は停止。

# Android baseline — 実装中

2026-10-24。本人指定の「APK＋別CHD＋外付けパッド」を以後の開発基盤とする。固定PortMaster v25（main `6663090a`）と旧saveは変更しない。最終完了時にPortMaster化を再検討する。

## 成果と未完

- **アプリJavaはAPI35でコンパイル済み、NDK全TUビルド中。APK未生成、Android実動未確認。** Linux/QEMUの既存成功をAndroid成功へ読み替えない。
- 既存Javaのcompiler/jartool moduleを利用可能。Google SDK規約同意・取得は本人承認済み。公式NDK r30（30.0.16248370）／API35／Build-tools35.0.0／platform-tools37.0.1を専用環境へ展開、公式hash・CRC照合とclang/aapt2起動を確認。追加OpenJDK/Gradleの取得は不要。
- v25自作code・変換済みprivate game sourcesをAndroid NDKで全TU再buildする。Linux ARMのobject/binaryは流用しない。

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

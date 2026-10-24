# SRW3 Skip v25 — 本人用PortMaster配布物

2026-10-24。戦闘スキップの現時点の実装と、ordinary-slotの必須修正を統合した配布物を固定した。**このビルド・配布物の保存で一度停止する。残機能の実装は再開しない。** 全戦闘・SFC仕様・案件全体の完成とは区別する。

## 保存済み成果

- Drive `agent-work`：`SRW3_PortMaster_skip_v25_20261024.zip`
- 28,240,923 bytes、SHA256 `794446fdbea1325534daf67c5ab385b6486e982ad595375c1fcdca184153f202`
- 新規の非共有ファイル。全44ファイルをローカルで確認後、Driveから全bytesを再取得してSHA256・CRC・member manifest・本文一致を検証した。旧v17固定版とv4試用版は保持。
- ゲーム側自作source：`c9cbeea48c4839496930c4bca6259089808f479a`。ARM準備・build記録：`163dce8364a8f78fe3f93b72f696312b6d68a4d1`。
- 配布owner binary：`1e3ec7ebabe3f3e68163e6e2f2cbce27747573a06985655dc3f753a2135be07a`。

[保存・検証識別情報](DISTRIBUTION.json) ／ [配布レシピ](preparation/assemble.py) ／ [復元・梱包手順](preparation/ASSEMBLY_CLI.md)

## 利用形式

`ports/` に **`SRW3 Skip v25.sh`** と **`srw3-skip-v25/`** を同じ階層で配置する。本人所有の対応UI統合版CHDを `srw3-skip-v25/gamedata/` に1つ置き、Portsメニューから起動する。初回設定scriptを直接実行する必要はなく、端末にcompiler／開発環境は不要。

旧 `srw3/` は上書きしない。本版のsaveは `srw3-skip-v25/saves/`。既存saveの自動移行や設定の置換は行わない。CHDは既存のsize/SHA256プロファイルで照合し、不一致なら起動しない。

同梱：ARM64 runtime、実行profile、OSS OpenBIOSとlicense、framework icon、SDL2／WebP／zlib／libstdc++／libgccの5依存、notice、launcher/setup、説明とmanifest。ROM／CHD、retail BIOS、セーブ、PST、raw RAM、生成ゲームsourceは非同梱。配布binaryは変換済みゲームコードを含むため本人の私的利用専用で、GitHub・公開配布・PortMaster公式収録には使わない。

## 実施した最低限の確認

- 最終診断ARM binary `44bbe975…`：2戦の元commit、撤退台詞継続、MAP方向／メニュー、ゲーム内中断保存→別processの通常Continue→MAP操作。cold側はPST loadなし、両process exit0。
- 選択11actorの意味的状態／資源を照合。退役HP0機の弾数再構成差1件をraw不一致として保持し、未知差は0。全RAM/RNG同等とはしない。
- 配布owner版は診断版から、copied mainのdebug-server／sampler開始2callだけ除いた1TU差分。逆変換一致、元source/object保全、ELF64/AArch64、11依存closure、7hook、RPATHなしを確認。
- owner版はscheduler到達後45秒以上の観測窓でlistenerなしを確認し、SIGTERM後exit0。**このowner smokeと、診断binaryでの戦闘・save検証は別**である。
- launcher/setupは既存自作mock54件とshell構文を確認。元のlock／CHD照合／設定・save保護を保持し、新版用ディレクトリ・表示名だけを変更。

[最終ARM連続・保存回帰](../../ps1-hit-zero-candidate-v1/hp-pair-checkpoint/post-v25-arm-regression/README.md) ／ [統合sourceと制約](../../ps1-hit-zero-candidate-v1/hp-pair-checkpoint/skip-final-v25/README.md)

## 対応範囲・未確認

通常の数値・HP、critical、miss、命中0、反撃なし／防御等、単側・反撃致死、primary致死時のcounter HP-impact抑止を共通処理する。v18〜v25の軽減・modifier、有限recipient解決、回復方向、linked miss／zero feedbackには限定的なsource/host確認の追加を含み、全追加分類の実ゲーム表示を確認したものではない。未対応条件は元経路へ戻す。

最終ARMのcomposed画像は撤退・skip後MAP／menuを確認したもので、数字表示の瞬間を今回撮影したものではない。number root／復元ログと旧版の数字目視を別根拠として保持する。

必要ABIはGLIBC 2.29／GLIBCXX 3.4.26／CXXABI 1.3.9。OSのglibc／loaderは同梱しない。実機の速度・描画・controller・音・CFW互換は未確認。QEMUやmockを実機保証に読み替えず、本人の検証待ちを完了条件にしない。

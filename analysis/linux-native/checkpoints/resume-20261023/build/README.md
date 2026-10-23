# Fresh x86 build recovery — 2026-10-23

自作レシピと小さい集約監査だけを保存する。ゲーム生成C、ROM/BIOS、PST/RAM、画像/音声、実行ファイル、巨大な入力一覧は含めない。実ゲーム検証は親の別記録を参照し、本記録はビルド・静的監査の成功に限定する。

## 確認結果

- 固定 framework `53a057f548cd1f93f1b4d8300caaeded72f4160d` から、既存 software-only patch／5 overlay shard／厳密な9 sound hookを復元。原 framework は変更しない。
- v4 を全TU fresh、x86_64、ENHANCED、BLOCK_CYCLES/NATIVE_BUILD、software renderer、`-O2 -DNDEBUG` で構築。6 candidate module は同一最終header、mainのper-source OpenGLも0。
- 470 compile entriesを監査。準備入力2832・出力311は全hash不変を検査。大きい個別一覧はprivateに保持し、ここではcanonical JSON mapping SHAと件数だけ記録する。
- v4 `4a30265c…`、失敗観測専用1TU derivative `f92a33b9…`、v5固定Hayato siteの3TU derivative `79d1a83d…`。全SHA・サイズ・依存・7hook各1定義・主要sourcehashは `BUILD_SUMMARY.json`。
- 診断は既存failure直前のstderrのみ。元fail/return・guardは不変。ログによるtiming差があるので同等性試験用ではない。
- v5はBinding/bridge/sourceを同一v5 headerで再compileし、Machine/presentation/derived116の既存objectは保持。baseline・診断・旧object等484ファイル不変。
- SDL/WebPは同版の承認済みlocal sysroot。標準C/C++/crypto等はhost baselineを使うため、完全隔離sysrootとは称さない。libwebpdecoderはlink候補だがas-neededで実DT_NEEDEDに残らない。

## 再構築の前提と配置

このフォルダをそのまま実行しない。レシピは元のworkspace相対配置を前提とするため、全9レシピ／pinsファイルを **`private/fresh-v4-preparation/`** へコピーする。`build_v5_hayato.py` は `--root` に復元workspaceを渡す。他レシピの `parents[2]` はこのprivate配置でworkspaceを指す。

別途必要な既存入力（本checkpoint非同梱）:

- `upstream/psxrecomp-53a057…/`（2496 Git blob検証済み）、そのprivate software-only派生 `private/psxrecomp-software/`。
- 元の権利確認済み媒体からの `private/project/{game.toml,generated,disc}` と正確なOpenBIOS生成物。新規媒体収集や代替ROMの取得を指示しない。
- `public/` へ既存 `analysis/linux-native/` の該当recipeを復元。`public/recovery-build-20261019/prepare_skip.py` → `private/skip-recovery-v1`、`public/ps1-map-presentation-v1/prepare.py` → `private/map-presentation-20261020/game`、`public/ps1-input-replay-v1/prepare.py` → `private/input-replay-v1` の固定chain。
- `private/recovered-sound-overlay/` は既存 `hp-pair-checkpoint/prepare_sound_attestation.py` のtransformから生成し、元SHA・派生SHA・1宣言9call除去の完全逆変換を検査する。
- `analysis/linux-native/ps1-native-input-v2`、`ps1-native-no-animation-v1`、`ps1-hit-zero-candidate-v1/hp-pair-checkpoint` とv4/v5自作source。`GIT_SOURCE_PINS.json` は元main `5ab4dc47…` のGit blob pins。
- `private/recovered-host-tools/sysroot/`：承認済み旧 `analysis/linux-native/recovery-build-20261019/dependencies/package-manifest.json` 内の同版のみ。Debian署名Release→Packages SHA→完全tuple一致→deb SHAを検査済み。OS install不要、新版置換不可。
- `private/recovered-runtime-deps/libchdr-6cde5348…/`：既存vendored archive SHA `a222b1f1c842f988c2aad51e5f56ba94a423ed87ccab71f1abdb757caa7444f5` から復元。CMakeはFetchContent source固定＋FULLY_DISCONNECTED。追加network fetchなし。

## 手順（新規private出力のみ）

1. 上記原物／private入力と旧binaryを保持。既存outputを上書きしない。`prepare.py` 実行でsource pins／5overlay／derived116逆変換を検査して fresh `private/project-x86-v4` を組み立てる。
2. `configure.sh` で fresh `build/runtime-v4-fresh` を構成。`audit_compile.py` 合格後、同scriptのlocal工具環境で `cmake --build build/runtime-v4-fresh --target SRW3_UI_Native_Prototype -j2`。
3. `audit_binary.py` でELF、依存、source保持、execution companionを確認。ゲーム自動起動はしない。
4. 必要な場合のみ `build_depth_diagnostic.py` で一度のfresh診断派生。既存failureの特定用でありguard緩和ではない。
5. v5 source独立review／host3mode／診断実根拠の確認後だけ `build_v5_hayato.py --root "$PWD" --build-reviewed`、次に `audit_binary.py --binary SRW3_UI_x86_v5_hayato_candidate`。フラグ単独は承認やreviewの代わりではない。

native制御は既存 `public/recovery-build-20261019/launch_trial.py` と `control.py` のallowlistを使用する。fresh private run、dummy SDL/video/audio、local sysrootのLD_LIBRARY_PATH、通常入力／保存／撮影だけ。実機・ARM・音の証明にはならない。実際のゲーム起動／比較の成否はこのbuildレシピから推定しない。

## 失敗・不足を隠さない

監査のpath/macro仮定修正と診断初回LIBRARY_PATH欠落によるlink失敗をsummaryへ保持した。失敗source folderはprivateで保全し、同じ承認depsで再link済み。元link依存sidecarは診断レシピで専用privateへ分離した。旧binaryと同一SHAになることは期待しない。正確な媒体とprivate生成入力を失った場合、この小さいcheckpointのみで実行可能なゲームを復元できるとは主張しない。

`build_v5_hayato.py` は今回baselineのSHA `4a30265c22fb27835ce1356f7b78fb3d999d27c3b9c625d2ebfd36938d5a6490` を必須とする。別compiler等でfresh rebuildのSHAが変わった場合はそこで停止し、source/graph/ELFを再監査して固定値変更を別reviewする。チェック削除や旧SHAとの同一性の推定はしない。

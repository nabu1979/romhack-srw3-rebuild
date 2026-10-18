# Ordinary PS1 card save/load: retained-menu evidence

2026-10-18. Read-only review of existing source, request records, validation reports and screenshots. No game/emulator execution, live observation, guest logging, build, card-content reads, snapshot-content reads or source modification. Only this new review directory was written. Existing save/rewind blocks are unchanged.

## Result

The baseline runtime has a demonstrated map-menu save followed by cold title CONTINUE. The existing combined SFC-owned/visual trial has **not** demonstrated that route: it starts from a copied pre-battle `.pst`, uses fresh card paths, and stops at a subsequent enemy battle prompt. An ordinary card save/load with the combined host RNG is therefore still an integration test to establish, not an existing success to cite.

The demonstrated map-menu save is a **CONTINUE** save. The retained title LOAD screen was empty; do not claim that this sequence creates an ordinary numbered campaign-slot save.

## 1. Exact retained baseline UI sequence

Evidence: `private/run006/requests.jsonl:18-32`, corresponding `public/native-boot006-observations.log:27-50`, and the following images inspected directly. This run had first loaded a baseline `.pst` fixture (`public/native_boot_harness006.py:24-27`); the subsequent save operation itself uses ordinary game buttons.

- `current.png` shows a map/movement context.
- Cross (49151 / 0xBFFF, 5 frames) then `cancel.png` shows the unit menu: 移動 / 精神 / 能力.
- Cross, Left (65407 / 0xFF7F, 5 frames), Circle (57343 / 0xDFFF, 5 frames) reaches the map menu in `menu.png`. Its items are フェイズ終了 / 部隊表 / 反撃命令 / 作戦目的 / 精神検索 / システム / セーブ; フェイズ終了 is selected.
- Up (65519 / 0xFFEF, 5 frames) wraps to セーブ (`menu_save.png`).
- Circle opens 「セーブします。よろしいですか？」 with はい selected (`save_select.png`).
- Circle reaches 「システムデータが見つかりません。作成しますか？」 (`saved.png`). Despite its filename, this is **not** the save-completion image.
- Circle reaches 「セーブ終了しました。ゲームを続けますか？」 with はい selected (`save_system.png`). This is the actual retained completion indication.
- The final Circle answers continue; the request stream then quits.

The pre-menu Cross/Cross/Left sequence is specific to the recorded starting context. It is not a universal menu shortcut, and the system-data prompt is specific to the card state in this run. Each screen must be checked in any later authorized normal-control test.

Button meanings are source-backed by `psxrecomp/runtime/src/main.cpp:4939-4951`, with active-low raw words described at `main.cpp:7462`. Screenshot text supplies the menu evidence; it does not identify guest save/load PCs.

## 2. CONTINUE versus LOAD, and cold evidence

Retained run007 images show:

- `title_menu.png`: スタート / ロード / コンティニュー.
- `load_result2.png`: ロードデータ, スロット1, page 1/2, and empty データ01..07 entries.
- `continue_selected.png`: コンティニュー selected.
- `continue_loaded2.png`: episode 1 map restored.

The later clean software-renderer baseline is better evidence for a no-savestate cold load:

- `private/run009/requests.jsonl:1-7` records Start (65527 / 0xFFF7, 8 frames), Start, Right (65503 / 0xFFDF, 5 frames), Right, then Circle after the CONTINUE screenshot. The two Starts reflect that retained boot/title state; they are not a guaranteed timing recipe.
- `public/software-only-port/validation.json` records only memory cards copied, zero savestate files or loads, restored map and unit menu, unchanged card1 SHA-256 `268a30d7ff695634036b866df0ee2328acf8e7fb68004945dfd0e717ce89228c`, exit 0.
- `public/aarch64-cold-continue-validation.json` records the equivalent ARM64/QEMU card-only cold CONTINUE, zero emulator states and unchanged card. It explicitly excludes new ARM save verification and SFC/skip integration.

These establish the baseline progress route. They do not establish same-process reload after SFC-owned draws, a numbered-slot save, all game-save families, or combined-build host RNG semantics.

## 3. Actual storage paths and subsystem separation

Source observations:

- `memcard.c:120-165`: absent explicit slot paths, the configured root resolves `card1.mcd` and `card2.mcd`; each raw image is 128 KiB. A missing file is formatted and created. A short existing file is not accepted as a present card.
- `main.cpp:18368-18387,19863-19870`: `--memcard-dir` resolves the selected root and clears inherited explicit card paths. Without configured root, the fallback is beside the executable (`3662-3663`). These cited CLI spans resolve/reapply paths; the separate call to `memcard_init_slots` is at `main.cpp:20413-20421`. This reference clarification does not change the behavior finding.
- Combined trial: `public/owned-visual-integration-v1/run_trial.py:15-24` requires a fresh run directory, copies only `saves/openbios/state_8013C000_slot07.pst`, then passes `--memcard-dir <run>/saves`. Card paths are therefore `<run>/saves/card1.mcd` and `card2.mcd`; `openbios/` is the `.pst` namespace, not the card directory. No existing card image is copied by that runner.
- Product wrapper: `public/portmaster-first-run/launch_private.sh:117` passes `--memcard-dir "$GAMEDIR/saves"`; default resulting cards are `$GAMEDIR/saves/card1.mcd` and `card2.mcd`.
- Whole-machine files are `<root>/<bios_token>/state_<entry_pc>_slotNN.pst` (`runtime/include/savestate.h:35-44`). Debug `savestate` commands and those slot numbers are not game memory-card operations.
- Valid card write checksum leads to sector write plus flush (`sio.c:1901-1913`). Each sector is 128 bytes; `memcard.c:224-257` copies sectors to the image and writes the full 128 KiB file through `wb`. Flush is void and is not atomic replacement/fsync. SIO Good is not a checked durable whole-game-save transaction acknowledgment.
- `savestate_set_title_blocked` cancels/refuses `.pst` requests (`savestate.c:198-217`). No such title-block check appears in the reviewed `memcard.c` or card-write SIO branch. This source separation means existing snapshot blocks need not be relaxed to test ordinary game card saving; it is not a proof that every guest menu is reachable.

## 4. Why the existing combined run does not reach the save menu

`public/owned-visual-integration-v1/run_trial.py:61-63` loads slot07 before admission, starts the one permitted exchange with Circle or Square, waits for completion, captures after 15 seconds, then quits (`97-110`). It never sends map-save controls.

Both `private/owned-visual-normal001/completed-present.png` and `private/owned-visual-square001/completed-present.png` show another enemy combat prompt: ドップII versus GM, GM 575/900 HP and 80/80 EN, with 反撃開始 / 武器 / 回避 / 防御. They do not show a freely controllable map or its save menu.

The owned trial is terminal after one exchange: `owned_trial.cpp:249-260` ends at stage 9, while admission requires stage 0 (`owned_trial.cpp:182-183`). `runtime_bridge.cpp:106-107` sets snapshot and rewind blocks and no later hook clears them. Its public README explicitly rejects another admission. Thus progressing the next battle is not a documented route to saving and may intentionally terminate the trial. No unblocking, rearming, unsupported second battle, reset, or fallback is recommended by this review.

## 5. Host RNG: proven boundary and missing boundary

The original-SFC static evidence in `public/sfc-seed-contract/save-lifecycle.md` establishes that its reviewed normal-slot and suspend loaders omit the ring/pointer and retain the current boot stream. It expressly does not trace the complete UI flow or later scripts. This is not a proven PS1 title load boundary.

In the combined bridge, `runtime_bridge.cpp:71-82` names a helper `load()`, but that helper reads the explicit synthetic RNG fixture once and calls `initialize`; it does **not** handle game memory-card loading. `call():100-102` invokes it lazily from the battle hooks. The public source patcher installs admission, evasion, barrier, publication and commit hooks, not an ordinary-save/load notification (`prepare_owned_source.py:104-115,168ff`).

Consequently, there is currently no source-backed ordinary-load host callback or successful game-run proof that card load preserves the initialized host ring at the precise PS1 boundary while cleaning up transaction identity correctly. `public/sfc-state-persistence/README.md:156,190-195` already states this gap. Generic sector reads/writes cannot substitute for that logical-load boundary.

The next bounded prerequisite is a combined gameplay fixture/lifecycle that can reach the demonstrated game save menu without invoking an unsupported second battle, followed by an authorized disposable-card save/CONTINUE test. A cold test must use a newly initialized boot stream under the chosen product lifecycle; it must not be reported as restoring the old ring from the card. No snapshot/device expansion is needed to describe or test that distinction.

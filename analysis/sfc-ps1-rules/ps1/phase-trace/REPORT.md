# SRW3 PS1: 最初の操作 phase と新規 card save/load の代表 trace

## 結果

**原 CUE/BIN + OpenBIOS の自然起動から、第1話・ターン1の操作、使い捨て新規 card へのセーブ、タイトル Continue、map 操作復帰まで成立した。** 本人の BIOS は未使用。本人の既存 save は使用していない。本体 EXE・RAM・register を人工変更した fixture ではない。

18 個の短い実行 slice を、自然生成した私有 emulator snapshot で接続した。17 接続の snapshot SHA と、境界の named RAM slice hash 計147件が一致。全 run で入力 CUE/BIN/BIOS/snapshot/card の前後 hash 不変を確認した。ゲームが変更したのは各 run 内の新規 card コピーだけ。

今回の到達範囲は **同じ selector=1 の導入→最初の map→save/load**。別 scenario 間の selector 遷移、戦闘完了、通常 result enqueue、結果の exactly-once 適用は未実測。方式 A/B/C の選択や実機 PS1 での互換性合格を意味しない。

## 代表的な境界

| 観測 | CPU PC / 通知 | 実測範囲・結果 |
|---|---|---|
| 原 entry→main | `80054274`→`800688D0`→`80068934` | natural run frame1030/1031。EXE 注入なし |
| 最初の scenario 読込み | `800B2198`、CD DMA ch3 | frame5552 の loader入口後、7通知×2048B。通知の bounding min/max は物理 `0019141C..0019441B`。連続14336Bとは扱わない |
| VM fetch | `80069D30` の既存 script-PC register | natural slice 7952回、うち1047回が `8019141C..801BFFFF` 内。CPU機械語をその領域で実行したという意味ではない |
| save pack | `8006C9C0`, RA=`8006BCAC` | clear は BIOS `BFC06554`, RA=`8006CA3C`。`801C6000..801C7E7F` に7808 byte stores。`8006CE30` は live state先頭16Bへ4 word stores |
| load / unpack | `8006C1BC`→`8006C5A4`→`800B2198` | clear は `BFC06554`, RA=`8006C280`、`801C0000..801C1E7F` に7808 byte stores。unpack head writer `8006C618..8006C648` は `8019B9C0..8019BACB` へ到達 |
| 画面・入力 | 私有 captureを目視確認 | save終了表示、Continue後のmap、CIRCLEで「移動・精神・能力」menu。画像本体は非公開 |

最初の読込み前後で scenario先頭4096Bの SHA は `ad7facb2…`→`fe25d4cd…` と変化し、後続の VM fetch を観測した。selector は1のままであり、「別scenario切替」とは数えない。load後の固定 state head `0x10C` と rows `0x534` の hash は save後と一致した。全RAMや全stateの同一性は主張しない。

## RAM 配置への制約

- main初期化clearと別に、導入中から `8019E000..8019FFFF` に多数の CPU writes がある。save候補域にも save操作以前から CPU / CD DMA writes がある。領域名だけから用途・寿命を限定できない。
- 第1話導入中、GPU DMA ch2 の **1転送** が物理 `[001C0000,001CD400)`（54272B）を記録した。save_input / save_output の2監視が同じ転送を通知したもので、2転送ではない。以前未認定だった gap `[801C1E80,801C6000)` の16768Bもこの転送範囲に入る。
- unpack `8006C8E8` の666 byte storesは bounding範囲 `8019BACA..8019C261` に及んだ。静的 `0x534` は特定clearの固定sliceであり、state全体の上限ではない。bounding範囲の全byteが連続書込みされたとも主張しない。
- したがって、これらを既存使用・clear契約のまま「空きRAM」として追加常駐領域に採用する案は不合格。配置変更や特定phase後の再利用まで不可能とは断定しない。
- `8013C114` / `8013C10C`（result D+4）と `80157428` は監視のあった run01 / run03..18 では bootstrap初期化以外のCPU/DMA writeを未観測（旧 run02 はこの3箇所を監視していない）。通常 enqueue や二重適用防止の証明にはならない。

## 観測の限界と失敗対照

CPU callback は **store前**。PCはwriter候補、RAはその時点のregisterであり必ずしも直近callerではない。DMA callback は **転送後**で、address/width は監視wordではなく転送全体。DMAのPC/RAをwriter/callerと解釈しない。snapshot・host memcpy は通常Write通知の対象外なので、復元境界を別hashで確認した。記録なしを未使用の証拠にしない。

初期の `-exec` 内で即snapshot復元する試行は、その後 `PC=00002A4C` 固定となり失敗した。原disc直通起動は成功し、最初のVsync後へ復元を遅延すると正常継続した。前者をゲーム自然起動不能やBIOS不足とは分類しない。

最初の2 sliceは旧observerでRA等の項目が少なく、実行時observer SHAを保存していない。`observe_phase_legacy.lua` は比較用の旧版。最新runnerによる過去ログの厳密同一replayではない。slice3以後の16 runは公開 `observe_phase.lua` のSHA一致を検証した。

## 再現・検証

- `input-identities.json`: 原本・toolのSHA、使用したBIOSと未使用の提供BIOS。原本bytes・私的pathなし。
- `evidence.json` → `evidence-runs/*.json`: 18 run分の集計、controller入力列、reachability、range/hash。各片のSHAをindexで検証。
- `visual-observations.json`: 私有画像を目視した結果とpixel hashのみ。
- `run_phase.py`: 承認済みReduxを再利用。`--app-root --cue --bin --bios --output` は必須。出力は**存在しない新規私有directory**。原入力への同path/symlink/hardlink出力を拒否する。
- 初回は `--frames 6600` と run01の `actions` JSONを渡す。次は直前の `final.snapshot` と新規card2枚を `--snapshot --card1 --card2` へ渡し、各runのframe上限・actionsを再現する。snapshotを既存game saveの代用や人工stateに置換しない。
- `summarize_phase.py --run PUBLIC_LABEL=PRIVATE_RUN_DIRECTORY --output evidence.json` は複数 `--run` を受け、原dataなしの分割JSONを生成する。出力aliasを拒否し入力不変を検査する。
- `python -B -m unittest discover -s . -p test_runner.py`（通常 / `-O`）: 4 test methods合格。dummy入力でalias拒否、snapshot SHA破壊・observer SHA破壊・DMA終端誤記の負対照を含む。
- `python -B validate_evidence.py --output validation.json`: 18 slice、17 snapshot接続、147 RAM hash境界、DMA算術、save/load順序を再検証する。

APIの通知時点・未通知経路と25件の固定出典は [OBSERVER_API.md](OBSERVER_API.md) / [sources.json](sources.json) に整理した。

API一次資料: [PCSX-Redux pcsxffi.lua](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/pcsxffi.lua)、[debug.h](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/debug.h)、[sstate.cc](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/sstate.cc)。追加の全scenario・alloc探索・戦闘試験は行わず、ここで終了する。

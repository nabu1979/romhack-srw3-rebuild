# 新規開始・世界情勢テロップの最小runtime試作

## 結果

**PASS WITH LIMITS。** SLPS-02530のこの場面に限り、6個の音声caseの分岐先を既存の戻り命令へ向ける6byte変更を試作した。自然終端、早期START、中盤CIRCLE、CIRCLE保持、終端近くSTARTの5対で、元版と候補の表示制御state・BGM制御・終了処理・第1話導入復帰が一致した。

既存の全文skipは **STARTまたはCIRCLE単独** で成立する。新しいskip処理は追加していない。早送りは別の要求であり、この試作には含めない。

これは固定版PCSX-Redux/OpenBIOS上の独立したruntime実験である。配布ROMパッチ、実機合格、全話の互換性を意味しない。

## 変更の境界

原scenario `3_SCE.BIN` の6個のcase-table相対offsetの低位byteだけを変更する。

| file offset | 元 | 候補 | 既存opcode03への着地 |
|---|---:|---:|---:|
| 0x3276 | 0x0E | 0x13 | 0x3289 |
| 0x3278 | 0x14 | 0x19 | 0x3291 |
| 0x327A | 0x1A | 0x1F | 0x3299 |
| 0x327C | 0x20 | 0x25 | 0x32A1 |
| 0x327E | 0x26 | 0x2B | 0x32A9 |
| 0x3280 | 0x2C | 0x31 | 0x32B1 |

実験でのRAM変更先は `0x801922D6/D8/DA/DC/DE/E0`。適用前に固定EXE/SCE/disc/BIOS/emulator hash、局所の元命令とscene windowを照合する。適用直後の2 MiB RAM比較で、上記6byte以外に変更がないことを確認する。この比較はpatch適用操作だけの検査であり、その後の通常ゲーム処理のRAM書込みを禁止するものではない。

共用音声handler、opcode62全体、XA/CD/SPU全体、BGM資源、本文assetは変更しない。case0/7の `62/04 → A2/04` も維持する。

## VM契約

元の62/00はopcodeをfetchした後、引数pointerから4byteを消費するreturn6004により同tickで次のopcode03へ進む。候補はtable branchからその同じopcode03へ直接入る。そこではVM argument pointer、VM depth、CPU SP/RAが実観測で一致した。opcode03は相対分岐後F000を返し、全caseとも待機0x3268へ戻る。1tick待機のD002 yieldも維持する。

6番caseもhash・着地・局所VMモデルのhost検査対象だが、今回の自然実行はsignal1〜5→7であり、**6番の自然発火は観測していない**。共用handlerの他場面まで音声を止めたという意味ではない。他場面の新規対照実行もしていない。

## 5対の結果

| 対照 | 操作 | 元版の対象clip要求 | 候補要求 | 解除tick | 元版の追加Vsync |
|---|---|---|---:|---:|---:|
| 自然終端 | 無入力 | 1〜5 | 0 | 5495 | 2 |
| 早期START | tick30〜45 | なし | 0 | 95 | 0 |
| 中盤CIRCLE | tick1800〜1815 | 1、2 | 0 | 1865 | 2 |
| CIRCLE保持 | frame30〜500 | なし | 0 | 95 | 0 |
| 終端近くSTART | tick5300〜5315 | 1〜5 | 0 | 5365 | 2 |

- 自然対照では、同じ5,495表示tickについて **0xA2C-byte visual-state構造体の全byte** が一致した。全画素の連続比較や本文全文の目視照合ではない。
- BGM logical bank、sequence control、sequence/bank handle、左右volume、記録されたAPI引数列・command列が一致した。openingはbank51、state129、volume88/88。
- signal7書込み→主VM読取り→音声stop handler→0E000000 enqueue→A2/04解除→導入callbackの順序を確認した。signal7とopeningの解除は各1回。
- 解除後600frameを別枠として確認した。全10runの最終画素hashは、目視したブライトの最初の第1話導入会話と一致した。CIRCLEを次場面まで保持した1例でも、その会話を飛ばしていない。
- 自然・中盤・終端近くでは元版に2Vsync分の表示更新停止がある。同tick系列は同じ。停止とXA/CD状態の相関はあるが、CD待ちが原因という説明は推定として扱う。

## 入力条件

Reduxの既設pad操作から実際のgame入力fieldを観測し、STARTは0x0800、CIRCLEは0x0020だった。条件は `(pressed_or_repeat & 0x0820) != 0` であり、2ボタン同時押しを要求しない。入力成立後、既存表示制御と64tick待機を経てsignal7が出る。

第2padをORするstate flag、別の保持入力0x090Fからtask15を直接解除する経路は静的に存在するが、今回の動作試験に含めない。すべての入力時刻・組合せ・設定を保証しない。

## 再検査

元入力を保持しているrecovery workspaceの `opening-telop/prototype-minimal/` に自作sourceを配置する。`private/inputs/`、固定Redux、既存の使い捨てcardの配置は `run_probe.py` に示す。実際の個人pathや入力内容は配布しない。

- `python -B -m unittest discover -s opening-telop/prototype-minimal -p 'test_*.py' -v`
- 同じcommandに `-O` を加えた検査
- 各42 tests、通常/OともPASS。completed private traceを用いる24 testsは、そのtraceがない場合はskipと明示される。
- `run_probe.py` はbootstrapまたは同入口snapshotからのoriginal/candidateを、新しいprivate directoryにだけ実行する。引数は `--help` にある。
- `analyze.py ORIGINAL_LABEL CANDIDATE_LABEL --output NEW_NAME.json` は出力hash、source版、event順序、frame/tick完全性、重複tick整合、case-return coverage、必須cleanupと導入復帰を検証する。
- `finalize.py` は11runと5対を再検証し、未使用の `results/runtime-validation.json` に数値/hashだけを出力する。既存結果を上書きしない。

実行回数は入口bootstrap1＋5対10＝11。新規install、権限変更、原本変更、他UIへの追加調査は行っていない。

## 限界と公開物

BGM経路/stateの保存を確認したが、音声clipを試聴していない。除外XA内に音楽・効果音が混ざっていないとの証明ではなく、音響的同一性も未検証。

VM stack全内容は直接採取していない。報告対象は戻り地点のVM depthとCPU SP/RA、引数pointerである。高速送りは未実装で、今回の終了条件には含めない。

公開allowlistは自作source、host tests、必要な過去source版、説明、最終数値/hash検証のみ。ROM、EXE、BIOS、disc、save/snapshot、raw event、本文、画像、音声、展開asset、実行時configは含めない。

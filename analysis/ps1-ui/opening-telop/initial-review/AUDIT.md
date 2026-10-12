# 冒頭テロップ初期調査・独立監査

## 判定

**PASS WITH LIMITS。** 最終版 `initial-inspection/` の6ファイルを照合し、入力mask `0x0820` の局所早期終了、6音声呼出し、別BGM資源経路、signal7→音声停止→task15解除、および既存captureの第1話導入復帰を支持する。改造・早送りの動作合格、START単独の一般保証、音源内BGM非混在の証明ではない。

監査の出力先は `initial-review/` のみ。producer sourceはimportして `inspect(ROOT)` の戻り値を比較し、writerの `main()` は実入力で実行していない。producer6ファイルは各最終再検査の前後で一致。原disc・EXE・SCEのfull SHA検証付き再生成は通常/Oとも一致した。新ゲーム実行、install、patch、repo-candidate/GitHubへの書込みはいずれも0。

## 独立に確認したこと

- **アドレスと符号。** EXEロード先と0x800-byte headerからvirtual→file換算を確認。GP初期化は `0x80140000 + signed16(0xBCF0) = 0x8013BCF0`。GP+0x374、絶対loadのsigned low `0xC064` はともにpointer slot `0x8013C064` となる。音声tableもsigned lowを使う `0x8010C304`／`0x8010C610` で正しい。独立の命令・pointer照合は54箇所。
- **入力条件。** handlerの条件は `(入力 & 0x0820) != 0`。2bit同時押し要求ではない。state flagによる第2pad ORも確認。分岐operandは符号付き16bitで、基準はopcode位置ではなくoperand位置。thread15の成立target `0x1117`、不成立の戻り先 `0x110C` が一致する。64のwait operand、signal7、zero waitを確認。wait0はこのhandlerで無期限待機になる。
- **終了処理。** A2 subcommand4のtable entryは `0x800EF838`。task15、null callbackを `0x80069758` に渡す。主scenarioの6音声caseはgroup378/clip1〜6で、各caseは待機 `0x3268` に戻る。signal7 caseは音声停止→task15解除を並べる。既存run03はsnapshot復帰後STARTをframe30〜45、最初のCIRCLEをframe300に送っている。
- **画像の既存証拠。** 原pixelsのhashを確認し、4枚をメモリ内だけで表示して独立目視。run01/finalの宇宙背景、run02/finalの地図背景、run03/frame300の黒画面、frame600のブライト導入会話は記述と整合。画像・本文を成果物には保存していない。frame300と最初のCIRCLE操作が同時刻であり、START単独の一般保証には使わない。
- **圧縮境界。** 別実装decoderでentry38の圧縮24,848 bytesから先頭8,192 bytesだけを復号。消費2,691 bytes、packed/prefix SHAともproducerに一致。Mode2 Form1の重複subheaderも独立確認。原decoderのMSB-first、long offset -8192、short offset -256、long/short count処理とも整合。全assetの復号や終端完全性は検証していない。
- **並列処理。** 16threadの全開始pointerが検査prefix内。tick loopは16-byte recordごとに副VMを呼ぶ。thread11だけをWAIT/SIGNALで限定walkし、signal1〜5と末尾zero waitを確認した。静的wait operandの累積は120/1560/2400/3060/4320で、実測frame数という主張ではない。thread12/14を汎用decoderで解析したとは主張しない。
- **signal寿命。** writer、主VM reader、tickのclearが同じvisual-state+0xA28を使う。通知は単一fieldへの代入で、queueではない。複数signalの上書き／次tickのclearを考慮せずtickをまとめる早送りは未検証。
- **音声/BGM。** 6records、clip番号、XA先頭sector、channel 1/7/11/13/18/24、資源名を再確認。音声queue0D→CD job2とBGM側の別commands／file6は分離される。各音声spanの全sector検査、試聴、音源内BGM非混在確認は行っていない。

## 発見事項と最終版への反映

1. 初版の `bounded_prefix(data, -1)` は空出力を返していた。固定8,192-byte呼出しの結論には影響しないが、producerへ報告し、明示拒否と負対照が追加された。監査側も最終版の拒否を通常/Oで検証した。
2. tickには保持入力 `(held & 0x090F) == 0x090F` からtask15を直接解除する別分岐がある。signal7 cleanupを全入力組合せに一般化できない。producerのREPORT/evidenceに別経路と未観測の限界が追記され、最終版でも確認した。
3. producer更新途中のmanifest不一致を監査guardが検出して一度停止した。確定manifest受領後に最終版全体を再実行した。最終成功記録は `audit-normal.json`／`audit-optimized.json` で、内容は同一。

## 自作host負対照

`test_review.py` は30 tests、通常/OともPASS。producer既存testは最終版7 tests、通常/OともPASS。合計74 test executions。

- literalのcontrol境界、short全長、long inline全長・拡張長、重複copy、prefix途中停止、distance256/8192の正常・履歴不足、早期terminator、全位置の切断
- seed固定100合成stream、各streamの全長と部分prefixを別decoderと照合（各modeで200比較）
- 負length拒否、requireのO耐性、誤input hash拒否、誤出力先のwrite前拒否、signed branch/address、maskのany-bit条件
- EXE signal writer、scenario音声operand・case table・cleanupの4種類をメモリ内で合成変異させ、該当gateが拒否することを確認。深いgateに到達させるため当該test内だけhashをstub化し、原本は変更していない。

これらはhost decoder／validatorの負対照であり、原ゲームの入力対照runや音声抑止patchの試験ではない。汎用の不正EXE/SCE parser保証も含まない。

## 再実行

Recovery rootで:

- `python -B opening-telop/initial-review/audit_review.py`
- `python -B -O opening-telop/initial-review/audit_review.py --output audit-optimized.json`
- `python -B -m unittest discover -s opening-telop/initial-review -p test_review.py -v`
- `python -B -O -m unittest discover -s opening-telop/initial-review -p test_review.py -v`

数値・hash・自作source・testログのみを出力する。ROM、EXE、disc、BIOS、save、snapshot、画像、本文、音声、復号assetは含まない。次の自然実行は開始せず、この監査を閉じる。

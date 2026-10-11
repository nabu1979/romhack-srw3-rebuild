# flag68: archive block64 / entry2 の選択元

## 結果

従来の「block64 entry2 の52bytes先にflag68 setterがある」から、**そのblockとentryを選ぶ原consumer**まで接続できた。

- `BF/01 → 800BA2B0 → 800B2198` は `u8([8013BD3C]+0x12)` をblock selectorとして、file ID14のデータを `[8013BD40]` へ読み込む経路。
- filename tableのID14は `\THIRD\3_SCE.BIN`。selector64ならfile `98DD0..9BF48`、長さ `3178`。
- `80016FEB` の共通subroutineへ、selector64かつblock64読込済みで入ると、短い初期化列を経て `80016FF5` の `E8/FF02` が読込bufferのentry2を選び、`80016FF8` の `E8/FFFA` がそこへVMの実行pointerを移す。
- 原E8 handlerとresolverを原住所で実行した **6caseすべて一致**。実block64は私有copyで参照し、archive命令が実行される前に停止した。

state+12はここでは「selector」と呼ぶ。どの話・eventで64になるか、10段改造の物語上の解禁時点までは確定していない。

## 1. block選択と読込

原main VM table `8011DC08` のopcode **BF** は `800BA230` へ進み、subtable `80122B90` を使う。隣接するD0 subtableとは分ける。

- BF/00 (`800BA274`): 旧state+12を+13へ保存し、引数byteを+12へ設定。
- BF/01 (`800BA2B0`): state+12を `800B2198` へ渡す。
- `800B2198`: block値を8bit化し、file ID14、destination `[8013BD40]` を `80058FE8` へ渡す。
- filename consumer `8005931C` は `8011D138 + index*4` を参照。ID14 slot `8011D170` → `80010200` の上記path。

file14では `80058FE8` が8-byte header pairを読む。block nのheader slotを8nとすると、開始位置は `slot+u32(slot)`、終端は `slot+4+u32(slot+4)`。その差がread length。selector64の実数値は [loader-evidence.json](loader-evidence.json) に記録した。

このloaderにはI/O状態 `[80150D50]==2` とheader cache初期化が必要。今回の静的証拠はread要求へ渡す値までで、CD I/Oの完了を実行した試験ではない。原EXEのdata word `8013BD40` に格納された初期値は `8019141C`。後からの全書込み・buffer寿命は未確認。

**訂正（2026-10-11）:** 以前の「`800DFAB4` が `[8013BD40]=800D45C4` を初期化する」との説明を撤回する。`800DFA9C` のLUI a0,8016と符号付きBD40から、同store先は別slotの `8015BD40`。loader `800B21AC` が読む `8013BD40` とは一致しない。3つの代表addressをLUI/base/途中clobber検査で再計算した。この訂正はblock64の範囲・命令境界、loaderの読込元slot、人工bufferを使ったE8 handler6caseの観測結果には影響しない。詳細は[アドレス監査](../memory-layout/REPORT.md)。

## 2. entry2の選択と呼出し

opcode E8 → `800C02A8`。

1. 引数FF02の場合、high byteをstate+12に置き換え、low byte2で `[8013BD40]` の自己相対entryを `800697BC` により解決する。
2. 選択pointerを `80156488`、selector cacheを `801564A7` に保存し、6002を返す。この処理自体はarchiveを読み込まない。
3. 引数FFFAの場合、現在のVM引数pointer+2をreturn stack `80150D08` にpushし、depth `[8013BF98]` を増やし、選択pointerを `[8013BF78]` へ設定。F000を返す。
4. このcallは `[801564AC]` のbits8..11をclearする。FF02での選択はこのflagsを変えない。

block64ではentry2 slot=file `98DD8`、自己相対差 `E8D`、選択先=file `99C65`（block+E95）。従来の限定decoderで確認したD0/00/68はその52bytes先の `99C99`（block+EC9）。今回その既存decoderの範囲を広げていない。

## 3. 二つの局所script候補

### 80016D60の組

`80016D56` のBF/02がstate+12を `8015649C` へコピーし、続くF3は74との一致を判定。不一致なら `80016D69` へ飛ぶため、**selector64ではこのE8/FF02→FFFAの組を通らない**。一致側のC4/00/00はstate+10へ0を書くだけで、selectorや読込bufferを変えない。

74という値から別のarchive blockの有効性や総block数は判断しない。

### 80016FF5の組

原opcode06の局所callsite `80010BE4` は、引数pointer `80010BE5` にlittle-endian相対値 `6406` を加え、`80016FEB` へcallする。opcode06 handler `80069E40` のpush・相対加算・F000 returnを確認済み。

その呼出先からE8までの前置列は次の3命令。

| 所在 | 命令 | 主な書込み |
|---|---|---|
| 80016FEB | D0/03 | flag224..255、state+BC..BFをclear |
| 80016FF1 | C0/00 | unit buffer長さ0x4A0、state+34/+36/+38、state+10Aから長さ0x534を初期化 |
| 80016FF3 | BF/07 | gp+F0をclear |

元EXEのunit/state bufferは別領域で、これらのhelperはstate+12と `[8013BD40]` を保持する。したがって「selector64・block64読込済み・制御が16FEBへ入る」という前提なら、別のselector条件を挟まずFF02→FFFAへ進む。

`80010BE4` 自体へ至るstartup全体の到達性は未証明。近傍のbuiltin table entry8をこのsubroutineの確定callerとは扱わない。

## 4. 限定実行

[runtime結果](runtime/results/runtime.json) は6case。各caseで原E8 handlerをFF02/FFFAの2回、FF02内部の原resolverを1回実行した（handler計12回、内部resolver計6回）。case数は6として数える。

- 実block64を追加領域 `80170000` に私有copyし、BD40をそこへ向けた。選択先は `80170E95`。
- selector64固定で、旧cache 0/64/74/255、flagsの境界bit、return depth 0..4を変えた。
- 選択pointer、6002/F000、cache、VM pointer、return stack、flags bitclear、selectorとblock pointer保持を照合。
- 元payloadはbyte単位で不変。原関数の置換・stub化やbranch移設はない。追加harnessが関数return後に停止し、選択されたarchive命令を実行しない。
- OpenBIOSと既存Redux interpreterを使用。retail entry・retail BIOS・セーブ・disc I/Oは未使用。

初回は0.87秒、最大217664KiB。検証は `scripts/verify_runtime.py` で保存結果から独立再計算できる。

## 5. 再現と公開範囲

ローカル所持の原EXE/scenarioを引数に渡す。両方のSHA256を固定し、版違いは拒否する。

```sh
python scripts/inspect_loader.py BOOT.EXE 3_SCE.BIN
python scripts/inspect_entry_selector.py BOOT.EXE 3_SCE.BIN --output entry-replay.json
python scripts/verify_runtime.py runtime/results
```

実行試験は公開runtimeの3sourceを空の作業folderへコピーし、その中で次を実行する。既存resultsは上書きしない。

```sh
python build_probe.py BOOT.EXE 3_SCE.BIN private
python run_probe.py --redux-root /path/to/approved/redux/squashfs-root
```

公開は [publication_manifest.json](publication_manifest.json) のallowlistのみ。自作source、少量のdecoded numerical evidence、住所・hash・結果を含める。原EXE、archive/block私有copy、fixture EXE、decompile、font、画像、runtime作業folderは含めない。

未確認として残すのは、selector64のゲーム進行上の設定条件、callsiteへ至る全経路、read完了と実event到達、scenario名、flag68が後でclearされる可能性。これらを「第64話で解禁」等の結論に置き換えない。

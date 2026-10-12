# 第3次・第1話タイトルの制御境界と局所試作契約

## 結論

第3次の順序を保つ最小候補は、**既存title jobとsignal handshakeを残し、直前の独立背景作成だけを飛ばす、map描画bitを維持する、81/1Fのvoice enqueueだけを止める**3箇所・8 byteの変更である。配置をFと同じtitle前へ動かさない。

これは原EXEと既存snapshot/traceによる制御側の判定であり、パッチの実行合格ではない。背景resource・VRAM・CLUT・画面範囲の可否は別のasset検証と、次の第1話baseline/candidate 1 pairで確認する。原EXE、disc、既存snapshot/cardは変更していない。新規game run、install、外部書込みは行っていない。

## 1. mapを止めている境界

原EXE SHA-256は `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`。

- `80010C77`: 81/12/96。独立背景作成の呼出し。asset調査が同定した処理を、制御側ではこの呼出しだけを飛ばせる位置として扱う。
- `80010C7A`: 80/0A/00。map描画flag `801503D8` のbit0をclearする。
- `80010C87`: 一時title scriptへの既存call。
- `80010C8C`: titleからの元の復帰位置。80/0A/01でmap bit0をsetする。
- `80010C92`: 80/02/3F。既存の背景overlayを全36slot clearする。変更しない。

80/0Aのconsumer `80087898` はbit0だけをclear/set/toggleする。描画側 `80074F3C` がbit0をtestし、立っていれば `80075218` へ進む。title中の保存snapshot run04はflags=`081A`、すなわちbit0が落ちている。

mapbitだけを維持しても背景が見えるとは限らない。81/12/96は別の背景overlayを作るため、同時に局所skipが必要になる。前後の70/46・70/47はpalette/表示遷移であり、mapbit切替やvoice専用処理ではない。今回候補ではその処理も保持する。

### 古いoverlayを残さないための条件

screen overlayはbase `801579F8`、stride `12C`、各slotのenableはbyte `+12B` のbit0。run03の全36slotはoff、run04のtitleではslot0/1だけon、run05は全offを保存RAMで確認した。

80/02/3F→`80086D70` は全36slotのword `+128` のbit24をclearする。map初期化 `80085550` の終端 `80085C84..80085D04` にも全slot clearがある。一方、60/03は `04000000` を共用sound queueへ送る処理であり、overlayのclearではない。

新candidateでは、`80010C77` に到達した時点で `u8(80157B23)&1==0` と `u8(80157C4F)&1==0` を必須条件にする。違えば停止し、未知の古いoverlayを追加変更で消さない。既存traceにはこの瞬間のoverlay enable観測がないため、この入口条件は次pairで確定する。

## 2. title jobとVMの双方向同期

第3次にも76/00の描画jobがある。VM opcode位置 `801C1818` → handler `800DD214` → enqueue `8005F2B4`。data pointerはargument pointer＋8＋符号付き16-bit変位で計算され、`801C1832` になる。run04 snapshotのroot objectは `8018661C`、job PCは `801C19F8`。これは保存済みの実状態であり、新しい空き領域ではない。保存root PC `801C19F8` から終端 `801C1ADC` までは原consumerの命令長で36命令をwalkし、下記signal節点が引数中の偶然のbyte列でなく命令境界であることを確認した。

title後半の制御は以下で接続する。

| VM側 | job側 | 契約 |
|---|---|---|
| 69/14 at `801C1824` | F5/94 at `801C1AC6` | jobがsignal20をset。VMはtest後clearして次へ進む |
| 81/1F at `801C1826` | なし | title voice要求だけ |
| 62/01 at `801C1828` | なし | 共用sound queue/CD idleの3条件。削らない |
| 6A/15 at `801C182A` | F6/95 at `801C1AC8` | VMがsignal21をset。jobはtestして待ちを抜ける |
| 69/00 at `801C182C` | F5/80 at `801C1ADA` | job cleanup後にsignal0をset。VMはtest後clear |
| 70/47 at `801C182E`、08 at `801C1831` | FF at `801C1ADC` | 表示遷移と既存returnを完了する |

signal wordは `80153554`。indexは低5bitでmaskする。VM69はtest後clear、6Aはset。job F5は引数bit7によりset/clear、F6はbit7によって成立/不成立を待つ。F6は成立したbitを自動clearしない。

signal0を早く立てるだけでも不十分である。parent jobは `801C1ACA` でsignal4をclearし、`801C1ACC` のF0でcleanup child `801C1ADD` を生成する。childが `801C1B07` でsignal4をsetしてFFを実行し、parentの `801C1AD8` のF6/84が進んだ後にsignal0をsetする。FF consumer `80061C0C` はchild後処理とobject初期化に接続する。これらは今回保持する。

保存traceでは69/14解除後voice enqueueがf140、共用idleがf223、69/00解除後70/47 fetchがf274、局所return fetchがf290、元VM `80010C8C` fetchがf301である。**旧observerはjob interpreter内部を記録していない。各producer命令の正確なframeを実測したとの主張ではない。** 原consumer・job制御点・実snapshot・VM側traceを組み合わせた接続である。

## 3. voiceだけを除く最小機械語契約

81/1Fのhandler `800A5BDC..800A5C1C` は、selector→clip tableを読み、`0D017000 | clip` を作り、`800A5C08` で共用enqueue `80055410` を1回呼び、`v0=6001` で戻る。その他のnon-stack state/signal書込みはこの局所handlerにない。

候補はこのJALだけをNOPにする。delay slot `800A5C0C` のOR、ra restore、stack restore、6001を残す。6001はVM dispatcher `80069C48` によりargument pointerを1byte進め、次opcodeをfetchする契約である。handler全体の無条件return置換は使わない。

原EXEのaligned scanではhandlerへのdirect J/JALは0件、literal pointerは81 subtable1Fの `80122968` 1件だけだった。これは構築された間接pointerや別入力にaliasがないとの全域証明ではない。enqueue `80055410` 自体はsharedであり変更しない。

このNOPは全selectorの81/1Fに効く。最初の実測coverageは第1話だけであり、全話合格にはしない。voiceを除いたため62/01の終了が早まることはあり得るが、sound/CD idle判定、signal21送信、cleanup、returnはそのまま実行する。

## 4. 絞り込んだ候補1案

| 位置 | 変更する数値 | 効果 |
|---|---|---|
| `80010C77`、3 bytes | 既存81/12/96をopcode03・signed16変位2へ置換 | argument `80010C78`＋2=`80010C7A`。同じ長さの相対branchで背景作成だけを飛ばす |
| `80010C7C`、1 byte | 0→1 | 80/0Aでmapbitをsetしたままtitleへ入る |
| `800A5C08`、1 word | JAL word `0C015504`→0 | title voice要求のenqueueのみ除外 |

03 consumer `80069D60` は符号付き変位をargument pointerに加え、F000で通常fetchに戻る。call/return stackには触れない。合計8byte差であり、原素材に適用するものではなく、限定RAM-copy試作の候補を記述している。

保持するもの：mapの既存ロード、76/00、title用glyph/resource job、全signal待ち、62/01、70/46・47、既存return、E9の継続、title後の16生成/9既存配置、開始event・map loopの順。Fの配置前倒しはコピーしない。

## 5. 次の1pair入力・観測・停止

入力は、自然生成run03 final snapshot（SHA-256 `05e307abc3f75be17e2278b9c9c7280aaf2365f458ad91eaf782e50ad165dc22`）。selector1、VM argument `80016507` / opcodeD0、mapflags0804。既存run04 finalはtitle途中なので、入口変更を試す開始点としては遅い。

- baseline/candidateは同snapshot、同disc/BIOS/emulator、同controller schedule。元snapshot・cardは不変、新規専用出力/cardコピーを使う。
- restore後のcode/tableを原EXEに照合し、candidateだけ上記8bytesを変更する。変更した直後に書換え箇所以外のRAM差がないことを確認する。
- `80010C77` のoverlay-off条件を必須gateにする。
- VM title各境界、signal set/test/clear、root/child job終端、map flag/renderer、title専用enqueue有無を記録する。voice以外のsoundを止めていないことも比較する。
- baselineとcandidateの両方で、title復帰→生成16→既存9配置→開始event call→event return→最初のmap-loop setupの順を比較する。
- 開始event callは `80010CC8`→`8001710F`、returnは `80010CCD`。run05/06のstackに `80010CCD` / `80017115` が残っていることと整合する。
- 最初の84/00 setupはopcode `80010D02`、argument `80010D03`。次のVsyncで止める。`80010D10` の反復84/00と区別する。旧自然runはこの入口のframeを観測していないため、次pairで確定する。
- 84/00 consumer `8008881C` はcursor/scroll関連setupであり、唯一のhardware input許可flagとは呼ばない。loop到達だけで実入力応答まで合格としない。
- 原本hash変化、復帰/配置順・件数の違い、stage selector違い、signalが抜けない、想定外の描画/VRAM破損、戦闘/保存への進行で停止。loop未到達なら上限終了を成功扱いせず、原因だけ報告する。

### breakpointの注意

- job dispatcher `80060028` はJALR。job PCはa1、objectはs0を読む。a0は次のdelay slotで設定されるため、この位置のa0をobjectと決めつけない。F5/F6/FF handler入口ならa0=object、a1=job PC。
- 配置writer `800C73AC` と `800C61EC` はどちらも直前JAL `800A5C20` のdelay-slot SW。preでtarget=v1、value=v0、slot=s0&255を記録する。targetは `u32(8013BD28)+16*slot`。postはPC+4ではなくcallee入口 `800A5C20` でpending storeと照合する。これは配置処理末尾のflag書込みであり、unit identityや座標全体の代わりではない。

## 6. 再現・公開境界

`inspect_overlay_boundary.py` は原EXE、既存run03/04/05 snapshots、既存title resume traceだけを読み、制御・数値・hashを出す。通常Pythonと-Oで実入力reportがbyte一致し、9 synthetic testsが両方で合格した。snapshotのprotobuf境界、符号付き相対branch、signal節点、trace milestone欠損/重複/順序/時刻/placement破損をfail closedで検査する。新ゲーム実行テストではない。

```sh
PYTHONDONTWRITEBYTECODE=1 python inspect_overlay_boundary.py \
  --exe /path/to/private/boot.exe \
  --replay /path/to/private/natural-replay \
  --resume /path/to/private/title-resume \
  --output /path/to/new/control-evidence.json
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s . -p test_overlay_boundary.py
```

公開対象はallowlistの自作source・数値・hash・本報告だけ。原コード列の広範囲dump、ROM/画像/音声/台詞、snapshot/RAM/card、raw event、実際の私有絶対pathを含めない。全話・分岐・skip・save/load・実機・改造後互換性は未確認。

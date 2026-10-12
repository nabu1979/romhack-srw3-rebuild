# 話タイトル・会話枠の独立レビュー

## 結論

対象の公開候補各8ファイルについて、修正後の凍結版を再検査し **PASS**。新しいゲーム実行、install、ROM patch、repository/GitHubへの書込みはしていない。原画像・展開素材・RAM・snapshot・card・BIOS・discは公開候補に含めない。

### 話タイトル

- 元EXEのload baseから命令位置を計算し、3つの符号付き相対transfer、一時scriptの局所opcode、元VMのreturn stackを独立照合した。
- 5 snapshotのprotobuf memoryを別parserで読み、9 RAM sliceずつ、計45件が既存captureと一致。開始点のVM argument PCは `801C1825`、opcode `69`、return stack底は `80010C8C`。
- 既存画像はブリーフィング→先行するマップ背景→独立タイトルの順序に整合。表示したcontact sheetの代表3コマについて、元captureのRGB5値74,240画素ずつとの一致も確認した。
- 900-frame観測の全69 eventの順序、selector、cycle/frame、局所VM fetchを照合。f140音声要求、f223の共用sound/CD待ち成立、f274表示wait離脱、f290一時scriptのreturn opcode、f301元VM再開、f900終了を確認。配置writerは16件と9件。
- 62/01の条件はqueue count=0、CD pending=0、CD state=2。音声の実波形・発話終端・聴感の証拠にはしない。
- 原disc/CUE/BIOS/EXEの現hashが観測記録と一致し、今回のread-only検査前後も不変。開始snapshot、既存card副本、実行observerも一致。過去runの前後不変はrun記録による証拠であり、今回過去の実行を再試験したものではない。
- 入力解放命令/frame、他話数、Fの内部順序はこの成果の証明範囲外。新resume自体は操作可能状態まで進めていない。

### 会話枠

- 第3次template index4/5の自己相対table解決とFの対応templateを確認。上・下は位置とlayerが異なり、同じresource 0を使う。対応する第3次/Fの30-byte template 2組はそれぞれ一致する。
- 原圧縮dataを別実装で展開し、40×8 map、atlas、paletteのhashを照合。map→RAM 320セル、paletteのendian/bit15/透明slot変換→RAM 176 words、既存画面の外周RGB555 5,888画素が全一致した。
- resource/atlasのconsumer、F5 dispatch、tile低12bit・palette上4bit、nibble交換、CLUT変換、VRAM転送矩形を原命令から照合。VRAM矩形は両作とも `(960,256,64 words,112 rows)`。これはstatic consumerの確認であり、新しい動的VRAM traceの取得ではない。
- Fが使う23 tileは同indexの第3次画素と23/23不一致。使用する不透明15色も不一致。mapは290/320セルが異なる。
- さらにF mapを第3次atlas/CLUTで描いた場合と、F mapをF atlas/CLUTで描いた場合を比較。20,480画素中20,480、外周5,888中5,888が異なる。RGB555と独立した透過sentinelで比較し、F側の透過6画素を含む。Fの実行画面を比較したものではないが、mapだけの差替えでFの原枠を再現できないことを直接補強する。
- 他画面の共用atlas参照、未使用slot、palette共有、load寿命、副作用、上側handlerの実行、F実行時の描画は未確認。安全な移植の合格判定にはしない。

## 修正された指摘

1. title公開directoryの重複optimized副本をproducerが除外し、公開allowlistを8ファイルへ統一。
2. title検証器がidle値、f301復帰、f900最終完了、実行observerの同一性を明示gateするようproducerが修正。欠損・改変負対照を追加した。原観測の事実に訂正は生じていない。

修正後に通常/`-O`を再実行。titleは各10 tests、frameは各7 tests、独立reviewは各11 tests合格。producerの再生成evidenceは公開版とbyte一致し、両producerと独立reviewの通常/`-O`出力もbyte一致。実eventsをメモリ内で改変した9ケースをtitle検証器がすべて拒否した。

## 再現・公開契約

`review_boundaries.py` は全入力を明示CLIで受ける。必要な引数は `--exe --f-exe --f-scenario --ram --pixels --disc --cue --bios --replay --resume --title-public --frame-public --output`。workspace固有の親directory推定はない。replay配下の `runNN` / snapshot / sliceファイル名は既存captureの保存契約。

`python -B -m unittest discover -s . -p 'test_review*.py'` と同じcommandの `-O` 版で独立負対照を実行できる。実入力を用いるintegrationは元の私有資料が必要で、公開ファイルだけでは再実行できない。

公開候補は `publication_manifest.json` の7ファイルだけ。`private-work/`、中間再生成物、元資料は含めない。凍結されたproducerファイルの全hashは `review-evidence.json`、本reviewのhashは `SHA256SUMS.json` に記録した。

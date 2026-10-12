# F 第1話タイトル観測・最終独立レビュー

## 判定

**PASS（当該入力の第1話・1経路に限定）**。producer公開候補14ファイルの数値・source・hashと、既存の私有captureを独立に照合した。追加ゲーム実行、新規install、原入力・producer・repository変更はしていない。技術的な阻害点は見つからなかった。負対照ラベルの軽微な過大表現1件はproducerが文言だけ修正し、再凍結後に再監査した。

F SLPS-01727では、ブリーフィング後にmapをロードし、既存rosterの9機を配置してから、同じmap上に話タイトルを表示し、開始会話を経て操作loopへ進む。これは第3次の既存観測にあるtitle後の配置順と異なる。第3次側の旧報告にある「F未解析」は旧時点の状態であり、本報告が対象とするFの新観測を否定する記述ではない。

## 独立に確認した根拠

- 原BINを現在の全体hashと過去の復元identityに照合。BIN内のEXE/SCEDATAのsector extentをメモリ内だけで読み直し、既存の抽出入力と全byte一致。ゲームpayloadを新規成果物に保存していない。
- 全11runの記録済みobserver hashを、実sourceの5版およびSOURCE_VERSIONSのrun対応と照合。v1=run01–07、v2=run08、v3=run09、v4=run10、最終版=run11。runnerは第3次の既存runnerとbyte一致。
- 全runのcomplete、frames、timeoutなし、終端code 0、入力不変記録、controller履歴、snapshot lineage、restore pixel、空card不変を再検証。監査開始・終了でも原入力のhashは一致した。過去run中の不変はrunnerの前後hash記録に基づく。
- CPU実行PC（VM dispatchの観測点80068374）、script opcode位置、VM argument pointer（opcodeの1 byte後）を区別。F固有dispatch tableおよびconsumerを原EXEで読み、33個の追加独立instruction gateを確認した。
- 相対transferはargument pointer基準の符号付きoffsetとして計算し、80010A0F→800108FC、800108FE→80010906、80010909→801C0000を確認。16-bit分岐の符号拡張consumerも確認。
- 76/00のjob consumerはargument内の符号付き変位からjob data pointer 801C1790を作り、8005E258へ接続する。69/00はindexed signalのtest後にclearする。mapのbit0描画gateは別に存在する。
- CA/01のF側consumerは4-byte recordを進め、FFを終端とし、既存roster探索へ接続する。SCEDATAで9 records、画面では配置済み9機を確認した。これは配置writerを9回breakpoint観測したとの主張ではない。
- 私有PNG7枚を直接目視した。各PNGのRGBが元のRGB555 captureを変換した結果と全画素一致することも確認した。ブリーフィング、title前map、map上title、title消失後map、開始会話、移動範囲、操作loop停止画面を区別した。公開成果には画像も本文も含めない。

## 時系列と停止誤差

- run07 f1442: selector1 / map field27 / archive index26のmap load
- run08 f44: CA/01による既存9機配置、f103: event yield、f150: 配置済みmap
- run08 f266: title call、f322: 表示jobとsignal wait
- run08 f601: signal wait後のdelay、f621: 局所return、f631: 元scriptへ復帰
- run08 f791: 開始event継続、f1200: map上の会話
- run09 f942: 開始eventから復帰、f953: map command-loop setup
- run09のv3は停止条件にopcode位置80010A20を使い、記録のargument pointer80010A21との差で停止しなかった。1,500-frame上限で終了した事実を確認。入口停止の証拠には採用しない。通常Circle入力に応答する移動範囲表示の下流証拠としてのみ使用する。
- run10のv4は450-frame title再現のみで、その停止条件は発生していない。最終版run11はf953で正しいargument pointer80010A56を検出し、同frameの後続VM処理を含んで次のVsync f954で終了する。命令直前の凍結とは扱わない。

自然系列10,800 frames、部分再現1,404 frames、合計12,204 frames。実行wall timeは合計228.141061078004秒。1経路と2部分再現であり、11場面のcoverageではない。

## テストと破損負対照

producerの12 testsは通常Pythonと-Oで各12件合格。実入力validatorの通常/−O出力はbyte一致し、公開evidence.jsonともbyte一致した。

独立auditでは**67負対照**を通常/−Oで各67件実施し、全件拒否した。実入力は変更せず、メモリ内の写しまたはread代替だけを変えた。

- 11 milestonesそれぞれの欠落・重複・argument pointer破損・opcode破損: 44件
- 全11runの終端complete欠落: 11件
- 同frameの表示jobとwaitの順序反転: 1件
- full validatorへ渡すEXE、SCEDATA、event stream、observer、snapshot、空card、restore pixel、map/title pixelの破損、capture欠落、終端frame破損: 11件

元captureのhash pinがあるため、full validatorの破損はまず整合性gateで拒否されるものもある。milestone helperの44件と順序反転は、そのhash gateとは別にsemantic gateを直接試験した。独立auditの通常/−O reportもbyte一致した。

## 公開移設と再現CLI

14ファイルだけをreview内の仮配置 analysis/ps1-ui/f-title-reference/ にbyte不変で移し、下記と同型の明示CLIを実行した。移設後も公開evidence.jsonとbyte一致し、12 testsが合格した。private captureやROMを公開先へコピーしていない。

```sh
PYTHONDONTWRITEBYTECODE=1 python analysis/ps1-ui/f-title-reference/inspect_f_title.py \
  --exe /path/to/private/boot.exe \
  --scenario /path/to/private/SCEDATA.BIN \
  --captures /path/to/private/f-title-captures \
  --sources analysis/ps1-ui/f-title-reference \
  --output /path/to/new/report.json

PYTHONDONTWRITEBYTECODE=1 python -O analysis/ps1-ui/f-title-reference/inspect_f_title.py \
  --exe /path/to/private/boot.exe \
  --scenario /path/to/private/SCEDATA.BIN \
  --captures /path/to/private/f-title-captures \
  --sources analysis/ps1-ui/f-title-reference \
  --output /path/to/new/report-optimized.json

PYTHONDONTWRITEBYTECODE=1 python -m unittest discover \
  -s analysis/ps1-ui/f-title-reference -p test_f_title.py
```

sourcesは省略してもscript所在directoryが既定になる。ここで再現したのは**保存済み証拠の検証**であり、新規ゲームrunではない。run_phase.pyの通常実行は同じdirectoryのobserve_phase.luaを選ぶため、それを過去全runのobserverとして再解釈してはいけない。歴史的版を使う新runは、対応版を選ぶ別途の明示的な実行準備と許可が必要となる。

## 公開境界と未確認範囲

producer allowlistは正確に14ファイル、hash manifestは自身を除く13ファイルを網羅し一致。全公開ファイルはUTF-8 textで、ROM、画像、本文payload、音声、raw event、RAM、card、snapshot、私有絶対pathを含めない。producer側は14-file allowlistを維持する。独立review側は末尾の別allowlistの6ファイルだけを選ぶ。relocated directoryは監査用複製であり、review directory全体を再帰コピーしないこと。

画面同一性は選択領域のpixel一致と目視、map描画状態の継続、静的consumerを組み合わせた結論。GPU renderer内の動的breakpointは設けていない。84/00はcursor/scroll関連setupであり、hardware入力命令や唯一の入力許可flagとは認定しない。全話、別分岐、skip、save/load、実機、全sound経路、実音声内容、改造後互換性は未確認。81/1F局所未観測から無音や共用sound wait削除の安全性を導かない。本reviewはF準拠パッチの実装・互換性合格ではない。

## 再凍結の確認

validation.jsonの負対照ラベルを「Duplicate terminal marker / missing or incorrect initial restore marker」に限定した。実際の12 testsの内容を明確にする文言修正だけで、validator・observer・captureは不変。再凍結後も通常/−Oの独立67負対照と実入力validator、移設CLIを再実行しPASS。最終producer SHA256SUMS.jsonのSHA-256は `31781f2a1f57c05a614dde53ffc7b6f21cabe1512ade7db3af3fc77ec0a783f3`。最終監査reportはsealed-audit-normal.json / sealed-audit-optimized.jsonである。

## 独立reviewの公開allowlist

producerの14ファイルとは別に、次の6ファイルだけを公開候補とする。

1. REVIEW_ja.md
2. audit_f_reference.py
3. sealed-audit-normal.json
4. review-summary.json
5. publication_manifest.json
6. SHA256SUMS.json

全候補をUTF-8 textとして検査した。自作検証source、数値・hash・最小control factsと報告だけであり、原画像、音声、ROM、snapshot、raw event、RAM、card、本文payload、実際の私有絶対pathを含めない。最適化版の同一report、test log、古いreport、relocated中間複製は公開対象外。source内の一般的なpath-prefix文字列は私有path混入を検出するチェックであり、実入力の所在ではない。SHA256SUMS.jsonは自身を除く5ファイルを固定する。

独立auditは既存Python/Pillowを使用し、ゲームを起動しない。再現CLIの例:

```sh
PYTHONDONTWRITEBYTECODE=1 python analysis/ps1-ui/f-title-review/audit_f_reference.py \
  --public analysis/ps1-ui/f-title-reference \
  --captures /path/to/private/f-title-captures \
  --inputs /path/to/private/f-input-root \
  --prior /path/to/published/third-game-title \
  --output /path/to/new/independent-audit.json
```

inputsには以前の復元identity JSON、BIN/CUEおよびextracted入力、capturesには保存済み全11runが必要。priorには照合用の既存run_phase.pyが必要。これらの私有入力を公開候補へ含める意味ではない。上のpathは説明用placeholderである。

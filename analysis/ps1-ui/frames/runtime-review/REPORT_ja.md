# F風会話枠・保存runtime pairの独立監査

## 判定

**保存された1組のRAM表示試作は、独立検査で合格。producer解析器には受入条件の弱点がある。** この2点を分ける。disc常設patch、恒久free領域、実機、他場面、統合回帰の合格ではない。

追加game run、原入力・producer成果の編集、新install、外部書込みは行っていない。producer公開8fileを固定して読み、成功baseline/candidate各1runと旧guard停止各1runを監査。1,299入力fileの監査前後hashは一致した。

## rawから再計算した結果

- 別実装decoderで元SRW3/F EXEを読み直した。候補23tile・bank7・mapは元F参照に対応する。候補自身だけを外周の期待値にする循環検査を避けた。
- atlas注入は2回目loaderのf5660、post-decode `8006A354`。差分764bytesは旧bank7と元zero slot259..281だけ。header、aux512bytes、他489tile、他10bankは不変。元LoadImageのf5668転送448tileは期待値と全byte一致。起動時f1672転送は原版一致。
- mapはtemplate4が9回、5が7回。resource0、引数pointer、原点、buffer、post-decode PCをtraceと原templateで照合。各640bytes、合計RAM書込み11,004bytes。保存された実layer mapも一致。raw bank7はbit15=0、観測stateの加算値・extra-map gateはすべて0。
- 選択10,091eventsが同一。全11,807eventsも、明示されたmode・注入byte数だけを除いて一致した。入力30eventsは固定scheduleどおり。VM fetch2,733、return5,586、音/music関連13eventsも同一。これは音声波形の一致を示すものではない。
- primitive34,760件中24,520件は完全一致、10,240件は枠UV/CLUTのみ差分。位置・寸法・色・順序・caller・packet addressの差分なし。bank7 sprite数も10,240件。
- periodic117組にinitial/finalを加えた119組で、顔画素、active枠外画素、bank7以外のpaletteに差分なし。顔40×40、上下位置、double buffer、CLUT row490/491を生UIから照合。
- 8,192-byteの`.font` captureは119組同一だが、**全zero62組／nonzero57組**だった。zero同士の一致を文字表示の証拠にはしない。追加でactive文字領域（x56..311、各枠y+8..+55）のbank3非zero色画素を**baseline／候補のどちらかに現れたら必ず比較**し、93capture・182,005画素のRGB15差分0を確認。nonzero buffer57組と非枠primitiveの一致を併せた、この場面の文字保持証拠である。
- 両枠active89枚で上下各5,882 opaque画素、計1,046,996比較が元F参照のRGB15と一致。各枠6透明画素は除外。上枠のみの4枚も一致し、active外周全体では1,070,524比較・不一致0。代表f8880/f9540/f10200のhashもproducerと同一。
- raw UI flagとtrace stateから最初の両枠closeをf10202と再計算。finalはf10322、差120 VSync。その観測tailに再openや新しい押下なし。closeで素材を復元した証拠・主張はない。

## 受入gateと負対照

`audit_runtime.py`は全both-active外周captureの一致、顔画素差0、bank7外palette差0、文字色画素の両方向一致を必須にした。通常／`-O`の出力はbyte同一。既存synthetic12件・負対照18件を保持し、文字検査の追加後はsynthetic tests各14件、raw由来negative controls各20件が通った。

特に「良好1枚＋破壊88枚」「顔1画素破壊」「bank7外palette1byte破壊」「既存文字1画素変更」「文字色1画素追加」を拒否する。最後の2例により文字の消失だけでなく候補側だけの追加も検出する。baselineをF外周の負対照にすると上下各5,882画素すべて不一致になり、常時成功する検査ではない。

一方、`probe_producer_guards.py`で元fileを変えずRAM上だけに破壊を重ねると、元producer解析器は次を例外なく受け入れた。

1. 顔1画素差を集計しても失敗させない。
2. 壊れた外周captureを除外し、良好captureが1枚残れば成功する。1枚破壊／88枚破壊の両方で再現。

**今回の真正rawは厳格gateにも合格した。元producerの一般的なPASS判定だけを、今後の変更の合格根拠にはしない。** 本gate自体も、この固定pairの契約を検査するもので、未知場面や将来native実装の全体保証ではない。

## 追記evidenceと限界

producer再解析結果は公開evidenceのcoreと一致。解析器が生成しない追記`attempt_accounting`／`verification`は別扱いとした。旧2runは各rc3、f5660で2回目atlas acquisitionのobserver guard停止、台詞到達前。旧observer hash、元入力不変、成功2runの現runner/observer hashを照合し、保存された開始記録は合計4回。producer tests各9件と通常／`-O`再解析一致も再実行で確認した。

非対象map競合0はobserverの記録であり、非対象map全件を独立再集計できるraw一覧は出力されていない。全GPU/DMA writer、全memory write、全frameのcaptureもない。sourceで確認した注入範囲と保存snapshotを組み合わせた限定証拠であり、bank7やzero slotの恒久所有権、close後解放、他phaseの安全性は未立証。

## 再計算と公開範囲

private原入力を備えたROOTで実行する。出力は未存在の`frames/runtime-review/`配下を指定する。

```text
python -B frames/runtime-review/public/audit_runtime.py ROOT --output ROOT/frames/runtime-review/private/NEW.json
python -B -m unittest discover -s frames/runtime-review/public -p test_audit.py -v
python -B frames/runtime-review/public/probe_producer_guards.py ROOT --output ROOT/frames/runtime-review/private/NEW-GUARDS.json
```

公開は自作code/tests/report、数値・hashのみ。原素材、palette/map配列、画面、RAM、card、台詞、event/primitive列は含めない。外部公開操作は行っていない。

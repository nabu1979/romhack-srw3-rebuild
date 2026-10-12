# 会話枠・寿命の独立監査

判定: 限定した3点は確認できた。枠差替えは未実装。専用tile/CLUTの安全な所有と取得・復元hookは未立証のままとする。

- 原EXEを独自のbounded LZ decoderで再展開。Fが使う23 tileは全て同index元画素と異なり、各tileに他entryの参照がある。他70 entriesも各々その集合と交差する。71 entries / 70 records、63/69はalias。skip tile0や全zero例外はない。Fは21 tilesが64/64 opaque、残る2 tilesは61/64。各tileの参照数・distinct record数・opaque画素数もproducer結果と照合した。
- 保存済み原版snapshot観測1本、1922 VSync。template上f413/下f468、active初観測f414/f469。両close f1802、その後120 VSync。可視1388 VSyncのうちCLUT `(0,480,256,32)` 転送は1364回、全体1656回。24 VSyncは転送なしで「毎frame」ではない。
- LUI `0x8014` とsigned low `0xBD24=-17116` の加算先は `0x8013BD24`。原命令のload経路とcaptureのpalette RAMを照合した。row489の共通tableは16 banks、fontはbank3 / `0x7A43`。20 snapshotsのfont primitives 160箇所、32 active map、元176-word paletteを独立確認。顔領域の画素hashは下6種・上3種だが、fadeも含むため人物数ではない。顔pointer引数もIDとは扱わない。
- close後f1911の別LoadImage callは `(960,368,64,16)`。同page末尾64 tiles相当を永久freeとは扱えない。これはcall引数の実captureで、末尾転送payload/書込後VRAMのcaptureではない。

追加のmap契約: 原命令 `80070844..8007086C` はlayer low16加算後のcell bit15がsetなら `layer+0x1130` のextra mapへ、clearなら通常map `+0x870` へ書く。raw bank8以上（bank11を含む）はゼロ補正時にextra側へ向かう。`800713B4..800713C4` は `layer+0x1138` bit2が0ならextra描画をskipする。既存20 snapshots×2 layersでは全40回gateがclear、pointerは下 `0x801EF740` / 上 `0x801EEE80`。16-bank tableだけを根拠にbank11へdata-only追加可能とは判断できない。未使用logical bank0..7の再割当やcode変更案の安全性は今回証明していない。

VRAMだけのCLUT変更が次の通常転送で失われる、という判断は原命令・転送元/範囲からの推論。変更を注入して消失を実験した結果ではない。初期atlas uploadはsnapshot以前で未観測。全scene、raw GPU/DMA writer、queue消費、実機は未検証。

原disc・snapshot・旧cardsの現在hashはrun開始時記録と一致し、runnerにも前後不変記録がある。実行Luaは記録hashと一致し、snapshot復元/操作入力/読取/観測以外のPC・GPR・RAM書換えを行っていない。監査では新game run・install・外部書込を行わず、原本を変更していない。公開runnerのhash/schedule gateは事後追加・未再実行というproducer開示も確認した。

## 検証範囲

1. `audit_boundary.py --root WORKSPACE --producer-result PRODUCER/evidence.json --output NEW_JSON` はprivate原本と保存rawから独立再計算する。通常/`-O`同一。producer sealed解析のraw再計算も通常/`-O`で公開evidenceと一致。producer 9 tests、独自13 testsは両modeで通過。
2. `audit_boundary.py --public-only audit.json --producer-result PRODUCER/evidence.json` は公開数値の整合確認のみ。raw再検証とは別物。rawを含まないコピーでも実施した。
3. producerの9-file allowlistと8 hashesを確認。監査候補は自作code/tests、単一小数値結果、本report、manifest/hashのみ。元画素・palette/map列・イベント列・RAM・snapshotは含めない。

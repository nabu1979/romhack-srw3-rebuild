# 冷凍ビームの対象候補判定0098C7

2026-10-13。前段[場面条件](../mazinger-scene-conditions/README.md)で残したcalleeを、SFC初期マジンガーZ（robot36 / pilot45 / weapon34 / 装備slot4）に限って確認した。原表・原命令のread-only静的確認と自作host試験。ゲーム/原CPUは新実行していない。元データや既存adapterは変更していない。

## 結論

冷凍ビームは通常の対象候補列挙へ入る。存在field、除外bit、関係mask、距離、対象category maskを通った候補が1件以上あればcarry clear、0件ならsetで選択側の拒否へ戻る。距離の上限は原表の1。適合する相手が存在するかの判定であり、既に選んだ特定相手の確定や、武器の全使用資格をこれだけで証明しない。

未解明だったcalleeのこの枝は具体化できた。残る自然入力は、実list所属、自然現在EN、source/targetの各field、実際の対象受理である。保存された97件のrun manifestは全てPS1入力だった。SFC自然ENの保存観測は見つからず、PS1の175を代用しない。[一入力観測計画](observation-plan.json)へ必要値を絞った。

## 対象経路と入力

- 既知cache複写: record+0/+1→7F7C20、+4/+5→7F7C40、+10/+11→7F7CA0。今回の原表値はrecord0=0、record4=1、最後のword=01C4。
- 0098C7はM16で7F7C1F+選択cache indexを読む。この非整列wordの**上位byteがrecord0**。0なのでBITのNはclearとなり、直前のcache byteの値に依存せず009915通常枝へ進む。特殊武器側のjump-table分岐は追わない。
- source unit byte indexは0E82。1506+indexは既存配置資料で座標low/high byteとの接続が確認済み。1487+indexを左shiftし01C0でmaskした値を、相手の1306と照合する。関係bitsの画面上の名称は今回決めない。
- 候補byte indexは0,2,...126。1586 word非zero、1306 bit4000が0、`(1306 xor01C0) & ((source1487<<1)&01C0)` が非zeroの候補だけ次へ進む。存在/除外fieldのUI名称や全producerは追わない。
- 距離helper0090BEは両座標byteの絶対差を8bitで加算し、結果をzero-extendする。**D=0（binary arithmetic）前提**。冷凍ビームは結果<=1が必要。この枝に明示的な最小距離checkはない。合計256のwrap等は原処理の境界回帰として残すが、自然到達・不具合認定・採用仕様にはしない。
- 相手1307 low byte &0Eをmask tableのbyte offsetに使う。0E9B low byteが3なら非zero offsetを6へ変える。既知5wordはoffset0/2/4/6/8に7000/0E00/01C0/0038/0007。武器mask01C4が交差するのは4/8だけ。selector3の条件下ではこの武器maskは全て不交差となる。既存第1話metadataのtileset selectorは2だが、選択時の自然0E9Bを観測したとは扱わない。
- 原mask selector0A/0C/0Eは正規化されなければ今回5word範囲外。どの実状態で発生するか・以後を解析せず、host側はunknownとする。区分を空/陸/海/宇宙等へ未確認で割り当てない。

M16/X16は既得selectorからの継承前提。D=0はこのcallee内にCLDがあるという主張ではない。bank/context、runtime index、cacheが当該weaponのものと一致することは自然観測で要確認。

## 副作用と判定の所有

通常loopは最初の候補で終了せず全64候補を走査し、通ったunit byte indexを7F7D00から詰めて書く。選択cache index Xを復元してcarryを返す。この範囲で結果数/sentinelの別field保存やvector残存tail clearは見つからない。自作modelはゲームmemoryへ書かず、新しいtupleだけを返す。後続未知selectorがあると、既知適合候補があっても全loopのcarry再現はunknownに保つ。

確認した通常枝と直接helperにはEN/弾数/HPの消費writerがない。これを上位呼出全体の副作用なしとは拡張しない。上位の資源gateは既存根拠でcurrentEN>=5、既知弾数/threshold gateは今回武器で迂回するが、実currentENとlist所属はまだ未観測である。

## 有限な範囲

解釈対象は通常callee0098C7..009934、直接helper0099EF..009A40、距離helper0090BE..0090DFと5word mask table、および既得cache複写。特殊武器枝、前段009746の新解析、全target category producer、全map/全weaponは対象外。原game/CPU実行、RAM変更、TIM/parser/helper配置/native skipの停止範囲への接続は0。

これは観測用のhost raw-field projectionであり、汎用使用資格adapterやnative製品codeではない。未知値を埋めたり、既存EN adapterのUNKNOWN条件を解除したりしない。

## 再現と検査

```
export FREEZE_REPO=/path/to/repo
export SFC_ROM=/path/to/owned-exact.sfc
python -B selection.py --repo "$FREEZE_REPO" --rom "$SFC_ROM" --output recheck.json
python -B -m unittest -v test_selection
python -B -O -m unittest -v test_selection
```

CLIはこのmodule directory内の新規出力だけを許可し、原本alias/既存fileを上書きしない。元ROMを同梱しない。実原本を指定しない場合はその1testをskipする。19 testsは静的抽出とhost回帰であり、原命令の独立実行19件ではない。詳細はvalidation.json。今回の自然観測計画は後続工程であり、本commitの結果に先取りしない。

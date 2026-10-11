# 通常戦闘1回の独立・読み取り専用検証

## 結論

観測された1戦闘（攻撃と反撃）について、結果 `+4/+2` の生成、通常 enqueue、表示残量と表示 HP の減少、最後の raw HP commit の順序が成立する。各対象の HP を変化させた commit は、この戦闘の観測区間では各1回だった。

これは全戦闘・全実行経路の exactly-once 保証ではない。「全 CPU/DMA writer に after がある」「通知なしなら、あらゆる経路で変更なし」とは結論しない。

追加のゲーム実行、メモリ変更、既存 save 変更、Git 書込みは行わなかった。生成物は本検証フォルダだけである。

## 独立に確認した数値

| 項目 | 検証結果 |
|---|---:|
| 保存済み slice | 31 |
| 実 snapshot SHA 接続 | 30/30 |
| 実 2 MiB RAM の境界 byte 一致 | 30/30 |
| 本監査で読み取った入力の前後 SHA 一致 | 311/311 |
| 公開数値と元ログの一致 | 合格 |
| CPU store 再構成と一致した state sample | 2,238 |
| 5つの既存静的コード範囲と RAM の SHA 一致 | 310/310 |
| 全 write 通知 | 802、全件 `Lua Breakpoint` |
| DMA 通知 | 0 |
| 即時 successor での after pair | 548 |
| 即時 after のない通知 | 254 |
| 公開された必須意味フィールドの write / after | 144/144 |
| 通常 enqueue | 2 |
| 表示残量の消費 / 表示 HP store | 42/42 |
| この戦闘の raw HP 変化 commit | 2、各対象1回 |

元 media / BIOS / 入力 save の不変は runner の `inputs_unchanged` と入力 SHA 記録に基づく。本監査が独立に再ハッシュした不変性は、観測ログ・RAM・snapshot・metadata・生成カード・observer の311ファイルである。31 slice × 2枚の生成カードも各入力カードの SHA と一致した。元 media 自体の独立した二時点監査を追加実施した、とは主張しない。

## 結果ごとの時系列

| 結果 | result0 | result1 |
|---|---|---|
| result address | `8013C110` | `8013C108` |
| flags | `0003` | `0002` |
| damage | 336 | 326 |
| 表示 descriptor | `8015D948` | `8015A428` |
| 初期 HP → 最終 HP | 900 → 564 | 800 → 474 |
| 対象 raw row | 9 | 22 |
| raw HP address | `8019AD4C` | `8019AED2` |
| result +4, +2 の生成 | battle24 frame32 | battle24 frame32 |
| 通常 queue 加算 | battle26 frame284 seq204 | battle29 frame116 seq113 |
| 最初の表示 HP store | battle26 frame284 seq216 | battle29 frame116 seq125 |
| 最後の表示 HP store | battle27 frame24 seq133 | battle29 frame156 seq330 |
| raw HP store | battle31 frame185 seq9 | battle31 frame185 seq14 |

frame は slice 内番号、seq も slice 内番号である。slice 間の全 RAM 一致を確認して連結しており、battle27 frame0 の表示処理を別戦闘や再適用と数えていない。

- producer は `80095758` の `+4` store、`8009575C` の `+2` store の順で、それぞれ実 after 値を確認した。
- 初期 descriptor HP は `80094E14` の source HP と after 値で確認した。result0 の対象 descriptor 初期化は result0 生成の後に来るため、「全 descriptor の初期化が全 damage 生成より前」という余計な順序は主張しない。どちらも表示開始前に初期化される。
- 各通常 enqueue は残り回数1の経路だった。`+4` は damage → 0、共有残量は 0 → damage、`+2` は damage を保持した。
- 各結果21段階ずつ、`step = max(残量 >> 2, 1)` を満たし、残量と表示 HP が同じ step ずつ減った。総減少は336 / 326、残量は各0へ到達した。
- `800D0CE0` は jump delay slot。42件すべての実 after PC は `800D0CE8` であり、`800D0CE4` ではない。
- raw commit の result `+2` 読み、stack 上の byte index、live raw pointer `8019AC28 + index * 1E`、負の差分、`80095A64` の前後値、after `80095A68` を連結した。
- battle24 開始から表示終了まで、対象 row9/22 に write 通知はない。各 slice の初期・最終 raw HP も900/800のままで、battle31の2 storeで初めて564/474になった。表示更新が raw HP を同時に減らした証拠はない。

## 256候補 watch と after 不足の分類

256候補は byte index の数値範囲であり、256個の有効 raw row を意味しない。既存の正確なビルドの extent 根拠に沿って、row0–115 と row116以後を分離した。

- raw candidate 通知627件のうち、116-row extent 内は27件、外は600件。
- extent 内27件は、battle06の別イベント3件、battle12の同値 store22件、battle31の今回の commit2件。全27件に即時 after がある。
- battle12には対象 row9/22への同値 store も各1回ある。全31 sliceを通じて「writer自体が各1回」と書くのは誤り。今回の戦闘での HP 変化 commit 各1回とは区別する。
- 即時 after 不足254件のうち250件は extent 外の候補通知である。PC `80076C44` 72件、`80076C80` 72件、`BFC09114` 106件。
- 残り4件は、side flag `80151450` への `80094BE0` 1件、queue 隣接制御 byte `80157433` への `800D7574` 1件、`80157430` への `800D7C0C` 2件。表示残量の halfword `80157428` とは別フィールドである。

全548 after pairについて、PC・EA・access幅・同一frame・命令が指定する register 値と実 after bytes の整合性を確認した。SB/SH/SWに加えて、保守的に4 byte範囲を通知するSWL/SWRの実部分更新も復号した。即時 afterがない4つの制御 storeを、即時 after成功件数に含めていない。

## absorption entry の扱い

`800DBC5C` の entry は2回観測される。各 selected result の flag `0x0400` は0である。resident codeの既存静的範囲 SHA と、`800DBC88` のmask、`800DBC8C` からreturnへのguardを確認した。leaf内の `+4` clear / queue加算writerは0件だった。

したがって「吸収entryが呼ばれない」は誤りであり、「吸収entryは両側で呼ばれるが、観測flagsではguardで無処理となる経路と整合し、通常enqueueとは別」が適切である。吸収版HP加算や撃墜zero経路を今回の成功根拠に混ぜていない。

## 完了と証明限界

battle31の最終 private image を目視し、戦闘アニメーションから宇宙マップ表示へ戻っていることを確認した。PNGは320×232の保存済み16-bit pixel captureとRGB変換後全pixel一致した。画像は公開数値には含めない。新しい入力で player control の可用性を追加試験したわけではない。

既存 observer API 監査は CPU debug interpreter と代表DMA通知経路の根拠であり、全DMA・全backendの網羅監査ではない。host memcpy / snapshot復元には通常write通知がない。今回の復元境界は全RAMで照合したが、未知の未計測経路による一時的変更まで排除できない。

公開 validator は公開されたhash宣言・数値を検証する。private validatorは実ファイルのhash・bytes・公開数値への射影まで検証する。この2つの保証を混同しない。最終的な限定結論は「このobserverと境界照合で観測した1戦闘では、表示drain完了後にraw HPが各1回commitされた」である。

## 再検証

公開データだけ:

```sh
python -B verify_public_evidence.py /path/to/evidence
python -B test_public_evidence.py /path/to/evidence -v
python -B -O test_public_evidence.py /path/to/evidence -v
```

private captureを所有する環境での読み取り専用再検証:

```sh
python -B verify_private_capture.py /path/to/private /path/to/evidence --observer /path/to/observe_battle.lua
```

標準出力は数値・hash・分類だけである。`--output`を使う場合は入力dir外の新規ファイルを指定する。既存ファイルは置換しない。25 testは通常 / `-O` の両方で合格した。20個の改変負対照、4個のstore復号試験、1個の正常caseを含み、重要gateにPython `assert`は使っていない。

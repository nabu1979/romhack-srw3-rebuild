# native索引cache RAM差分分類：準備結果

## 状態

分類器と既存source根拠の再利用準備まで完了。成功したcontrol/candidateの同じ7境界が揃っていないため、native実RAMの再分類は未実施であり、集計値や同等性判定は生成していない。

実行担当から、candidate-05に続きcandidate-06もtarget window到達前に停止し、どちらも7境界pairが不成立との通知を受けた。fresh06ではcontrol-06は成功したが、candidate-06はframe5477で停止した。helper entryへのIRQ読取4 bytesを正確に認めた後、想定BIOS return経路が観測されないまま同entryに復帰し、pending IRQ判定で拒否された。別復帰経路はread-onlyで切分け中であり、この通知をnative成功や安全性の証明として扱わない。本分類作業からのemulator起動、媒体変更、入力書込みは0。

## 確認できたこと

- 旧分類の24 source witnessは、native control/candidateの両build EXEでhash一致。実行後RAMに対するsource一致は、成功pairが未成立のため未確認。
- hook対象は11語、範囲として44 bytes。実変更は40 bytes。EXE headerの実変更4 bytesと合わせて、append前の変更44 bytesを構成する。
- native予約2048 bytesは、metadata64、helper1832、padding88、tail64。これらは所有範囲の大きさであり、実RAMのchanged-byte数ではない。
- 既存の通常Python／最適化実行の結果は、各12 tests中11成功、実pair再現test1件skip。今回の状態更新では再実行していない。

## 用意した分類器

`classify_native_differences.py` は、完成済みnative比較の全RAM差分数・元category別集計・RAM/trace hashを再検証する。既存のGPU software queue、sound、clock、palette、library/main stack、random/frame所有根拠を再利用し、native固有領域を保持したまま元categoryから再分類への集計を出す。

全差分は保持する。GPU queue空判定、callback型、frame/VBlank差、low-RAM相関、palette循環関係は各境界で再検査し、旧runと関係が一致しなくても差分を正規化・除外しない。frame/VBlank差の定数offsetが見つかっても、初期化epochが原因だとは自動的に断定しない。

音声PCM/位相、stackのlive/dead、random/frame値の下流効果、heap中の未説明値は、所有範囲が分かっただけでは安全としない。空のsoftware queueもGPU/DMA完了や画面一致を意味しない。

## 公開境界と未完了事項

公開物は自作code、集計、hash、本文のみ。具体address、元game値、trace rows、per-address差分はprivateに限定する設計。

未完了は、同じ7境界での分類合計一致、実RAM上のsource根拠再検証、残存heap/otherの実測内訳。今回これらを推定で埋めていない。

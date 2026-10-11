# 表示levelの±1補正ではなく、成長基準の差

両版で通常の内部levelとUIへ出力する数字は同値。SFC側の表示levelに1を足してPS1のlevelへ渡す、といった番号変換の根拠はない。

| 検査 | SFC | PS1単品 |
|---|---|---|
| 内部1の数字表示 | 1 | 1 |
| 内部2の数字表示 | 2 | 2 |
| 確認済み成長routineが表示level Lに対して積む増分 | L項 | L−1項（L>=1） |
| 原命令の数字出力境界試験 | 8case | 12case |

SFCはroster word上位byte→成長step→作業level→UI十進変換→数字glyphまで確認した。原Amuro ID3のlevel1は、操縦36/命中59/攻撃18/反応62/SP72となり、数字「1」を出力する。PS1はraw/effective pilot+2→UI consumer→formatter→digit/ring出力を確認した。

ここでいう「SFCのbaseはstep0側、PS1のbaseはlevel1側」は、成長routineの算術的な基準点の説明である。SFCでlevel0が通常プレイ可能、PS1の100以上が到達可能と主張するものではない。SFC rosterのbit7付きbyteには別flag用途があり、任意の生byteを通常levelとして一般化しない。

## 方式ごとの意味

実装方式は未決。SFC仕様を維持する場合の候補としては:

- SFCの増分累積規則を実装するなら、表示level Lに対するL項という意味をそのまま使う。
- 既存PS1のL−1累積を利用するなら、baseと増分列を変換する可能性がある。level番号そのものをずらすこととは分ける。ただし能力名の対応、cap、特殊加算、全tableの範囲も別途合わせる必要がある。

どちらかを採用したり、ゲームdataを書き換えたりした成果ではない。経験値からlevelを更新する処理、最大level、保存/再開の全経路は未検証。SFCの通常SRAMへのroster無変換copyは静的に確認したが、両版saveの相互変換を作ったわけではない。

詳細・再現:
- [SFCの保存/作業/表示level](../sfc/level-display/REPORT_ja.md)
- [PS1の表示consumerと数字出力](../ps1/level-display/REPORT.md)
- [方式候補と判断条件](IMPLEMENTATION_COST_AND_GATES.md)

# native索引cache A/B：全RAM差分の所有者再分類

## 結論

成功したcontrol-07/candidate-07の同じ7境界をread-onlyで再解析した。全差分1,963–2,877 bytesを一切除外せず、元native analyzerの各category別集計まで完全一致で再現した。既存24 source witnessは原EXE、両build EXE、14 RAMでhash一致。新しいemulator起動、媒体変更、入力書込みは0。

所有者の一部を具体化できたが、全RAM同一・全gameplay同等・画面/音声同等という結論ではない。

## 7境界の全数集計

nativeはhook・予約領域の実変更bytes。paletteは既知source bankと派生bankの合計。stackはnative追加frame・library・既存main領域の合計で、live/deadや無害性は未証明。「残余」はclock相関値、random/frame値、CD destination内差分、未分類heap/otherを含む。

| 境界 | 全差分 | native | GPU queue | sound | clock | palette | stack | 残余 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| background-entry | 1963 | 1249 | 475 | 139 | 11 | 30 | 25 | 34 |
| before-title | 2046 | 1248 | 533 | 135 | 12 | 60 | 23 | 35 |
| title-return | 2363 | 1248 | 822 | 97 | 16 | 60 | 81 | 39 |
| event-call | 2246 | 1248 | 764 | 99 | 16 | 60 | 16 | 43 |
| event-return | 2877 | 1248 | 1006 | 360 | 14 | 30 | 107 | 112 |
| loop-setup | 2849 | 1248 | 988 | 362 | 14 | 30 | 109 | 98 |
| final | 2775 | 1248 | 988 | 362 | 14 | 30 | 69 | 64 |

非重複の詳細binと元分類からの遷移はevidence.json。各行の全数一致を自動検査している。

## native固有の差

- hook対象は11語=44 bytes。そのうちRAM実変更40 bytesが全境界で一致する。EXE headerの実変更4 bytesは別枠で、append前の変更44 bytesと混同しない。
- 予約2048 bytesはmetadata64、helper1832、padding88、tail64。実RAM差はmetadata43–44 bytes、helper1165 bytes、padding/tailは0。helper hash、padding/tailのzero維持を全境界で検査した。
- candidateのheap基点は2048 bytes増加、sizeは同量減少し、末端は一致する。control側は元heap、candidate側はnative専用領域であり、予約範囲の大きさと実差分数を分けて記録した。

## 既存根拠の再利用と限界

- GPU queue：475–1006 bytes。全境界で各runのread/write cursorが一致し、全slotのcallbackはsource同定済みの2種類のみ。空queueの残留内容として説明できる。GPU/DMA完了、同じ描画履歴、pixel一致は証明しない。
- sound：97–362 bytes。voice records、SPU register shadows、関連working stateの所有根拠を再利用。実際の音声生成状態を含むため、単なるphase差やPCM/聴感同等とは断定しない。
- clock：11–16 bytes。観測frame差は前半48・後半80、VBlank word差は49・81。全7境界で「frame差−VBlank差=-1」を観測した。差を正規化しておらず、初期化epochが原因との証明はない。low-RAM wordは双方でVBlankと一致するがproducerは未追跡。
- palette：source bankの30-byte差は前半4境界だけ。既存fade modelが同定した派生palette平面の対応30 bytesは後続6境界で異なり、従来のheap未分類から独立binへ移した。双方とも3組×5色の組内循環関係を全境界で再検査した。source側が一致する後半でも派生側の差は残り、更新時点や画面の同等性は証明しない。
- stack：native追加frame4–61 bytes、library4–58 bytes、既存main4–43 bytes。membershipと登録topの検証までで、全writer、checkpoint時点のliveness、下流の無害性は未証明。
- random/frame：全7境界で2–3 bytesが異なる。既存sourceで累積値のproducerは分かるが、下流への影響は未解決。

## 残る未説明部分

再分類後もother20–97 bytes、heap5–11 bytes、CD destination内6 bytesが残る。heap基点変更や近隣の既知ownerだけを理由に、これらをallocator metadataや安全な残骸とはみなしていない。event-callのmetadataではpad_heldも異なる。上記の未分類数だけを「未解決の全量」と解釈してはいけない。

## RAM末尾stack範囲の訂正

元native analyzerはstart/end双方をmaskしており、記録された24-byte stack範囲のexclusive endがRAM末尾ちょうどの場合、endが0となって空範囲になる。元の分類結果は改変せず、その挙動を再現した上で、再分類側だけ正しいexclusive endを使用した。

この24 bytesには7境界とも変更byteがなく、今回の分類countへの影響は0 bytes。通常範囲、末尾ちょうど、実wrap拒否を負対照込みでtestした。未知範囲を推定補完していない。

## 検証と公開境界

通常Python／-Oとも15 tests成功、skip0。実pairのaggregate完全再現、control/candidate入替拒否、全数保持、範囲重複・不正範囲拒否、関係不一致を捨てない動作、末尾stack境界を含む。

公開物は自作code・集計・hash・本文のみ。具体address、元game bytes、trace rows、per-address値はprivateに保持した。分類は安全maskではなく、source根拠と実測された関係の範囲だけを示す。元freeze07、analyzer、comparison-07、媒体とRAM入力は変更していない。

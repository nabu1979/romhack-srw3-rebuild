# 到達検査の失敗履歴と凍結source

この記録は最初のmapより前で停止した有限診断である。native戦闘成功とは数えない。

- reach-01: JSON経由で住所キーが文字列へ変わり、元entry前の元命令照合で停止。patch公開0、97入力不変。2個のword住所と69個のrecord住所だけを正規化し、未知key・範囲・重複・Lua実predicateの負対照を追加した。
- reach-02: 正当な非owner DMAを全件出力したため記録が過大になった。上限処理にも再帰終了の欠陥が見つかり、上限前の5924更新で制御中断、exit130。成功runを作っていない。DMAの全判定を保ったまま成功側を集約し、再帰しない緊急停止を自作host試験で検証した。
- reach-03: 同じ媒体・原経路で9095更新に原decoderのowner書込みを検出。停止は正しかったが詳細住所の取得前だったため、許可条件を変えず、書込み前captureだけを加えた。
- reach-04: 同じ9095更新・5,133,654,851 cyclesで同じ原命令を実行前停止。既存bounded decoderと未変更assetの照合により、176,512 B展開の末尾380 Bがhelperと重なることを確定。現配置を棄却した。詳細はREPORT_ja.mdと集約JSONを参照。

修正済みの実行前host検査は、GC後の全147 handle保持、実predicate正負対照、callback順序、強制cap停止、1000件の正当DMA集約とowner侵入拒否を含む。各検査はguest cycles 0の構成検査であり、ゲーム動作の代替にはならない。

source/は診断時の自作source凍結版。旧配置の固定値、private入力を要する当時の相対path、当時の未完了branch比較も保存している。単独で実行可能な製品ではなく、新配置版として使ってはならない。原媒体・同一版runtime/BIOS・private captureと当時の作業配置を復元し、各pinが一致するときだけ同じ解析条件となる。Python sourceは構文検査済み。repoのみでゲーム実行・診断の再現が完了するとは主張しない。

raw RAM、snapshot、個別dynamic trace、75件の個別k0比較はprivate作業領域に保持する。repoは自作source、範囲・件数等の集約、hashのみ。既に除外された詳細資料を形式変更して転載していない。

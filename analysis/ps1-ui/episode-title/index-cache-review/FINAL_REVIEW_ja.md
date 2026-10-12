# 64B索引cache prototype：独立最終レビュー

## 結論

今回のsceneに限るhost-script prototypeのA/B契約は通過した。対象headerを3回省略し、読込中心区間は377→329VSync、48VSync短縮。native helperの実装・配置・実行コストを含む比較は未実施。

## 独立確認

- 64Bのheap-head予約は、元命令のbase＋64B／size−64Bで上端とalignment剰余を維持。原命令計算・pair読み出し18ケースを検査
- 179・180・181のasync hitが各1回。元wrapperのbyte読み出しは計24Bで、table pointerは各1load直後に元へ復帰
- 控えのheader4→1回。読込中心区間のCD要求14→11件、93→90sector。省略3header以外の要求範囲・順序は一致
- 全load-windowは539→491VSync、304,124,422→277,033,345 guest cycles。後続の音声待ち部分は両方162VSync
- 12decode出力、計277,353Bが全byte一致。元VM/音声commandの順序、BGM dispatchと観測state、25unit配置が一致
- 4つのsemantic checkpointでgameplay RAM各7,656Bが一致
- 予約arenaへの監視対象外来writeは0。startup命令・table・arenaのcleanupを終端RAMから確認
- 最終凍結helperのhost-only mockは51件合格。未完了MDEC transaction、範囲・caller・順序違反、pointer lease、無効化・cleanup失敗を含む
- 全保護入力・凍結source・card複製を照合。レビュー側はemulator起動0回

## 差分と限界

全RAMは一致しない。7境界で675〜1,524B差がある。arena、checked gameplay、今回観測したCD/decode destinationに差はなく、残りはloaded-image、stack領域、その他未分類として全件を残した。範囲への所属は原因説明や安全判定ではない。

説明できた具体的な差はevent-call時のpad_held。controlは0、candidateは32で、同じ80frame周期入力のreleased/held位相に対応する1byte差をRAMでも確認した。他のRAM差の原因は未解決であり、安全確認済みとは扱わない。最終maploop＋1VSyncでは両方pad_pressed/held=0。

最終到達は80frame早いが、後続入力待ちの位相が混ざるためcacheの速度値には使わない。比較用の入力は共通観測区間で同じframeに発行されている。

音声は両条件のcaptureを保持し、command/state一致まで確認した。sample完全一致・試聴上の同一性は主張しない。

## 実験履歴

総起動は4回。最初の2回はcontrolがMDEC guardで停止し、それぞれcandidate未起動。失敗runとsourceは保存した。固定table転送を完了transaction単位で限定許可した第3版で、control/candidateが各1回、指定の最初のmaploop＋1VSyncまで到達した。

MDECの許可は既知の表示初期化callerからのcommand4→6、各128Bの固定tableに限る。decode command3、DMA1、新しいownerを一般に許可したものではない。

## 今回完了していないこと

host側guard/copyはguest命令時間を消費しないため、この測定はnative実装のoverheadを含まない。同期hitの動的実測、全scene・save/load/reset互換性、全RAM差の原因、実機での安全性や速度は未確認。これらは別の設計・検証として扱う。

再検査の入口はcompleted-pair-review.jsonとreview_completed_pair.py。最終51mockはtest_runtime_transaction_mock.lua、原命令の独立計算はreview_source_contract.py。公開資料は集計と自作検査だけで、原binary・RAM・全trace/call行・音声などは含めない。

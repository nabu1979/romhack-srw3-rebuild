# Final v25 ARM continuation / save / cold Continue

2026-10-24。最終 slot 解決修正を含む ARM64 diagnostic build の最小回帰。QEMU 明示実行であり、携帯実機・音声・全 campaign の証明ではない。

- run259: 初回 PST load 1 回、同 process で確認・計算・branch・commit 各 2、completed 1。timeline 2、sequence reject 0、token failure なし。pool / metadata 復元は各 2。自然 MAP 復帰後、通常 UI の中断保存を完了。
- run260: 上記で生成した card のコピーだけで cold 起動。PST load 0、通常タイトルの Continue、MAP・cursor・phase menu・取消を確認。両 runtime exit 0。quit 応答は両方 false のため、正常応答とは表現しない。
- source / binary / ELF 依存の hash、元入力と card の保全、snapshot hash と metrics を collector で再計算。選択 11 actor の意味的状態・robot / pilot field と永続資源は一致。raw equality は false のまま保持：退役・HP0 actor の ammo 行が読込時 zero となる差 1 件。未知差 0、blink 差 0。この分類は既知 source と整合し、新しい動的 writer 証明ではない。
- run256 は BIOS companion 不足による入力前 exit 1 / load 0。失敗を保持し、配置修正後の fresh run259 と区別する。

画像は直接目視で確認。保存完了根拠は `save-complete.png` であり、書込み中の `save-status.png` ではない。最終 ARM の数字表示瞬間は未撮影。新しい linked / recovery の実入力成功や全カテゴリ網羅をこの回帰から主張しない。no-listener owner 配布 binary の smoke / package 検証は別資料。

`RUNTIME_SUMMARY.json` は集約のみ。私有 collector `private/collect_arm25_regression.py` は原入力、個別 actor 値、state / card hashes を外部出力しない。元 PST、card、画像、raw table は private のまま。配布物の assembly・保存結果は別の配布記録にまとめる。

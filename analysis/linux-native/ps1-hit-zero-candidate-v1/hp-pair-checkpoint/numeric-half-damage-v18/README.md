# 原半減結果の数値表示（v18）

2026-10-24。v17固定成果は変更しない。x86の残機能実装であり、新ARM版の成果化ではない。

## 変更

元計算が確定した通常分類の正・非致死 `0x182/183/186/187` を既存の数字・HP表示へ渡す。元 `800954B0→80098140` の判定成立時、`800954C8` はdamageを右shift1し、2bit分類値3をbits7–8へ保存する。その後の通常clamp・致死判定・publicationは元処理に委ねる。本consumerは既に半減されたdamageを再計算・再半減しない。

元計算receipt、recipient、slot解決、非alias・no-link・no-substitute、表示lease復元、元commitは維持する。0x80/0x100を一括で普通扱いせず、guard/FD分類・zero・lethalとの組合せも今回追加しない。

## 必要最小限の確認

- 新分類focused40件、同じ新headerで既存primary-lethal境界28件、bridge1TUの隔離x86 buildを確認。旧候補・Display・Bindingは変更しない。
- 元○と候補□で同じ半減分類の原結果を得て、双方のMAP復帰・通常左右操作・exit0を確認した。11actorのrawを含む状態、資源・金EXP・VMは一致し、結果差は表示scratchだけ。数字rootは両側、pool/metadata復元→元commit1をログ確認。
- 先行2試行では通常結果となった事実を保持。同入力でも入力時刻等により元結果が変わるため、後続の一致対照は条件付き同結果比較であり、全RAM/RNG不変の証明ではない。
- 構成済み画像は表示終了後だったため、新しい数字の目視証拠には数えない。既存rendererを変更せず、数字rootと結果対応を確認した。
- raw levelのみ変更した独立入力コピーを使用し、結果・flags・RNGは未変更。自然進行の証明ではなく、詳細入力はprivateに保持する。

[集約結果](RUNTIME_SUMMARY.json)。元の半減判定は機体能力とpilot能力・確率判定による。能力の名称は未同定なので「半減分類」とする。0x80/0x100、半減とzero/lethalの組合せ、link等は今回解禁しない。v17 ARM固定成果はそのまま、残機能実装後にARM更新をまとめる。

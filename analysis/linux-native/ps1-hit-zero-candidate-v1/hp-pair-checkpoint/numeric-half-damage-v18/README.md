# 原半減結果の数値表示（v18・実装確認中）

2026-10-24。v17固定成果は変更しない。x86の残機能実装であり、新ARM版の成果化ではない。

## 変更

元計算が確定した通常分類の正・非致死 `0x182/183/186/187` を既存の数字・HP表示へ渡す。元 `800954B0→80098140` の判定成立時、`800954C8` はdamageを右shift1し、2bit分類値3をbits7–8へ保存する。その後の通常clamp・致死判定・publicationは元処理に委ねる。本consumerは既に半減されたdamageを再計算・再半減しない。

元計算receipt、recipient、slot解決、非alias・no-link・no-substitute、表示lease復元、元commitは維持する。0x80/0x100を一括で普通扱いせず、guard/FD分類・zero・lethalとの組合せも今回追加しない。

## 確認済みと未確認

- 新分類のfocused40件と、同じ新headerを使った既存primary-lethal境界28件を確認。
- bridgeだけを再compileした隔離x86 binaryを作成。旧候補と既存Display/Bindingの変更なし。
- 原○と候補□の制御入力各1件では通常flags3/3となり、半減分類は出なかった。候補□は既存の両側数字・pool/metadata復元・元commitを通過したが、新分類の実ゲーム表示・通常対照はまだ未確認。実装済みと実証済みを区別する。
- fixtureはraw levelだけの独立コピーで、結果・flags・RNGは変更しない。これは自然進行の証明ではない。詳細入力はprivateに保持し、repoには含めない。

次は原発動条件を確認し、到達できる最小の実例で表示・復元・元結果を確認する。無目的なRNG再試行や長い進行探索は行わない。

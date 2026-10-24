# bit40結果の数値表示（v23）

2026-10-24。[v22](../numeric-recipient-v22/README.md) に、元計算のbit40 modifierを持つ正・非致死ordinary pairの数値表示を追加する。

元producer `95404..95434` はdamage調整後にbit40を設定／解除する。ここでは計算済みdamageを再調整せず、**exact flags42/43/46/47**だけ表示分類で40を除き、既存の数字・HP gaugeへ渡す。原publication・結果・資源・commitは不変更。

初期適用はno-link、ordinary 2side、双方damage正かつrecipient HP未満だけ。単側FB/FC/FD、zero、lethal、guardとの組合せ、回復0x400、その他未知bitはこの追加の対象外。referenced recipientは従来どおり40を拒否する。未知modifierをまとめてmaskしない。

原MAP `97910..97920` には効果kindの選択があるため、この版を元57/58効果の完全再現とは呼ばない。実装対象は元調整済み数値とHPの表示である。

## 確認状況

- O2 focused host 45件成功：4種類の正例、raw publication不変、counter側、zero/lethal/guard/回復/未知分類拒否、linked拒否、既存half/cancel/zero代表。
- build recipeはv23専用出力。v22 buildが存在しhash照合できてから実行可能で、旧版を上書きしない。
- **隔離build完了、追加実ゲーム試験は未実施。** bridge1TUを更新し旧1232対象の不変を確認。 host確認をlive bit40成功と扱わない。
- 固定v17 ARM成果は変更しない。実機・可聴音・全campaign確認はこの追加の成果に含めない。

# 計算対象とHP適用対象の分離（v22）

2026-10-24。[v21](../numeric-recipient-v21/README.md) の有限recipient resolverを、計算とcommitの対象が異なる正・非致死pairへ拡張する。ゲーム上の名称から「身代わり」等を推定しない。

## 実装範囲

原 `817EC` のhelper解決を維持し、calculation recipientと、commitがさらにbit4→`+6`を一度適用するfinal recipientを別に保持する。original bit4＋linkFFもこの契約で扱える。finalはpresent・非withdrawn・bit4 clear・HP正を要求し、再帰的redirectはしない。

両側のdamageは正で、計算対象とfinal対象の**双方のHP未満**、原flagsは通常hitの2/3/6/7のみ。両選択weapon masterのbyte1 bit80 clearをcapture／matchesで要求する。原 `B85FC..B8610` がこのbitをeffective weapon bit9へ転記し、clearなら `9598C..95A64` のHP適用は原damageの負値をfinal recipientへ加算する。別の量補正や回復への符号反転を行わない経路に限定する。

original／link中間／calculation／finalの消費row、calc／final raw、final HP/EN master prefixを保持し再照合する。元acting slot・result indices・資源ownerは変更しない。同actorの役割重複は許し、別actorのraw共有、側を跨ぐactor共有、第三者present rowのselected raw参照は拒否する。original bit4は新resolver成功時だけ通り、失敗時の旧bridge拒否は不変更。

HP/gauge表示先だけをfinal recipientへ渡し、元計算・結果・資源・報酬・commitはそのまま実行する。元original／calc／finalのHP正と非aliasにより、この限定pairでprimary適用後のcounter主体の死亡を避ける。link中間rowのpresent・非withdrawn要求やraw上限74は保守的制約で、全版共通容量とはしない。

## 確認と限界

- O2 focused host 82件成功。calc/final相違、両HP境界、bit4一段、alias、snapshot変異、非回復源条件を確認。
- host合成メモリのみ。合成link／bit4 rowをゲームsaveへ書き込んでいない。
- **今回の追加経路は実ゲーム入力未取得。** bridge1TUの隔離buildは完了し、旧1198対象の不変を確認した。 既存非linkの実回帰はv20の範囲と分離する。
- zero／lethal／特殊／回復のrecipient一般化は未対応。固定v17 ARM成果は変更しない。

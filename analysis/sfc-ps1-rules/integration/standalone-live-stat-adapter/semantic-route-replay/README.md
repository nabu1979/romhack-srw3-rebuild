# 段階別fieldによる一戦検証

2026-10-13。**第13境界まで通過、frame20,744の監視上限で停止。戦闘未到達。**

[既知field設計](../state-route-replay/next-field-design/combat-field-plan.md)に従い、全49画像・9採取範囲を記録し、42通常境界は6 narrow範囲20 bytesだけを一致条件とした。main_poolとsave入出力bufferの全byte一致は算術成立の条件にしない。攻撃promptのrow41と終端row49には、寿命に合う明示fieldを追加した。既存native/resource/owner sourceは無変更。

## 確認できたこと

- 過去の第4/5/6停止点を同一coldbootのまま通過。60-byte pool差と264/280-pixel画像差は消したり正常と断定せず記録。
- rows1–13、13画像/117範囲を取得。第13境界は画像3615 pixels差だが必須fieldは一致し、画像の一致はfalseとして残った。
- frame20,744、PC80109C20でowner_reject/too_many_mdec_epochs。累積epoch2、upload合計4の次resetを自作監視が拒否した。全2,235凍結files不変、stable pauseでRAM/registerを取得。
- 独立11,234照合が通常/-Oとも通過し、reportとinventoryが一致。これは証拠整合で、戦闘成功ではない。
- 攻撃prompt、actual算術、SFC結果、HP/EN/弾数writer、commit、終端mapは未到達。

## 上限停止の原因と次の有限変更

旧監視は累積epoch<2とupload合計<4を条件としていた。保存済み計画・仕様に、ゲームが必ずこの回数内に収まるという根拠はない。今回観測したのはこの検査側上限での停止であり、ゲーム不良や832-byte所有領域への衝突ではない。

許可するMDEC処理は既知2定数tableの各128-byte uploadだけで、一般decodeではない。各回でmode、PC/caller/register、BCR、source command、table全bytes、全転送extent、owner/live carrier非衝突、DMA1非pendingを検査している。

次案は累積上限だけを回数記録へ変更する。1epoch内2件まで、前epoch未完のreset拒否、全転送条件、decode/DMA1/未知command拒否を保つ。暴走停止は既存36,900frames・event/log上限・wall timeoutへ分離する。正負hosttestと新freezeは別単位で、この記録は停止のまま保持する。停止中TIM/parserの調査には接続しない。

## 検証・再現

Python36、semantic1,193 cases/1,490 checks、glue54/12,810、native48/4,134、resource5/214、実module mock結合18を通常/-Oで照合。4旧停止captureはofflineで再判定しただけで、新しいnative成功ではない。独立prelaunchは3,770項目、元static38範囲390 bytesと現SFC table40 bytes、499/462の段階別条件を保存済み根拠へ照合した。旧RAMの追加前40-byte領域を新tableの期待値にはしていない。

自作変更source/test/verifier・集約を保存する。元ゲーム/BIOS、媒体、raw RAM/register、画像/画素値、生ログはprivate証拠に残す。policy-manifest.jsonはprivateの詳細path/hash inventoryのidentityと範囲定義。private/phase81-semantic-route-gateの実行時配置、過去参照、生成manifest、既存native/resource/Lua test runner等が再現条件で、cloneだけで実ゲーム再現できるとは主張しない。

Python試験には-Bを付ける。Lua suiteはtest_state_route_gate.lua、test_native_observer.lua、test_resource_gate.lua、test_continuous_glue.lua、test_combined_install.luaを明示。offline_replay.pyは保存済み証拠、reviewのverifierは実runを読取照合する。今回の完全状態/画面同値や全ゲーム・実機保証はない。

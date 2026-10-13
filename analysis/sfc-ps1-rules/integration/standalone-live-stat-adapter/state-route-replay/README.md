# 広い状態比較による停止と検査目的の修正

2026-10-13。**第4境界frame12,000で停止。native戦闘未到達。**

全49区間の画像差を記録し、従来の42画像一致条件を9状態範囲のbyte一致へ置換した。戦闘演出7区間は従来の実行点guardを維持。旧停止3captureをofflineで通過させ、元固定能力診断と今回live adapterが同じ325/357、終端HP575/443・EN80/91・弾数7を期待することを確認してから1回起動した。

## 実測

- 最初の3境界は9状態・画像とも一致。第4は画面一致、8範囲一致、main_poolだけ60 bytes差で停止した。
- 差は8019D822–8019D83Fと8019F822–8019F83Fの各30 bytes。用途・原因を未分類のまま保持する。値からTIM等の形式を推測して追跡していない。
- 独立8,892照合が通常/-Oとも合格、report byte一致。全1,677凍結files不変、stable pauseでRAM/registerを取得した。
- native actual/SFC/結果store/resource writer/commitは0。算術成功、全ゲーム安全、表示差正常という結論は出していない。

## なぜ検査を再設計するか

main_poolは191,460 bytesの広い採取範囲で、全byteの戦闘意味を確認したものではない。save入出力の各7,808 bytesも丸ごとbufferで、算術callbackが必要とするfieldと同一ではない。coldboot連続と区間snapshot再開の全採取byte一致を求めることが今回一戦の必須条件だった、とは立証していない。

次の有限設計は広い3範囲を全記録・差分報告へ移し、元から狭い6範囲20 bytesと、既存callbackの明示したactor/能力/資源/制御条件を使用する。60 bytesだけを逐次例外登録しない。832-byte所有領域の全監視、code/table同一性、caller・ABI・結果・1回commitは維持する。

攻撃前と計算後の状態寿命を分ける。保存済みrow41ではresult flags/damageと表示HPがまだ0であり、flags3/2はactual入口以後の条件。row49のglobal選択63/8や気力101へ、入口profileを再強制しない。既存static表38範囲390 bytesは保存済みrow41/42/49と一致する。一方、追加SFC表40 bytesは新媒体manifestを根拠とし、追加前の旧RAMに一致させない。

## 検証・再現範囲

Python34 tests、状態gate239 cases/479 checks、glue50/9,908、既存native48/4,134、resource5/214、実module mock結合18を通常/-Oで照合した。根拠はhost-gate.json、offline-replay-normal.json、review/aggregate.json。固定49参照×9範囲は保存済みrange/RAMから同じaddressだけを取得し、元入力のbyteを変更していない。

変更自作source/test/verifierをこのフォルダに保存。native/resource moduleとLua runnerは前段を再利用する。private/phase80-state-route-gateという当時の相対配置、phase76媒体、phase77getter、過去参照と生成manifestが再現入力。state-route-policy.jsonの正確なlocal path/hash inventoryはprivate入力として残し、repoにはpolicy-manifest.jsonのidentityと範囲定義を保存する。原RAM/画素の実値、媒体、ROM/BIOS、private URLは含めない。raw証拠なしのcloneだけで実ゲーム再現が完了するとは主張しない。

run_continuous.pyの全入力固定・実行許可file条件を維持。test_runner.pyはpython -B / python -O -Bで実行する。Luaはtest_state_route_gate.lua、test_native_observer.lua、test_resource_gate.lua、test_continuous_glue.lua、test_combined_install.luaを明示して実行する。offline_replay.pyとreview/verify_run.pyは保存済み入力を読取再評価し、新ゲーム実行ではない。

今回結果は独立の停止記録として保持する。後続のfield方式は別freezeと正負検査を要し、この停止を成功へ変更しない。

段階別の具体fieldと根拠は[next-field-design/combat-field-plan.md](next-field-design/combat-field-plan.md)を参照する。これは次実装前の設計で、今回試験の成功ではない。

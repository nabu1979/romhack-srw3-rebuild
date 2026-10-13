# 第5画像境界だけの限定比較

2026-10-13。**第5境界通過、第6境界で停止。戦闘未成立。**

直前の[GPU読戻し再試行](../gpu-readback-replay/README.md)の停止証拠を保持し、05-map-arrival / frame13,800だけは既知9状態範囲207,096 bytesと右上矩形外画素を完全一致させ、矩形内の全差を記録する比較へ変更した。矩形はx240..273/y0..21固定で学習・自動拡張なし。

## 結果

- 第5境界は9状態と矩形外が一致。内部264 pixels／500 bytesの差は前回と同一で、full-image equalityはfalseを保持。
- 次の未変更の第6境界06-map-menu / frame14,400で停止した。280 pixels／557 bytes、x241..272/y1..18。停止画像は境界画像と一致する。今回も9状態範囲はroot読取照合で全byte一致した。
- 旧参照は区間snapshot再開、今回は連続coldboot。位相差に整合する推定であり、原因確定・画面の一般的な正常認定はしない。
- 1起動、最初46/224入力edges一致。全924凍結fileと過去896 inventory entries不変。安定pauseで2 MiB RAM、34 GPR/32 CP0、CH2を取得した。
- 独立8,904照合が通常/-Oとも合格し、report byte一致。これは証拠の整合検査であり、戦闘成功ではない。
- 本体算術・SFC経路・325/357・HP/EN/弾数writer・commit・終端mapはいずれも未到達。元固定能力診断とは区別する。

## 検査とソース

自作hostはPython31 tests、bounded predicate48 cases/58 checks、glue48/685、既存native48/4,134、resource5/214、実ownerとのmock結合18 checks。通常/-Oで照合した。root再検査の最初のPython実行は必須-Bを付け忘れて1件拒否され、保存後に正しい-Bで再実行して31件合格。ゲームを起動するtestではない。

このフォルダには変更した自作source/test、固定の境界・入力hash方針、集約と独立verifierを保存する。既存native/resource moduleとrun_lua_tests.pyは[前の起動gate](../native-gate/README.md)を再利用し、ownerは[CH2対応版](../gpu-readback-replay/owner/owner_observer.lua)である。

再現時はprivate/phase79-bounded-pixel-gateへ自作sourceを配置し、元版入力から既存手順で生成したphase76媒体・phase77 getter build・phase78観測入力を維持する。先行phase66の保存済み参照画像と9範囲、phase78の全証拠inventoryが別途必要。private証拠なしのcloneだけで実ゲームを再現できるとは主張しない。実行当時の相対配置を変える場合も入力hashを変更しない。

- python -B test_runner.py / python -O -B test_runner.py
- run_lua_tests.pyは明示してtest_bounded_pixel_gate.lua、test_native_observer.lua、test_resource_gate.lua、test_continuous_glue.lua、test_combined_install.luaを実行する。helper既定値だけでは新bounded suiteを含まない。
- review/verify_run.pyは当時のprivate証拠を読取検証する。実行ソース/原ゲームcodeはimport・実行しない。

原ROM/BIOS、媒体、RAM/register dump、各画素の実値・画像・生ログ・private URLはrepoへ含めない。inside-pixel-differencesと完全reportはprivate証拠として保持。source内の実値を記録する処理と自作人工fixture値は、取得済みゲーム画像の転載ではない。

## 次の検査設計

完全画像一致は49区間中42（prebattle41＋最終map）に要求していた。戦闘演出7区間は元から観測のみ。算術実証のためにアニメ位相一致まで要求した点を見直す。

次案は全49画像の差を記録し、既存42境界は同じ9状態のbyte一致を必須にする。19以降は保存済みfinal.ramから既知範囲だけを取得する。変わるべきHP等を旧値に固定しないよう、元固定能力診断と今回live adapterの期待値が同じ325/357であることと終端値を先に照合する。戦闘のactual caller・両actor/ID/level/武器・flags・ABI・owner・HP/EN/弾数writer・1回commit・終端条件は維持する。reference_map_equalを実測値へ直す。

これは次の検査計画で、今回停止結果を成功へ読み替えない。新しい状態差は自動許容せず、TIM/parser/停止中native skipへ接続しない。

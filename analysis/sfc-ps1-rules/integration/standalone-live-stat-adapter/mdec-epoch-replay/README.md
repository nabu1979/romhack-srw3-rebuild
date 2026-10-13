# 累積MDEC回数制限の修正と限定停止

2026-10-13。通常EXE拡張によるlive能力adapterの、同一固定1往復へ向かうcoldboot診断。UI統合版ではない。

## 結果

- 自作監視の累積2 epoch / 4 upload上限だけを除去。各epochの既知2定数表、各128B、順序・PC・caller・register・command・全extent・所有領域除外・未完epoch拒否を維持した。
- 正負373ケース、旧156ケース、実owner/glue合成1,962チェック等を通常/最適化モードで照合。独立事前検査5,208項目。ゲストを動かす証拠とは区別する。
- 1回の実行は以前のframe20,744停止点と第3回初期化を通過。3 epochs / 6転送のpre-start admissionを記録した。転送イベント名uploadedは完了DMAの別証明を意味しない。
- frame21,791、PC801060D4でowner Lua protected-callが文字列stack overflowを返した。第13境界まで合格。readiness、SFC算術、結果write、資源commit、最終mapは未到達。
- 2,929 frozen対象は不変。停止後の2MiB RAMとregister受動取得、PC/cycle不変を確認。ただしイベント採番11212とstop.json/最終module summaryは欠落。完全な最終監査を得たとは扱わない。

## 原因・次の範囲

先の累積上限はゲーム仕様に基づかない検査側の仮定だった。今回のstack overflowもLua監視からの例外文字列であり、guest stack破損の根拠ではない。現ログと自作sourceからは保留CH6ログ出力の採番後・保存前に範囲を絞れるが、tracebackがなく末端原因は未確定。ゲームを再周回して原因を探す前に、自作イベント列による再入・stack・encodingの有限単体検証を行う。

## 保存物と再現条件

ここには自作source、正負test、集約結果のみを保存する。原ROM/BIOS、manifestの期待bytes、RAM/register、画像、card、媒体、詳細イベント列は含めない。詳細証拠はprivate作業領域に保持し、completion-receiptとreview aggregateにhash/欠落を明記した。停止理由を別形式で省略して成功に置き換えない。

owner host testsにも既存のprivate owner_manifest.luaが必要。公開ファイルだけで同じhost/native証拠を再現できるとは主張しない。通常fixture runnerはowner/run_host_tests.py、--legacyで旧156ケース。runner/reviewのprivate相対配置は保存時のものなので、実行にはpublication-dependencies.json記載の既存source、manifest、route/reference、同一Redux getterと入力媒体の復元が必要。<workspace>は公開写しだけで絶対private pathを置換した記号で、実行時freezeは変更していない。

以前の意味fieldとwriter契約は[semantic-route-replay](../semantic-route-replay/README.md)、GPU FIFO根拠は[gpu-readback-getter](../gpu-readback-getter/README.md)を参照。今回の停止は限定live adapterの成立をまだ示さず、固定damage診断で先に確認した325/357とsave/loadの成果を取り消すものでもない。

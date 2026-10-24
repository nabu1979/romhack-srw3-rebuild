# v16 — 反撃側の致死数値表示

v15の原計算receipt・有限B9継続を保持し、pairの反撃側が元計算で致死となる場合を追加した。元計算の対応flagsとdamage==元HP>0を要求し、HP・報酬・計算結果を書き換えない。primary致死＋通常counterは引き続き未対応であり、元処理によるcounter抑止の実行maskを認証する次段が必要。

## 確認済み範囲

- focused O2：context **32 checks**、renderer **2 scenarios**。反撃のrecipient、数値/gauge、退役、pool復元、primary致死の拒否を対象とする。全suite再実行ではない。
- `run238` の候補□は元計算結果のまま2つのnumber rootを通過し、pool/metadataを復元、元commit1後に通常Right入力を伴うMAPまで到達、process exit0。completed0なので次token再armの証明ではない。
- primary数値の画像は取得済み。一方、`display-counter`画像は遅い時点のMAPであり、**反撃数値を視認した証拠には使わない**。number-root記録とrenderer host試験を視認確認とは分ける。
- 同じprivate入力の通常○ `run237` と双方のafter-cursor MAP stateを再計算した。選択11 actorのraw行、資源、金/EXP、actions、VMは一致。`result_records=false`を保持し、元flags/damage一致・表示scratch差のみと確認した。
- ○は旧sealed-v15 binary、□はv16。入力時刻も一致させていないため、これは同版対照や全RAM/RNG同等性の証明ではない。拒否/cancel数、quit返答と実process終了は集約に分離して残す。

## 保存・再構築

`BUILD_SUMMARY.json` は実行binaryのhash、source hash、旧対象保全件数と静的監査を記録する。bridgeとpresentationを同v16 Display headerで再compileし、Binding/native_sourceはsealed-v15、Machineはv10、sound proofはv14を保持した。実行ファイルはGitへ入れない。

`build_candidate.py` は既存復元workspaceのprivate snapshot・objects・固定baselineを必要とする隔離派生recipe。`private/fresh-v4-preparation/`へ戻し、workspaceを`--root`に指定する。repoだけからclean buildできるとは主張しない。異なるbaseline hashは停止し、再監査せず置換しない。

`run_tests.sh private/<新規ディレクトリ>` は上記focused O2だけを実行する。原code検証用RAMと計算RAM、固定framework等はprivate前提で別途必要。collectorは詳細入力/stateをprivateで再計算し、公開には集約真偽・件数・終了状態・source/binary hashのみを出す。ROM、生成ゲームcode、個別actor値/hash、state/input hashを保存しない。

汎用B9 leaseは元native ABIに基づく8byte caller認証と1 token内の有限A/B chainであり、全mission CFG保証ではない。全campaign・実機・音は未確認。本人用packageや実機確認依頼を進捗の代替にせず、内部作業を継続する。

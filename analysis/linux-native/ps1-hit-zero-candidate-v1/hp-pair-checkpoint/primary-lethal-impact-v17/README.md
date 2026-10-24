# v17 — primary致死時の元counter HP影響抑止

v16まで未対応だったprimary致死＋通常counterの組合せについて、元commitのHP影響抑止に合わせた表示maskを追加した。元counterの計算結果が残っていても、そのcounterによるHP減少・数値/gaugeを表示しない。**counter計算やresource commit全体を無効にする変更ではない**。原結果・資源・報酬は元処理に委ねる。

## 確認済み範囲

- focused O2：context **28 checks**、renderer **2 scenarios**。primary致死とcounter HP影響抑止、表示recipient/gauge、退役・pool復元を確認。全suite再実行ではない。
- `run240` の候補□は `display_mask=1 / suppressed_impact_mask=2`、primaryのnumber rootのみ1回、pool/metadata復元、元commit1、その後通常Right操作を伴うMAP状態、process exit0。completed0なので次token再armの証明ではない。実display画像にはprimaryの数値とHP0ゲージがある。
- 同じprivate入力の通常○ `run239` と双方のafter-cursor MAP stateを再計算した。選択11 actorのraw行、資源、金/EXP、actions、VMは一致。`result_records=false`を保持し、元flags/damageは一致、差は表示scratchのみ。
- ○はv16、□はv17。入力時刻も統制していないため同版対照、全RAM/RNG一致、全mission互換性の証明ではない。reject/cancel数とquit返答をprocess終了とは分けて記録する。

## 実装・再構築

新しいdefault付き `suppressed_impact_mask` 引数をbridge／presentationが同じv17 headerで使用する。Binding/native_sourceはsealed-v15、Machineはv10、sound proofはv14の契約を保持する。元B9の8byte caller leaseは元native ABIとtoken内の有限A/B chainを認証するもので、全mission CFGを保証しない。

`BUILD_SUMMARY.json` はbinary/source hash、旧対象保全件数と静的監査を記録する。`build_candidate.py` は既存private snapshot・objects・固定baselineを必要とする隔離派生recipeであり、repo単独のclean build手順ではない。`private/fresh-v4-preparation/`へ復元しworkspaceを`--root`で指定する。異なるbaseline hashでは停止し、再監査なしに固定値を変更しない。

`run_tests.sh private/<新規ディレクトリ>` は上記focused O2のみ実行する。原code検証用RAM、計算RAM、固定framework等は別途privateで必要。collectorはprivate stateを再計算し、公開には集約真偽・件数・終了状態・source/binary hashのみを出す。

ROM・生成ゲームcode・個別actor値/hash・state/input hash・binaryをGitへ入れない。全campaign・実機・音は未確認。本人用packageや実機確認依頼を完成条件の代わりにせず、内部の必要作業を継続する。

# v15 — 元B9 ABIに基づく有限撤退継続と単側致死表示

## 現在の範囲

v14の表示・音・原計算receiptを維持し、B9/sub2の呼出元を固定3アドレスから、認証済みshared postlude内の呼出しに結び付いた8byte leaseへ変更した。これは元native ABIの有限継続の認証であり、任意mission scriptのCFG全体の正しさを保証しない。

- 最初のdispatch前にB9/sub2の実bytes、operand、prefix8、RAM owner、epoch/root/token、occurrenceと計算receipt識別を保存する。元A callbackへの正規pushを検証して確定する。
- A/Bの2 callback、nested prefix、限定dialogue読取りの契約を維持。replay、pop、commit前までspan/ownerを再検証する。B終了後は固定F0ではなく、元return先の次命令を既存shared/Machine制約で認証する。未知interactive・再計算・早期commitを許可しない。
- 1 tokenあたり1つの有限A/B chain。初回no-callbackの6007はoperand不変を要求して仮leaseを解除。取消・commit・完了・新timelineで古いleaseを持ち越さない。
- 単側致死表示は相手action FB/FC/FDが非実行で、元counter結果0、primaryの対応する致死flagsとdamage==元HP>0の場合のみ。固定victimは要求しない。counter側致死は未対応。

## 必要範囲の確認

- focused O2：Binding **1,318 assertions**、numeric **22 checks**。旧3callerの原8bytes、新synthetic caller、A/B・nested/dialogue・非F0 join・commit/exit、span/owner/return先/初回opcode不一致・早期commit等の拒否を確認。全suiteや全sanitizerの再実行ではない。
- 実行 `run236`：FCの単側致死代表で、元撤退台詞後に数値とHP0ゲージを表示、pool/metadata復元、元commit1、その後通常Right入力を伴うMAP状態まで到達。process exit0。completed0なので次token再arm成功はこのrunだけから主張しない。
- 保存stateを再計算し、過去の通常○ `run209` と同じ初期入力・同じ意味のafter-cursor MAP状態で比較した。選択11 actorのraw行、資源、金/EXP、actions、VMが一致。`result_records=false`を保持し、flags/damageは一致、差は表示scratchのみ。
- 比較は**異なるbinaryと入力時刻**を含む。現v15と同版の通常○対照、全RAM/RNG一致、全campaign互換性の証明ではない。通常○側のreject/cancel数も集約に保持している。

## ビルドと保存境界

実行した版は `SRW3_UI_x86_v15_sealedopcode_candidate`、SHA256は `BUILD_SUMMARY.json` を参照。初回v15 binaryは追加opcode明示検査前の未実行版として保全した。Bindingのleaseによりclass layoutが変わるため、Binding／bridge／native_sourceの3TUを同じ最終headerで再compileする。Machineはv10、mask対応presentationはv13、sound proofはv14を保持する。

`build_candidate.py` は当時の復元workspace・private候補snapshot・既存objects・固定baseline binaryを必要とする隔離派生recipeで、repo単独からのclean build手順ではない。`private/fresh-v4-preparation/`への復元を想定し、`--root`でworkspaceを指定する。旧出力を上書きせず、新規出力だけを作る。baseline SHAが異なる再構築環境では停止し、再監査なしに固定値を置換しない。

`run_tests.sh private/<新規ディレクトリ>` は上記2つのfocused O2試験のみを実行する。private source RAM、計算RAM、固定framework headerは別途必要で、同梱しない。collectorはprivateの詳細stateを再計算するが、公開は件数・真偽・終了状態・source/binary hashだけに限定する。

ROM・生成ゲームcode・state・個別actor値やhash・input hash・実行ファイルはGit保存対象外。実機・音・全missionは未確認。本人用packageや実機確認依頼を完成条件の代わりにせず、内部実装と検証を継続する。

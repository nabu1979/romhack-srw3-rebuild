# v6 candidate — 限定致死防御のMAP表示

## 状態

2026-10-24、既存の固定元計算・選択元identityに限って、致死防御の単側数字・空HPゲージを表示する隔離候補を検証した。元計算・元commit・撤退台詞を維持する。全致死防御・全戦闘対応や本採用完了ではない。

v5の第三固定B9 site認証を保持し、新しいsource contextとbridgeだけを変更する。旧classifierは変更せず、条件が合わない入力は既存の安全側分岐へ戻す。contextはRAMowner・epoch・receipt・計算・source pins・選択identityを束縛し、表示入口／各tick／復元前に再検証する。結果を書き換えて成立させない。Binding/Machine/CPUState layoutは不変更。

## 検証

- [HOST_SUMMARY.json](HOST_SUMMARY.json)：context 5,012、Binding 22,927、Machine 75,174を各O2/UBSan/ASanで成功。旧admission 716,800、pool reset 65,536 flags＋256 patterns、sound gateも各3mode成功。bridgeの入口・tick・復元順序を静的検査。
- [BUILD_SUMMARY.json](BUILD_SUMMARY.json)：bridge 1TUだけを再compile。旧v4／診断／v5 binary・既存object等488保護ファイル不変、ELF・依存・7hooks・companionを監査。
- [RUNTIME_SUMMARY.json](RUNTIME_SUMMARY.json)：同じv6 binary・同じ初期入力の○／□を、通常MAP操作後の安定点で比較。11actorのraw actor/robot/pilot/ammoと選択資源・金・EXP・participants/actions・VMは一致。元結果flags/damageも一致するが、表示scratchの差があり **result_records=false／全選択項目一致=false** を保持する。全RAM/RNG一致としない。
- □では撤退台詞の後に単側の数字と空HPゲージを実画像で確認、pool／metadata復元→元commit→MAP操作を確認した。さらに通常UIから次□を受け付け、既存非致死防御表示→第2commitまで進んだ。最後のsnapshotは次戦preludeであり、次prompt入力可能の証明にはしない。
- ○／□とも初回load一度・実load成功・同じprivate入力を確認し、process exit0。quitは一度だけ送信し、返答と実process終了を別々に記録した。通常○は候補commit0であり、reject/cancel数もそのまま保持する。通常経路の成功を候補カウンタ成功と取り違えない。

## 失敗と証拠境界

初期source contextのslot offset仮定が誤ってcaptureを拒否したため、元資料と照合して修正してからreview／試験／buildした。失敗試行はprivateに保持。外部helperのconnection refusedはexec-local namespaceによる接続経路の失敗であり、runtime表示失敗ではない。

詳細actor値、row/state/input hash一覧等のprivate入力資料は本フォルダへ公開しない。既に拒否された詳細payloadを別名にして再提出しない。repoは自作source・テスト・集約結果・binary/source hashだけを扱う。

## 次に進める範囲

この限定ケースのsourceと集約根拠を保存・読戻しし、未対応の条件を元入力の根拠に沿って閉じる。観測した第2commit以降のprompt再受付や、他の致死防御・一般戦闘を今回の成功から推定しない。

本人指定により、完成前の新しい本人用packageは作成・更新せず、実機試験を本人へ依頼しない。内部binary・検証・checkpoint保存を継続する。音、携帯実機、全campaignは未確認。

## 再現の入口

既存fresh v5作業環境と承認済みprivate入力が必要。`run_tests.sh private/<新しい出力先>` はv5 sourceを参照し、privateの元計算済みRAMを読み取る。`build_recipe.py --build-reviewed` はproject rootから実行し、検証済みv5を保持してbridgeのみ別binaryへ再buildする。source/layoutが変わる場合はこのrecipeを流用せず再reviewする。repoだけでゲームや実入力を生成できるとはしない。

# v5 candidate — ハヤト撤退の第三固定site

## 目的と状態

致死防御のMAP表示追加に先立ち、**既存の元アニメfallbackがハヤト撤退台詞を通過して、元commitと次の□受付へ戻れること**を確認する分離候補。致死防御の表示分類は変更しない。

2026-10-23にhost3mode、独立review、fresh x86 v5同一binaryの通常○／候補□を検証した。限定的な撤退継続の成功であり、致死防御のアニメ省略表示・全体採用の完了ではない。v4と旧binaryを保持する。

## 実入力の根拠

保存済み旧v8 binaryの通常○経路でactor63→7を防御選択し、元計算0x23・167 damage、HP732→565とMAP復帰を確認した。その確定前PSTの独立copyで、actor7の現在HPだけ732→12へ変更した制御入力を作成。全RAM差はHPの2byteのみ、全18非RAM sectionと他RAM、結果/actions/flagsは不変、元入力も保持した。

この制御入力の通常○経路は、元計算actions1/FC・flags2B/0・damage12/0、ハヤト脱出台詞、HP0確定、MAP復帰を確認。これは自然進行によるHP12到達の証明でも、新v4/v5との同等性証明でもない。

台詞中のstack prefix[8]=80192A25は既存GM site80192A36のBreturn80192A3Dと異なる。機体が同じGMという理由で既存対応とみなさず、第三固定siteとして扱う。

## 変更範囲

- B9 operand `80192A1E`、Areturn `80192A1D`、Breturn `80192A25`、F0 operand `80192A26` だけを固定表へ追加する。
- 元script10byte（80192A1D..80192A27 exclusive）のSHA256を追加認証する。初回A-pushでsiteを封印し、同token中の差替えを拒否する既存の有限A/B/pop/replay/join契約を使う。
- 既存2siteも新spanを含むsource集合の認証が必要になる。未知sourceはfallbackまたは既存の安全停止となり、任意siteへ広げない。
- Machine、入力、bridge、原計算、表示分類、presentation、生成ゲームCを変更しない。
- host試験は3siteの正例／失敗例と、全6 ordered pairのsite差替え拒否、完了後のnext-token切替を検証する。

## 実runtime検証

集約根拠は [RUNTIME.json](RUNTIME.json)。binary SHA `79d1a83deffa0a1809854066a472310c2880c5874114d7a9e601b933e8d936dc`、制御入力 SHA `57c63c105294e8f28b4c418499e3b5f09d686f4c5a52277de0b6991cc939a1f1`。

- run204：変更前v4の観測専用binaryが第三siteのA-pushを実観測し、既存 `return_depth` で拒否。最初の拒否で停止した診断であり成功試験ではない。
- run205 □：元計算flags `2B/0`・damage `12/0`、元アニメfallback→ハヤト撤退台詞→HP0→元commit1→通常MAP操作。続く通常phase操作で次□を受理し、既存非致死防御profileの表示・pool/metadata復元→commit2→次promptを確認。reloadは初回のみ。最終auditは confirmed/calculation/branch_accept/commit_complete=2、completed=1、sequence_reject=0、token_failure=none。source_reject=7680/cancelled=7682を残し、全rejectが0とはしない。
- run207 ○：同じbinary・同じ初期PSTで通常アニメ→台詞→MAP→カーソル操作。両runの `after-cursor` を比較すると11actorのraw actor/robot/pilot/ammo hash・HP/EN等、金/EXP、action資源、participants/actions、result_records、VMの全選択項目が一致。結果は初期制御入力からの通常計算であり、結果flagsを書き換えていない。
- run207の `after-death` はVM depth6の途中snapshotなので最終比較から除外し、VM80010D03/depth0の `after-cursor` を採用。全RAM/RNG一致や一般的な○/□等価性は主張しない。
- run206はslot06のファイルを誤ってslot6名で配置し、load last_ok=0となったため比較から除外、失敗試行を保持。run205/207は各1load、responseとlast_ok=1、実slot06の入力SHAを検査した。
- quit返答はbusy/frozenだったが実process exit0を別に確認。通常○では候補audit自体が無いため、候補commitカウンタを通常経路の証拠として流用しない。

## 次手と境界

このsource／集約結果を保存・読戻しした後、exact致死Defenseの単側数字／HP0表示を**別変更**として実装・比較する。現在この致死防御は元アニメfallbackであり、省略完了とはしていない。

本人の最新指定により、完成前の新しい本人用packageは作成・更新せず、実機試験を本人へ依頼しない。内部binary・host/runtime検証・checkpoint保存は継続する。

音、携帯実機、全campaign、全RAM/RNG同等性、任意の新B9siteは未確認を保持する。生PST・RAM・ゲーム素材・binaryはrepoへ保存しない。

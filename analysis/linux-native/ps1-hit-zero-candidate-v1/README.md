# 命中0ダメージ候補 v1：分離保存、実際の0表示・音声は未検証

2026-10-21 00:29 UTC の本人承認により、作成済みの候補ソース・検証記録・未検証事項を保存した。既定の評価済み v6 と復元 v8 は変更しない。候補を完成版・採用済みとして扱わない。

## 現在地
- 一撃目の命中0ダメージ＋正ダメージ反撃のみを限定的に受け入れる classifier、palette/digit と hit descriptor の認証・一括 rollback、空き slot 0 に限る既存 SE 15 の一回要求を候補に結合した。
- miss、反撃なし、反撃側0、両側0、未認証の特殊分類は追加対応せず通常アニメへ戻す。
- 6,412 binding checks、O2/UBSan/ASan の helper 試験、旧 positive 分類 716,800 条件の同値性を確認した。
- run070 は防御→次の□受付→次戦の両側MAP表示→元結果確定2回を確認。run071/072 は同じ候補 binary の通常／省略で6分類とVM位置が一致した。
- 以上は限定回帰であり、自然に算出された命中0ダメージの表示・SE・操作復帰の成功証拠ではない。初期20状態に加え旧3状態も確認し、既知23状態には該当バリア経路の fixture を発見できなかった。既知カード40パスも全て空きだった。調査範囲と次の入力条件は [有限調査の追記](NATURAL_FIXTURE_FOLLOWUP_20261021.md) を参照。

## 保存物と再現境界
このディレクトリは自作コードとhash・集約検証のみ。原ゲーム、抽出画像、BIOS、RAM snapshot、実行ファイルは含めない。ヘッダー等は既存 runtime と結合する overlay であり、単独 build パッケージではない。既存の第三者権利表示を保持し、新たな第三者ライセンスを付与しない。

復元用 ZIP は Drive の既存 agent-work に別名で保存した。ファイル名は SRW3_private_zero_candidate_20261020_2343UTC.zip。archive-verification.json に再取得検証を記録した。既存 v8 バックアップは残している。ZIP は承認前に生成した immutable checkpoint のため、内部の当時の承認待ち記述は履歴であり、本節が保存状態を更新する。

実際の再現では同じ private recovery root の private/zero-hit-candidate にこの overlay を置く。build_candidate.py と run_contract_tests.sh はその配置および既存の pinned dependencies、build metadata、非公開 fixture を前提とする。GitHub のこのディレクトリだけで実行できるとは主張しない。INTEGRATION_STATUS.md は23:37 UTC時点の観測記録で、当時の未公開記述を含む。現在の保存状態は本 README が優先する。

## 次に必要な検証
自然な通常計算で hit と damage0 が成立する固定場面を一つ特定し、通常経路との結果・資源・表示終了・入力復帰・音声を比較する。RAMや結果の改変で成功場面を作らない。有限な静的条件調査は NATURAL_ZERO_CONDITIONS.md を参照。SFC仕様移植やmissの追加探索、全機体・全話の無制限な探索へ拡張しない。

# 命中0ダメージ候補 v1：分離保存、実際の0表示・音声は未検証

2026-10-21 00:29 UTC の本人承認により、作成済みの候補ソース・検証記録・未検証事項を保存した。既定の評価済み v6 と復元 v8 は変更しない。候補を完成版・採用済みとして扱わない。

## 現在地
- 一撃目の命中0ダメージ＋正ダメージ反撃のみを限定的に受け入れる classifier、palette/digit と hit descriptor の認証・一括 rollback、空き slot 0 に限る既存 SE 15 の一回要求を候補に結合した。
- miss、反撃なし、反撃側0、両側0、未認証の特殊分類は追加対応せず通常アニメへ戻す。
- 6,412 binding checks、O2/UBSan/ASan の helper 試験、旧 positive 分類 716,800 条件の同値性を確認した。
- run070 は防御→次の□受付→次戦の両側MAP表示→元結果確定2回を確認。run071/072 は同じ候補 binary の通常／省略で6分類とVM位置が一致した。
- 既知23状態の有限調査では自然進行の該当バリア fixture は未発見（[当時の調査](NATURAL_FIXTURE_FOLLOWUP_20261021.md)）。その後、元入力を保持した別コピーの装備1バイトだけを変更し、元の戦闘計算による命中0を確認した。通常○と候補□の結果・資源は一致し、□は安全に通常アニメへfallbackした。これは候補0専用MAP表示・SEの成功証拠ではない。生actor行の点滅bit差分は未消去で記録した。詳細は [制御入力試験](CONTROLLED_ZERO_FALLBACK_20261021.md) と [限定比較](controlled-zero-evidence.json) を参照。

## 保存物と再現境界
このディレクトリは自作コードとhash・集約検証のみ。原ゲーム、抽出画像、BIOS、RAM snapshot、実行ファイルは含めない。ヘッダー等は既存 runtime と結合する overlay であり、単独 build パッケージではない。既存の第三者権利表示を保持し、新たな第三者ライセンスを付与しない。

復元用 ZIP は Drive の既存 agent-work に別名で保存した。ファイル名は SRW3_private_zero_candidate_20261020_2343UTC.zip。archive-verification.json に再取得検証を記録した。既存 v8 バックアップは残している。今回追加した制御入力試験報告はZIP作成後のGitHub側追記であり、既存ZIPは更新していない。ZIP は承認前に生成した immutable checkpoint のため、内部の当時の承認待ち記述は履歴であり、本節が保存状態を更新する。

実際の再現では同じ private recovery root の private/zero-hit-candidate にこの overlay を置く。build_candidate.py と run_contract_tests.sh はその配置および既存の pinned dependencies、build metadata、非公開 fixture を前提とする。GitHub のこのディレクトリだけで実行できるとは主張しない。INTEGRATION_STATUS.md は23:37 UTC時点の観測記録で、当時の未公開記述を含む。現在の保存状態は本 README が優先する。

## 次に必要な検証
有限静的照合では既存武器tableの1331構造entriesにbeamとbit0を同時に持つ武器がなく、確認した構築経路でbeamバリア0と候補primary flags3は不整合だった（上記制御入力試験の追記参照）。次は別の実計算0経路の適合性を確認するか、beam effect対応を別設計として検証する判断が必要で、後半セーブ待ちだけでは解決しない。今回のactions `[1,251]`・flags `[2,0]`は適用外であり、admissionを広げて成功扱いしない。適合場面が得られたら通常経路との結果・資源・表示終了・入力復帰・音声を比較する。原本と区別した入力だけの制御fixtureは自然進行の証拠とせず、結果・フラグ・RNGの直接改変で成功を作らない。有限な静的条件調査は NATURAL_ZERO_CONDITIONS.md を参照。SFC仕様移植やmissの追加探索、全機体・全話の無制限な探索へ拡張しない。

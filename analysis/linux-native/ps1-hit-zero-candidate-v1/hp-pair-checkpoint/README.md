# Bounded pair candidate checkpoint

最新の検証結果は [TASK_POOL_FIX_RESULT_20261021.md](TASK_POOL_FIX_RESULT_20261021.md)。

- 現sourceはtask-pool初期化/復元と正規FF終端形を検証する修正版。build_pool_candidate.pyで別候補を構築。POOL_BUILD.json / POOL_RUN_MANIFEST.json / POOL_HOST_TEST_STATUS.jsonが現在の対応記録。
- 以前のBUILD.json、FINAL_CONTROLLED_PAIR_20261021.md、FINAL_RUN_MANIFEST.jsonは61cc5545…候補（縦柱残存）の過去checkpoint。現在のsourceのbinary情報として使わない。
- pool-hp10-comparison.json / pool-hp11-comparison.jsonは新しい4比較。HP11のactors:falseを保持。
- task_pool_lease.hは元EE90のexact resetと全pool snapshot/guard付き復元。未知mutationは拒否。TASK_POOL_INIT_DESIGN.mdに契約、VISUAL_ATTRIBUTION_20261021.mdに原因証拠。
- 元project/build/artifactを復元した既存承認済み環境用の自作差分。新しいソフト導入やgame asset配布を含まない。PST/RAM/binary/生成game Cはrepo非収録。
- 隔離試験候補でありproduction昇格なし。音の可聴確認・全シナリオ/描画/RNG同等性未確認。Drive ZIPは過去checkpointのまま。

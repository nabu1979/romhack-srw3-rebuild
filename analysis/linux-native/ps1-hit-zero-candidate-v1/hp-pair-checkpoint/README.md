# Bounded pair candidate checkpoint

最新の検証結果は [TASK_POOL_FIX_RESULT_20261021.md](TASK_POOL_FIX_RESULT_20261021.md)。

- 現sourceはtask-pool初期化/復元と正規FF終端形を検証する修正版。build_pool_candidate.pyで別候補を構築。POOL_BUILD.json / POOL_RUN_MANIFEST.json / POOL_HOST_TEST_STATUS.jsonが現在の対応記録。
- 以前のBUILD.json、FINAL_CONTROLLED_PAIR_20261021.md、FINAL_RUN_MANIFEST.jsonは61cc5545…候補（縦柱残存）の過去checkpoint。現在のsourceのbinary情報として使わない。
- pool-hp10-comparison.json / pool-hp11-comparison.jsonは新しい4比較。HP11のactors:falseを保持。
- task_pool_lease.hは元EE90のexact resetと全pool snapshot/guard付き復元。未知mutationは拒否。TASK_POOL_INIT_DESIGN.mdに契約、VISUAL_ATTRIBUTION_20261021.mdに原因証拠。
- 元project/build/artifactを復元した既存承認済み環境用の自作差分。新しいソフト導入やgame asset配布を含まない。PST/RAM/binary/生成game Cはrepo非収録。
- 隔離試験候補でありproduction昇格なし。音の可聴確認・全シナリオ/描画/RNG同等性未確認。Drive ZIPは過去checkpointのまま。

## 音声出力の限定確認
既存SDL disk backendで同じ候補/HP10・HP11を各1回実行し、ホストPCMの非無音出力を確認した。実SE要求だけより一段先の証拠だが、BGM/確認音が混ざるためSE15単独の可聴確認・物理再生とは区別する。[音声観測報告](HOST_AUDIO_CAPTURE_20261021.md)、[限定metrics](HOST_AUDIO_CAPTURE_RESULT.json)。音声ファイルはlocalのみ、repo/Driveへ未掲載。

## 再利用・自然継続（音は後回し）
[回帰報告](REPEATED_AND_NATURAL_FOLLOWTHROUGH_20261021.md)、[epoch跨ぎ6戦比較](REPEATED_EPOCH_RESULT.json)、[自然次戦fallback比較](NATURAL_FALLBACK_RESULT.json)。現candidate binary/admissionは変更なし。HP11 final一時actor差・過去actors:falseを保持。同process reloadとreloadなし自然次戦は区別し、後者は次反応メニューまでの限定確認。repeated_epoch_trials.py / natural_followthrough.py / natural_fallback_pair.pyは既存private recovery環境用自作scriptで、通常control allowlistのみ。自然followthroughは対話操作、二重quitの終了処理問題は報告に明記。

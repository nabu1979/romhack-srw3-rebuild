# Bounded pair candidate checkpoint

継続試験で判明した撤退後の入力復帰不具合を扱う最新の隔離差分は [b9-continuation](b9-continuation/README.md)。元commit1→次reaction到達、次□/全phaseは検証中。音は本人指示で後回し。

以下はその基点の描画修正版：[TASK_POOL_FIX_RESULT_20261021.md](TASK_POOL_FIX_RESULT_20261021.md)。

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

### 2026-10-21 v3 継続検証の現在地

撤退台詞の限定 callback/input 待ち契約を修正した隔離 v3（SHA256 `db34ab1f59a703b9f9a36b70871b64306bbceff038d333817f43f01a725dc298`）で、同入力の通常○/候補□の台詞後状態が選定した全 actor/raw/ammo/資源/結果で一致し、同 epoch の次□で commit 2 まで確認しました（run137/138、両 exit0）。一方、最初の zero から reload なしの run139 は GM 撤退を越えて commit 9 まで進んだものの、別の Getter 撃墜後処理で `return_depth` を安全側に拒否しました。敵 phase 全体・次 player MAP 完了は未達です。広域 guard 緩和は行わず exact call を次に診断します。詳しい source/テスト/比較/残境界は hp-pair-checkpoint/b9-continuation 配下（当該 README からの相対階層に従う）を参照。音は本人指定で後回し、最新 binary はローカルのみ、既存 Drive ZIP は旧版です。

### v4 第二撤退siteの限定修正

上記 v3 の Getter 撤退後 `return_depth` は、原 B9 呼出しの第二の固定siteに認証範囲が不足していたためでした。v4 は GM/Getter の2siteを初回認証で固定する有限leaseを追加し、相互差替えを拒否します。全 O2/UBSan/ASanで Binding15,974＋Machine69,830試験通過。run143 は元計算 lethal42/134→Getter台詞→元commit→次反応まで通過、exit0。ただし run141 の□はミス、run142 の○は撃墜という不一致を保持しています。同結果となった143/142の比較は後選択された条件付き結果であり、一般○□同等性やRNG無影響を意味しません。`hp-pair-checkpoint/b9-continuation-v4` に source・全試行・制約を保存。初期zeroから敵phase完了は run144 で検証中、未完です。最新 binary はローカル、旧 Drive ZIP は変更していません。

### 観測した敵phaseを完走（run144）

v4で初期zeroからreloadなしに元commit11回、GM/Getterの撤退台詞と次□の受付を通過し、次player MAPへ帰還しました。画面ターン7、カーソル左右・機体コマンド・phaseメニュー・キャンセル後VM80010D03/depth0を確認。pool/metadata復元各4回、runtime/harness exit0、token_failure none。独立読取検証済み。最後の監査completed10を11と読み替えず、全phaseの通常○対照・全RNG・全campaign成功は未主張です。Getterは原計算でHP0となったため、このbranchから同じpairの2回目zeroは未検証。詳細は `V4_FULL_PHASE.json` とv4 README。次の採用前確認はゲーム内save/cold-load・実機ARM64等で、音は本人指定により後回しです。

# 実行source版の対応

全版は各run.jsonに記録されたSHA-256と照合済み。最終の `results/runtime-validation.json` に対応を記録する。

- bootstrap: `source-versions/observe-v0-bootstrap.lua` と `source-versions/run-v1-natural.py`
- natural原版/候補: `source-versions/observe-v1-natural.lua` と同runner v1
- 4組のskip/held対照: 現在の `observe.lua` と `run_probe.py`（v2）
- `contract.py` は全11runで同一

v0→v1ではopeningの最初のtask15解除時刻を固定し、後続のtask15再利用を別eventに分けた。tick加算もopening寿命内に限定し、自然起動の進捗eventを追加した。

v1→v2では、終了captureの失敗時にも非zero終了するよう例外処理を修正した。元のv1はcomplete eventをcapture前に出していたため、capture失敗時にquitへ到達しない可能性があった。今回の完了済み自然2runはtimeoutなし・returncode0であり、最終pixels/RAMと全記録output hashが一致するので、その失敗経路は発生していない。

ほかのv2差分は、操作時刻を表示tickまたはVsyncで指定する機能、同tick画像採取、controller eventの入力基準記録、固定CUE hashとBIN参照先検査である。6byte候補処理、元命令gate、signal/音声/VM/BGM観測点は変更していない。自然2runをv2で再実行したという主張はしない。

必要な旧3sourceを保持し、現在のsourceと同一なv2 archiveの重複は公開allowlistから除外する。過去runを最新sourceで実行したものとして扱わない。

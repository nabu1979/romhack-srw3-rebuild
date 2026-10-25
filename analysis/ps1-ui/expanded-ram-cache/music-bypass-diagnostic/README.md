# Original-music diagnostic (not a final optimized release)

The user reported that resident v3 still has no sound at the manufacturer logo,
title and prologue. The successful-read receipt fix addressed a real job-slot
reuse defect, but did not establish the cause of this observed silence.

This single-variable diagnostic removes all ten music patch words from the exact
v3 loader manifest. The original read, poll, full low-RAM copy, sequence open,
three close calls, music-stage callback and raw-read completion instructions
therefore remain untouched. The 64 KiB core bytes, remaining 27 patch words and
their order, image/shared-pool logic, skip, prologue and Kai changes are retained.
Initialization still zeros the unused private high-RAM music state; it does not
invoke the music bridge or change the original music state.

- If sound returns, the additional music path is implicated; this does not yet
  identify which direct-read/copy/SDK boundary caused the failure.
- If sound remains absent, music-only restoration is insufficient and shared
  initialization/image interactions remain candidates.
- Neither result should be replaced by a model-only success claim. No replacement
  cache, new audio behavior or startup-delay investigation is included.

## Reproduce

With the exact private original UI executable and preserved v3 core restored:

```sh
python3 analysis/ps1-ui/expanded-ram-cache/music-bypass-diagnostic/build_music_bypass.py \
  --source private/chd8m-face-music-resident-v3 \
  --boot private/derived-ui/inputs/SLPS_025.30 \
  --out private/chd8m-music-bypass-v1
```

The output directory must be fresh. The recipe verifies the exact v3 core/CRC,
all original patch preimages, the exact ten-word removal set, unchanged remaining
patches and source preservation. Feed its core and manifest to the existing
resident chunk-loader media recipe in a separate fresh private output. Perform
the same limited-diff, inverse rollback, CHD verify and full extraction checks.
Do not overwrite v3 or earlier working media. No copyrighted input/output belongs
in this repository.

Use the same 8 MiB emulator setting and cold boot, not a state carrying old
runtime hooks. The user subsequently reported that everything was normal within two tested turns. This is limited user runtime evidence, not whole-game validation.


診断版CHD（347,580,486 bytes、SHA256 `f3eede3635a368cea15978498c06982fbd551a86a5e64be13d231b50dc2ff518`）を同じ非公開Driveへ4分割保存しました。全part再取得・再結合ZIP CRC・展開CHD hash一致を確認済みです。比較用v3四本の存在も再確認し、今回は既存版を削除していません。本人の2ターン確認で正常との報告あり。このCHD/core/manifestは以後変更せず、原consumer配置を保つ限定音楽chunk cacheの比較基準とします。

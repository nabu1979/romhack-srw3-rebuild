# Music semantic residency (8 MiB only)

This revision adds on-demand immutable music-record residency to the separate
shared-image core. No eager preload, startup ordering change, music wait removal,
or generic sector cache. It retains sources across maps while the fixed media
and running game instance remain unchanged. SPU RAM remains 512 KiB.

## Original boundary and ownership

- Original `571FC` resolves the archive record and its sector-leading bytes.
  Only its `5730C -> 5865C` request is adapted (backend 1, mode 6006,
  decode offset -1, original staging/capacity contract). Eligible records are
  at most 1 MiB; unsupported/capacity failures use original chunked loading.
- Key is exactly five words: `{2, archive record ID, aligned offset + leading,
  total length - leading, format version 1}`. Fixed media identity is enforced
  by the core's exact original-BOOT/build gate, not a sixth key word. Allocation
  includes leading bytes and sector padding. Image namespace is 1.
- Miss reserves and pins a whole record before the original queue reads it.
  Original allocator generation plus exact completed job fields are checked
  before publishing. Cache hits use the original music helper's completed
  out-of-range job representation; other workers are unchanged.
- A failed/stale read cannot merely publish-fail and leave a plausible partial
  header. While SDK DMA is busy it remains pinned and waits. Once idle, only
  the unpublished owned record's first eight bytes are cleared; the original
  `556BC` stage takes its `sequence_end < 9` error/pop branch, then aborts the
  reservation. No original file, result, or shared published record is modified.
- The SDK sequence object retains source pointers (`F1E6C -> F3F8C`); a resident
  source pin therefore survives successful open until the matching original
  `F1808` close. Old active and new loading records can be pinned concurrently.
- Bank open mutates its header (`FC46C`, including SPU-address-dependent fields).
  Therefore the original low-RAM bank-header work copy remains. The sequence
  bytes alone avoid the old copy, and the original SPU upload, stop/close/open,
  and playback operations remain. No multiple-live-SPU-bank policy is invented.
- Copy elision requires no existing active sequence owner. An unexpected owner
  appearing after elision keeps the new live pin held rather than releasing it;
  later admissions fall back. This bounded defensive leak is not a recovery or
  successful-reuse claim.

`contract.py` is a readable reference and includes additional archive/bank-table
checks; its Python parser is not called by the native hook. Native code relies on
the original fixed-version record resolver and SDK bank parser, checks the owned
record/copy bounds, and does not independently replace or normalize bank parsing.

## Shared pool / memory

Common pool: 64 variable extents in `80300000..80800000`, namespace-separated,
generation handles, reservation-before-publication, refcounts, eviction only at
zero pins. Pool APIs run on the ordinary main thread, never from CD IRQ callbacks.
The SDK writes the supplied destination directly to DMA3; the required 8 MiB
DuckStation RAM mask admits the high-RAM destination. This is source evidence,
not a measured transfer on the user's particular emulator build.

- Existing shared-image core is preserved, SHA recorded in `build_core.py`.
- Music bridge: `8020B000..8020BADC` (2780 bytes).
- Combined init: `8020BAE0..8020BB24`.
- Music state: `8021B000..8021B0A0`.
- Pool metadata: `80218000..80218C20`; image adapter state:
  `8021A000..8021A010`; existing image bridge state: `80214000..80214080`.
- Final core is 64 KiB. Linker verifies every inherited part hash, disjoint code
  and state ranges, all six new patch preimages, and preservation of the base.
- Init is original image init (legacy metadata only), shared pool, image adapter,
  music state zero, all before hooks are published. No second live image pool.

## Reproduction / evidence limits

From repository root, with the exact private UI BOOT restored:

```sh
python3 analysis/ps1-ui/expanded-ram-cache/music-resident-native/test_music_bridge.py
python3 analysis/ps1-ui/expanded-ram-cache/music-resident-native/build_core.py \
  --base-core private/chd8m-shared-image-v1 \
  --boot private/derived-ui/inputs/SLPS_025.30 \
  --out private/chd8m-music-resident-v1
```

Output must be a fresh private directory. The test runs emitted MIPS and the
shared allocator, plus a bounded original error-stage instruction slice read
privately from the pinned BOOT. CD/SDK/copy calls are ABI stubs. A-B-A yields two
read-stub calls, direct sequence pointers, mutable-header isolation, matching
close release, oversized fallback, stale/partial-read rejection, busy-DMA pin
retention, and held-live-owner behavior. See `MODEL_RESULT.json`.

No actual game, CD DMA, SPU audio, performance timing, or emulator save-state
compatibility was tested here. Old-state/different-media injection is not an
admitted persistence mechanism. Raw game data, private core, and original
instruction slices are not included in these authored source files.

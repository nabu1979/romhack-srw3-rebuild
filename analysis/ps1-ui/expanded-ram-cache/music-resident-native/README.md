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
- Combined init: `8020BAE0..8020BB4C`.
- Music state: `8021B000..8021B0A0`.
- Pool metadata: `80218000..80218C20`; image adapter state:
  `8021A000..8021A010`; existing image bridge state: `80214000..80214080`.
- Final core is 64 KiB. Linker verifies every inherited part hash, disjoint code
  and state ranges, all eight music patch preimages plus five face patch preimages, and preservation of the base.
- Init is original image init (legacy metadata only), shared pool, image adapter,
  face adapter init, music/face state zero, all before hooks are published. No second live image pool.

## Reproduction / evidence limits

From repository root, with the exact private UI BOOT restored:

```sh
python3 analysis/ps1-ui/expanded-ram-cache/music-resident-native/test_music_bridge.py
python3 analysis/ps1-ui/expanded-ram-cache/music-resident-native/build_core.py \
  --base-core private/chd8m-shared-image-v1 \
  --boot private/derived-ui/inputs/SLPS_025.30 \
  --out private/chd8m-face-music-resident-v2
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

## v1 completion correction / v2 closure

v1 notified only the ordinary replacement close at `557CC`. The original reset
close `5534C` and stop-command close `55FF0` also close the same `S+332` music
handle; v1 could retain a stale active pin after those operations. v2 routes all
three exact calls through the same post-close matching-handle release wrapper.
Other direct SDK close sites use the separate sound-effect handle family and
are unchanged. Original reset/stop semantics and shared published entries are
not cleared; only the matching active reference is released.


## Final combined v2

The separate face component contributes three parts at `8020C000..8020CF00`,
`8020D000..8020D67C`, `8020E000..8020E32C`, and five exact hooks. Its independent
adapter/bridge state is `8021C000..8021C010` / `8021C100..8021C180`.
The final linker includes these and checks all ranges against inherited skip,
image, pool, and music owners. Highest occupied code end is `8020E32C` (the CLI's
`code_end` field reports the last-added combined init end, not the maximum).
Final core contains 35 patches; original v1 core/media remain untouched.

The close regression checks each of the three original JAL preimages and invokes
its common wrapper with an active source, then loads/opens the next song with
direct sequence reuse. It does not execute entire reset or stop-command handlers.
`A_B_A_real_read_count` in the historical model schema counts **read ABI-stub
calls**, not actual CD reads. Actual audio and timing remain unmeasured.


## v3: successful-read receipt before reusable job-slot retirement

The reported v2 symptoms were no sound from the first logo and a later dialogue
wait while background animation continued. A concrete implementation defect was
reproduced: the original allocator can reuse a completed `8A` job slot, but v2
waited on that new job and then treated the changed generation as failure,
zeroing an already successful music record header. This establishes a defect,
not proof that it explains every reported symptom on the user's machine.

v3 observes only the original successful raw-read completion at `5A8F8..5A8FC`.
It reproduces `v1=8A; job.status=v1`, preserves live registers/stack, seals the
matching pending allocation handle/base/record/length/job/generation, then
returns to original `5A900`. Original queue-count decrement is unchanged.
The success flag is written last. Poll authenticates that historical receipt
before consulting a possibly reused slot; unfinished/foreign jobs cannot mint
it. New admissions and pending cleanup clear the receipt. Failed read handling
and active source pins remain; no global unlock or battle-only gate is added.

Focused old-v2 emitted instructions reproduce wait-on-unrelated-job followed by
successful-header destruction. The new test preserves the header and opens its
sequence after the same slot reuse; wrong job, generation, or allocation cannot
use the receipt. The original `556BC` stages and `55C58` command are executed
from the pinned private BOOT: header-copy stage, bank-upload stage, sequence-open
call, queue count to zero, and playback state `81`. CD, copy execution, SDK bank,
SPU, and sequence operations remain explicit ABI stubs. This is not sound output
validation or proof that the user's dialogue stopping point is fixed.

v3 core: 64 KiB / 37 patch words; music code `8020B000..8020BE1C`, combined init
`8020BE20..8020BE8C`, face maximum remains `8020E32C`. Existing 160-byte music
state contains receipt fields at offsets 80..104. v2 core/media are preserved.
Reproduce with the same commands above, changing output to the fresh directory
`private/chd8m-face-music-resident-v3`.

The SDK CD and SPU DMA paths retain full source/destination addresses; no fixed
2 MiB software mask was found in these finite paths. Official current
DuckStation DMA directions use the configured RAM mask. That does not establish
the exact user's emulator source revision or actual transfer correctness.

# Music raw-chunk retention with original low-RAM playback

The earlier whole-record/direct-sequence adaptation was isolated by removing
all ten music patch words. The user reported two turns normal on that diagnostic.
This identifies the prior music path as implicated, **not its precise fault**.
This replacement does not reintroduce its SDK/copy/close/poll/callback hooks.

## Bounded contract

- Only original calls at `5730C` and `55A04` to `5865C` are adapted.
  Their arguments, stack arguments, low-RAM destinations, saved registers and
  original sound-state updates remain unchanged.
- Initial eligibility: backend 1, mode `6006`, decode offset -1, sector-aligned
  file offset, logical length 1..0x30000, equal raw/decode destination, aligned
  destination and the entire sector-rounded range within `[801C0000,801F0000)`.
  All other requests use the original read unchanged.
- Fixed-media key: namespace **4**, archive 6, aligned file offset, logical
  length, format version 1. Namespace 2's old whole-record entries cannot match.
  Disc swaps or changing media under a running cache are not supported.
  Allocation and copy length are `ceil(length/2048)*2048`, including padding.
- A hit is permitted only with original CD queue count zero and SDK read
  remaining zero. It therefore does not overtake an earlier staging-buffer read.
  It pins the published chunk only for the synchronous CPU copy to the original
  destination, releases it, and returns job 8 (the original ready sentinel).
- A miss queues the original read. No high-RAM reservation or pin is held during
  that read. At the existing successful no-decode completion seam `5A8F8/FC`,
  the original status write is reproduced, then the pending job pointer,
  allocation generation, backend/mode/decode/offset/length/destination are
  checked. Only this success can reserve, copy, publish and release a cache entry.
  The original queue decrement at `5A900` runs once. Failure/retry paths are not
  hooked; cache failure never changes original read result or low-RAM contents.
- The normal worker computes its byte offset from sector LBA plus file offset;
  aligned offsets give zero intra-sector offset. Thus mode 6006's optional
  destination adjustment is zero in the admitted scope. Rounded copy size is
  precisely the original transfer size, not a guessed logical-only span.
- Shared-pool APIs run synchronously on the original main-thread worker, not in
  DMA/IRQ callbacks. Main-thread execution cannot enqueue another read while
  the CPU copy runs. Existing shared-pool eviction/refcount checks are reused.
  This cache has no active-sequence lifetime, close-hook or held-pin state.

The original sequence/bank full copy, original low-RAM pointers, bank mutation,
SPU upload, sequence open, normal/stop/reset close, queue polling and callbacks
are untouched. No SDK receives a high-RAM pointer from this adapter. Shared robot
and face residency, skip, Kai and prologue code remain unchanged. No startup wait,
preload, or eager loading is added; this is demand retention across maps/screens.

## Evidence and limits

`test_chunk_bridge.py` runs emitted bridge and shared allocator instructions,
plus private original `571FC`, the `55A04` caller block (including its stack
argument delay slot), `5865C/585A0`, existing allocation-generation observer,
and original successful completion/queue decrement instructions. Synthetic
A-B-A yields two original read calls; padded bytes and original sound-state
fields compare equal to the original caller with its normal enqueue. Subsequent
chunk destination includes the original leftover. Incomplete/stale requests,
queue/SDK busy state and wrapping/out-of-range destination do not get a cache hit.

This does **not** execute CD DMA, SPU or actual sound. It is not a claim that the
user's silence or dialogue symptom is repaired. The prior diagnostic and v3 are
preserved. No media generation or external upload is performed by this recipe.

## Reproduce (existing workspace inputs only)

```sh
python3 analysis/ps1-ui/expanded-ram-cache/music-chunk-cache-native/test_chunk_bridge.py
python3 analysis/ps1-ui/expanded-ram-cache/music-chunk-cache-native/build_core.py \
 --source private/chd8m-music-bypass-v1 \
 --boot private/derived-ui/inputs/SLPS_025.30 \
 --out private/chd8m-music-chunk-cache-v1
```

Builder requires exact diagnostic core/manifest, preserves all its 27 patch
words, appends only two read-call words and the two-word successful-completion
hook (31 total), checks original preimages, unused code, state non-overlap and
64-KiB core bounds. Old init is called unchanged, then only new metadata is zeroed.

# Proposal: raw image retention, original consumers unchanged

Status: archived, unimplemented research. The user accepted the current CHD as completed on 2026-10-25. No further investigation, implementation, build or deployment is active.

## Current working baseline

The user reported normal behavior within the tested range for the image-bypass /
music-chunk CHD `bd84cff4b85d738c3f4a0f4d1400bd7946391bb39bcfba73aca720897a735170`.
Keep this artifact, core and manifest immutable and usable. This does not specify
the exact tested scenes, audio correctness, performance or whole-game coverage.
It implicates the added normalized-image path or its interaction, not a precise
instruction-level cause.

## Proposed boundary

Adapt only the known robot read at `8006F490` and face read at `8006EB44`
to the existing `80058D8C` interface: archive modes 4/5, no worker decode (-1),
and their original raw destinations `801C8000` / `801C0000`.
Do not reinstate the nine normalized-resident load/draw/normalizer redirects.
Original caller state updates, decoder, normalization, palette processing,
VRAM placement, GPU transfer, BIOS copies and display packets remain original.
No graphics consumer receives an added-RAM pointer.

- Miss: issue the original request unchanged. Track robot and face separately
  by job generation; do not hold a cache allocation across asynchronous reads.
- Publish: only after actual successful payload read and original offset
  correction. At `5A88C..5A8D0`, nonzero intra-sector offset in modes without
  bit4000 causes the original move/copy to the original destination; the
  `5A8F8/FC` completion seam follows it. Index reads, failures and retries
  cannot certify a payload entry.
- Preserve the exact bounded post-read staging span, including rounded transfer
  and offset effects, not only an assumed logical body length. Resolve size
  and sector offset from the completed original request. Unknown/oversize
  spans are not cached. Explicit per-buffer bounds must be established before
  implementation; the low-RAM source must not alias an active different request.
- Hit: same fixed medium/archive/asset identity and format, copy immutable raw
  bytes back to the original staging address. Admit only when the original CD
  queue and SDK read counter are idle; otherwise enqueue normally.
- Shared-pool LRU remains pressure-based across screens/maps, with a distinct
  raw-image namespace. Pin only during CPU copy. Do not retain game state,
  packets or mutable GPU context.
- Extend the existing successful-completion observer once, preserving its
  original status write and queue decrement exactly once and the music path.
  The five allocator generation observers remain dependencies.

## Why a repeated-read saving is plausible

The known window stage0 explicitly calls both original asynchronous image
loaders. Those loaders retain their existing archive-index reuse, but this
bounded source path does not provide a multi-image payload-residency lookup.
Repeated executions of this path can therefore avoid the repeated payload CD
read after the first success. This is source-level opportunity, not a measured
frequency or timing result for every status screen. It intentionally does not
remove repeated decompression/normalization; those original operations are the
compatibility boundary after the observed regression.

## Minimum acceptance before any trial

Compare cold/repeat low-RAM bytes and original caller state for robot and face,
including nonzero sector offsets and original move/copy. Check simultaneous
robot/face requests, busy-queue fallback, failure/retry, slot reuse and capacity
eviction without wrong publication or duplicate completion. Existing shared
allocator checks can be reused. Runtime display, phase progression, audio and
speed remain user-test questions; model success must not be promoted to those
claims.

Disposition: retain the accepted completed baseline. This proposal is not an active next step. Do not implement it or revive normalized high-RAM consumption without a new request.

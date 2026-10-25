# Normalized image residency — first P_ROBOT window path

This implements the approved expanded-RAM redesign, **not** the paused generic raw-read cache. Multiple normalized unit images share a variable-size 5 MiB arena across ordinary screen/MAP changes. The first integration is the known window's P_ROBOT load/draw pair; face images and other callers retain their original behavior.

## What is retained and what is rebuilt

Entries contain asset ID and the original two-byte type prefix plus normalized body. The format/normalizer contract is fixed to `PX` or `pX`, selected start 0/count 1. Normalization can be partial: this implementation does not label the entire image catalog or every record of an asset as normalized.

A successful first original load and normalization publishes an immutable entry **after DrawSync(0)**. Later selected hits omit that robot's CD request, LZ decode, endian conversion, width normalization, pixel nibble conversion and palette conversion. The original placement calculation, current unit ID correction, VRAM transfer, palette destination copy, display packets and DrawSync still execute. No completed display packet or stale VRAM placement is cached.

## Ownership / fallback

- Load call `800990D8` and draw call `80099064` are the only adapted high-level window calls. Face loading/waiting remains untouched. Original robot drawing calls `8006F5A4/F0` use a private derived normalizer; unrelated raw callers preserve original normalization.
- All five direct allocator JALs in the exact approved BOOT are observed. Original allocator results and behavior are unchanged. Cold publication requires the same allocated slot/generation, successful state 8A, ordinary backend, mode4, no worker-level decode, positive length and expected robot/scratch destinations. A reused slot cannot certify an older selection.
- Cache hits are pinned through the actual draw. Publication happens after the original transfer fence; release occurs after the enclosing original draw returns. A cancelled pending selection is released only by its owning selection bridge, not an arbitrary consumer.
- If a hit's draw guard no longer matches, the adapter does **not** use stale raw staging. It invokes the original synchronous loader with the current unit ID into robot buffer `801C8000`, preserving prepared face data at `801C0000`. Busy/failed/empty reacquisition draws nothing rather than treating stale data as success.
- A normalized input with an invalid range/format never enters the original decompressor. Unsupported cold formats or provenance simply remain on the original path without publication.
- Core initialization clears pool metadata and generation/pending state before hook activation. Ordinary MAP/screen changes do not clear resident data. Changing media/build or restoring incompatible savestates is not supported by this component.

## Bounds / layout

Pool payload `[80300000,80800000)` is exactly 5 MiB. Sixty-four variable-size entries use first-fit holes and unpinned LRU eviction; entries are never moved while pinned. Metadata occupies 2,080 bytes at `80210000`; bridge state is 128 bytes at `80214000`. Input bodies must be positive and no larger than `0x2FFFE`, with source spans wholly within original RAM. Allocation failure preserves original rendering. No full-catalog capacity or optimal cache policy is claimed.

The existing core remains 32 KiB. The linker explicitly reserves its previous parts and adds pool code at `80203000`, derived normalizer at `80206400`, bridge at `80206B00`, then initialization code. Current code ends at `802079A4`. It checks exact BOOT, all nine call-site preimages, unchanged delay slots, nonoverlap, CRC/hash and full output readback. Old core/CHD are not overwritten. Derived game code stays in private outputs; the repository contains only authored recipes/tests and aggregate evidence.

## Evidence and limits

- `test_image_resident_pool.py`: actual emitted-MIPS synthetic A-B-A, pinning, LRU/arena eviction, bounds and ABI checks.
- `test_bridge.py`: allocation reuse, cold path, no-loader hit, pointer handoff, guard-change reacquisition, face-buffer preservation, failed/empty read handling. Original loader/draw calls are ABI stubs.
- `test_normalizer.py --boot PRIVATE_BOOT`: compares original normalizer instructions against cold/hit clone using two synthetic images A-B-A. GPU transfer arguments/bytes, palette and packet outputs match; hit does not call the decoder. The decoder supplies a synthetic decompressed body and GPU/DrawSync are stubs. Unrelated raw callers and invalid normalized range are checked separately.
- `normalizer_clone.py` verifies inversion from the **actual emitted output**, removing callouts and reversing branch/J relocations, rather than merely retaining input words.
- Narrow ownership/source review passed. **Actual game assets, emulator display, timing, speed improvement and full campaign behavior remain unverified.** No emulator was acquired/run and no real image catalog was decoded.

Reproduction uses the existing repository assembler and MIPS model. Private linking: `build_core.py --boot PRIVATE_BOOT --base-core PRIVATE_APPROVED_CORE_DIRECTORY --out FRESH_PRIVATE_DIRECTORY`. Media wrapping is a separate controlled step and must preserve the previous version.

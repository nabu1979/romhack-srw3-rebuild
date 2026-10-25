# Shared raw-read cache controller (isolated candidate)

Authored MIPS-I controller and synthetic instruction-model checks only. No original BOOT/CHD is changed here. Worker adapters, SDK completion side effects and final media integration remain separate prerequisites. No runtime speed or emulator execution is claimed.

## Capacity and lifetime

- Payload `[80300000,80800000)`: exactly 5 MiB, twenty fixed 256 KiB slots. A small read occupies one slot; effective byte utilization varies and at most twenty exact requests remain. This is a deliberately simple first implementation, not a measured optimum.
- Metadata `[80210000,80210540)`: 1,344 bytes, explicitly initialized before activation. Request scratch is separate. Suggested controller code begins `80206800`, remains inside the existing 32 KiB core; linker must validate all current parts, not merely these bounds.
- Payload is not zero-filled. An entry becomes valid only after the successful complete raw transfer and key have been copied. Metadata initialization invalidates every entry. Maps and screen changes do not reset the cache.
- LRU uses a monotonically increasing counter. Wrap rejects admission until a new cold initialization. One in-flight worker request pins the cache; no eviction or second admission occurs during it. This is not a multi-worker concurrent cache.
- Requests larger than 128 sectors (256 KiB), zero lengths, inconsistent offset/length, unaligned destinations or destinations outside original 2 MiB RAM fall back. A nonzero sector offset is supported by caching the entire sector payload, not just the logical bytes.

## Adapter ABI

The adapter constructs an authenticated aligned 40-byte request. The first eight words are exact cache identity: media identity, source identity, read mode, CD location, sector offset, logical length, sector count and job mode. Words 8/9 are destination and current-job identity, checked for pending ownership but not required to match a previously cached entry. The adapter must establish real source/media identity and permit only its proven ordinary-data backend: XA/video/unknown requests never call admission.

All exported functions preserve callee-saved registers and stack. `a0` is request pointer; `started`/`complete` receive original result in `a1`.

1. `init`: invalidate metadata; only called by the validated expanded-RAM core initialization.
2. `begin`: `1` means completed CPU raw copy to the new destination; `0` means normal read. A supported miss reserves one nonvalid slot and pending identity. Unsupported/occupied admission has no reservation.
3. `started`: record original CdRead return exactly `1`; failure releases only matching pending ownership, never publishes.
4. `is_hit`: identify the same pending hit request. This alone does **not** authorize skipping SDK side effects.
5. `complete`: pending sync leaves ownership intact; original `-1` aborts; original `0` publishes only a previously accepted miss. Hit completion releases ownership. Return value remains the supplied original result.

Wrong completion identity neither publishes nor clears foreign pending state. A lost worker lifecycle can therefore conservatively disable further caching until initialization; the adapter must close known abort/retry paths without unconditionally clearing another request. Source/media discard/reload invalidation may be refined later, but is not assumed solved or permanently excluded.

## Source seam correction

The verified payload call is `8005A558` (state 84 -> 87), with payload ReadSync at `8005A814`; `8005A4FC` is the index read and must remain outside this first cache. Success publication must precede original offset adjustment/decode/completion. Whether and how a cache hit can bypass physical read while preserving SDK command/status/callback semantics is under separate narrow source review. Do not install hooks based solely on controller-model success.

## Evidence

`python test_model.py` uses the existing repository MIPS model, synthetic buffers and no game data. It checks first/repeat, different destinations, exact LRU eviction, pending protection, read failures, offset/range boundaries and completion identity. `MODEL_RESULT.json` records the emitted code hash and explicit unverified integration/runtime limits. Original decode, SPU, rendering, result publication and queue completion are outside the controller and must remain unchanged, once only.

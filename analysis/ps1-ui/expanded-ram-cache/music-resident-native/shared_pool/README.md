# Shared typed image/music pool v2

Authored MIPS controller and image compatibility adapter. The frozen image-v1
sources and core are unchanged. A new private 64 KiB base core integrates this
pool; the music bridge is linked separately by the music owner.

- Shared payload: `80300000..80800000`, 5 MiB, 64 variable-size extents.
- Keys: five words `(namespace, ID, resolved offset, logical length, format version)`.
  Image namespace 1 uses ID plus fixed normalization version/start0/count1 scope;
  unknown decoded length is key zero, not the separate allocated byte count.
  Music namespace 2 uses resolved record identity and explicit padded allocation.
- `reserve(key*, bytes)` returns generation handle / pointer in v0/v1; reservation
  is not visible to lookup. `publish(handle)` retains its owning reference.
  `lookup(key*, minBytes)` returns handle/pointer and adds a reference.
  `release(handle)` affects only that published entry; `abort(handle)` only its
  still-private single-owner reservation. Stale handles fail.
- LRU evicts only published entries with zero references; active and loading
  entries never move. Counter wrap rejects rather than recycling old handles.
- APIs run on the original main worker thread, not interrupt re-entry. DMA may
  write only the reserved extent; the worker publishes after verified success.
- The image adapter preserves the old bridge ABI, owns one image handle, and
  copies prefix2 plus normalized body before publication. It never releases
  music references. Existing image bridge changes only its pool-call targets.

## Evidence and limitations

`POOL_MODEL_RESULT.json` and `IMAGE_ADAPTER_RESULT.json` are focused synthetic
emitted-MIPS tests: image A-B-A, old active music/new loading/image simultaneous
pins, abort, bounds, stale handles and LRU protection. No game assets are included.
No native game execution, audio result or speed improvement is claimed.

`build_shared_image_core.py` reads the approved private BOOT and frozen image-v2
core, writes only a fresh private core, checks all old parts, and verifies that
bridge differences are exactly pool JAL targets. It keeps the old unused image
pool's init (metadata-only) before initializing the new shared metadata and adapter.
The old pool is not referenced for allocations. Final music linking and media
integrity belong to the separate music/media stages.

Placements: pool code `80209000..80209998`, adapter `8020A000..8020A318`,
init `8020A400..8020A434`; pool metadata `80218000..80218C20`, adapter state
`8021A000..8021A010`. These do not overlap original image state or the payload.

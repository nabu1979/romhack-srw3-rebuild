# Resident chunk loader (integration preparation)

Extends the preserved Kai + nibble-CRC recipe for a manifest-fixed resident core
of up to 64KiB. No media has been built by this preparation. Final image/music
layout and hook manifests must be reviewed before integration.

The PS-X EXE remains 38912 bytes and owns [801E0000,801E9000), with entry801E8000
and unchanged stack. The 32KiB staging region is unchanged. BOOT header scratch
moves to staging start801E0000; all header checks finish before the first core
read reuses that space. Code/data may occupy all4096 bytes at801E8000..801E9000,
not the former2048 limit. No new low-RAM owner is inferred.

At most two contiguous, aligned chunks (each<=32768 bytes) are read through the
same open descriptor. Each exact-length read and CRC must pass before a critical
CPU copy; IRQ service resumes before the next BIOS read. Short/corrupt chunks
close the descriptor and fall back without hook publication, even if a preceding
chunk was copied. Close success and the complete copied-core CRC precede all
hook preimage checks, FlushCache, initialization and hook publication. Existing
2MiB probe failure still avoids opening the core file entirely.

The core range is [80200000,80210000) at most. Metadata/pool ownership and init
must be supplied by the final integration manifest, with no overlap. Payload
pool contents must not be treated as valid before their owner's initialization.
No BIOS high-RAM read, new tool, emulator execution, or startup-logo work occurs.

## Focused reproduction

```sh
python analysis/ps1-ui/resident-chunk-loader/media/test_loader.py \
  --support "$PWD/analysis/ps1-ui/opening-telop/native-fastforward-review"
```

The model stubs BIOS and CRC (the nibble routine is unchanged and separately
verified). It covers64KiB success, missing/short/corrupt reads including the second
chunk, copied-data corruption, preimage failure and2MiB fallback; it checks closed
files, zero premature hooks, restored probe values and intact wrapper code/data.
Additional successful32768/32772-byte cores cover one chunk and a short last chunk.
These are synthetic control-flow checks, not game execution or measured speed.

Media reproduction uses the existing `build(image,cue,resident_bytes,manifest,
output=None)` interface. Use this directory as PYTHONPATH and a fresh private
output only after the final core is approved. The inherited independent EDC/ECC,
whole-image inverse rollback, and CHD roundtrip checks remain mandatory. The
original Kai+CRC BOOT hash is unchanged; core SHA and per-chunk CRCs are derived
from the final supplied bytes, never arbitrary runtime values.

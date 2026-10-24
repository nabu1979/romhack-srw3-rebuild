# Kai spirit media variant

A separate version of the verified CHD8M v2 recipe. The original CHD, v2
candidate, expanded-RAM core and prior recipes are preserved.

Only the fixed Kai spirit transform is added after the six-update prologue
transform. The loader accepts only the resulting BOOT SHA
`1793dbf71adb27fbe32539751b606d69c4c3e0e12777c456edf7bde4424ba6cf`.
The complete core, runtime hooks, load geometry, low-RAM staging, capability
probe, cache protocol, heap and other media files remain unchanged.

Compared with the prior v2 candidate, BOOT differs by the one spirit-ID byte;
WRAP differs by four bytes encoding the regenerated body CRC. All other ISO
files, including SKIP and MAP_EFF, are byte-identical. The level remains 1.
This is structural verification, not execution of the new Kai variant.

## Reproduction

Use the pinned original BIN/CUE and unchanged resident manifest/core. Follow the
[base v2 recipe](../../battle-skip/chd-native-resumption/media/README.md#reproduce-the-verified-v2-candidate)
with `PYTHONPATH="$PROJECT/analysis/ps1-ui/kai-spirit/media"`, a fresh private
output directory and a new CHD filename. The import and `build` signature are
unchanged. No CLI, arbitrary patch offset, or arbitrary target hash is accepted.
Run CHD verify, extractcd and exact BIN/CUE comparison before delivery.

DuckStation Enable8MBRAM must be active before cold boot. Old emulator states
must not be resumed into the new image. This image does not enable expanded
RAM automatically. Unsupported 2MiB mode falls back without skip hooks, while
retaining both the prologue and Kai media edits. No emulator was acquired or
executed for this change; runtime confirmation remains with the user.

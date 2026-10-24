# Startup CRC: nibble-table variant

Separate from the preserved Kai and CHD8M v2 recipes. Only the bootstrap CRC
implementation changes: reflected CRC32 polynomial `EDB88320`, initial/final
XOR `FFFFFFFF`, and all header/body/core/copied-core byte ranges are unchanged.
Each byte uses two lookups in a generated 16-word table instead of eight bit
iterations. The wrapper code/data is 1764 bytes, within its original 2048-byte
budget; EXE allocation and staging do not change.

The Kai Lv1 spirit edit and six-update prologue are retained. Core bytes, game
code, runtime hook publication, I/O, ready waits and fallback rules are not
changed. CRC corruption detection is not cryptographic authentication.

`test_crc.py` runs the emitted MIPS instructions in the existing delay/load-aware
host model, comparing known/random and current BOOT/core inputs to zlib. It also
checks changed inputs do not match their original CRC. `test_loader.py` retains
the nine bounded success/failure publication checks (CRC and BIOS stubbed in
that separate control-flow test). No emulator or game execution is claimed.

The CRC routine instruction count changes from `72*N+7` to `21*N+9` for nonempty
inputs. This is an instruction-count reduction, not a wall-clock boot-time
prediction. Disc I/O, other startup work and emulator implementation still matter.

For media reproduction use the [base recipe](../../battle-skip/chd-native-resumption/media/README.md#reproduce-the-verified-v2-candidate)
with `PYTHONPATH="$PROJECT/analysis/ps1-ui/startup-crc/media"` and a fresh private
output directory/new filename. Inputs and resident manifest are the same as the
Kai variant; no arbitrary BOOT hash or patch offset is accepted.

## Focused test commands

From the repository root, use the existing model directory
`analysis/ps1-ui/opening-telop/native-fastforward-review` (its `mips_model.py` is
not an emulator installation). `PLAN` is the JSON returned by this module's
read-only `build(..., output=None)` call, saved privately. `KAI_BOOT` is the
fixed transformed BOOT SHA `1793dbf71adb27fbe32539751b606d69c4c3e0e12777c456edf7bde4424ba6cf`;
`CORE` is the unchanged 32768-byte payload SHA
`8f86991d69f8bc93c3a5969f079c81eb8c0619fb9f531b193b695503ea178720`.
No game input is committed with these scripts.

```sh
TEST=analysis/ps1-ui/startup-crc/media
SUPPORT="$PWD/analysis/ps1-ui/opening-telop/native-fastforward-review"
python "$TEST/test_crc.py" --support "$SUPPORT" --plan "$PLAN" \
  --boot "$KAI_BOOT" --core "$CORE"
python "$TEST/test_loader.py" --support "$SUPPORT"
```

Across the actual four checked ranges, modeled CRC instructions decrease from
93,487,132 to 27,267,108 (about 70.83% fewer). No end-to-end seconds are inferred.

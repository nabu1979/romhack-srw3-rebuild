# DuckStation 8MB CHD bootstrap / fresh media recipe

The v2 integrated payload and complete media readback have passed.
Runtime validation is delegated to the user; no emulator execution is claimed.
The old 2MiB preparation remains separately in `../media-two-mib-preparation`;
its larger heap-carve proposal was rejected and was never built.

## Target and capability gate

The supported configuration is DuckStation with its **Enable8MBRAM** setting
active from cold boot. This image does not enable expanded RAM, change MEMCTRL,
or promise support on a physical PlayStation, other emulators, or Android UI
variants where the setting is unavailable.

`resident_loader.py` emits a boot-only PS-X EXE loaded at 801E0000: the first
32KiB is explicit zero staging, code entry remains801E8000, and header scratch
is801E8800. Its own `probe_word` is explicit data within the wrapper, not an
inferred unused game address. Before any SKIP open/read, it saves that word at
uncached aliases separated by 0/2/4/6MiB, writes four distinct patterns, reads
all four, repeats with reversed patterns, and restores **all original words in
reverse bank order** on success or failure. In 2MiB mode the bank addresses alias
and the test fails without opening SKIP or publishing any hook. No probe value
is retained. BIOS loading has completed and resident I/O has not begun; IRQ
exclusion is not represented as a general DMA-stop mechanism.

The only accepted core allocation is [80200000,80208000), exactly 32KiB. Original
heap words are unchanged. A 2MiB fallback runs the original gameplay with the
independent prologue patch, not the new battle skip.

## Independent prologue change and publication

The original input BOOT is SHA-gated. `patch_boot` changes only six self-authored
prologue words before writing the candidate media: current R1 maximum2 becomes
maximum6 updates. All other BOOT bytes remain unchanged. Thus even a capability
failure retains the requested faster prologue. The candidate BOOT SHA is
`3aeebcd0acdf2065b0c2cb57c4d2c06a05029915c66e4e404fd5f90ef0fb057f`.

The wrapper checks complete header/body read lengths, geometry and CRCs. Only
a successful capability probe allows the separate core read into low-RAM
staging and its CRC check. BIOS/DMA never receives an expanded-RAM destination.
The CPU then copies the verified core to80200000 and checks its CRC again before
any hook or resident entry can run.
All target hook preimages pass before any hook is published. FlushCache precedes
optional resident init and another flush follows all publication under the
critical-state contract. Missing/short/corrupt core falls back without hooks.
A missing/truncated/corrupt target stops rather than jumping into incomplete code.
CRC is ordinary corruption detection, not adversarial authentication.

## Recipe inputs and output safety

`build_media.py` accepts original BIN/CUE, resident bytes, and schema
`srw-chd-resident-loader-input-v1`. Fields: `base_boot_sha256` (original input),
`resident_base`, `resident_end`, `resident_sha256`, `patches` (address/before/after),
`heap_unchanged:true`, `layout_reviewed:true`, optional `init_entry`.
The review flag records external source review; it does not replace code/source
identity. Final source/core/manifest hashes must be preserved together.

WRAP occupies sectors232456–232474 (38912bytes including header/staging).
SKIP begins232475 and occupies16 sectors.
All allocated sectors must be zero-filled, parity-valid, outside existing owners.
Root adds only WRAP/SKIP; SYSTEM changes only boot filename/length. Original
MAP_EFF, its directory record, other file extents and all unplanned raw sectors
remain identical. BOOT changes only the six prologue words, with sector EDC/ECC.

Default `build(..., output=None)` makes a read-only plan. Explicit output must be
a fresh unaliased private directory. Readback checks full ISO inventory, complete
payloads, independently calculated modified-sector EDC/ECC, exact full-image
difference, original preservation and inverse rollback SHA. Raw rollback sectors
remain private. This module does not invoke chdman or upload anything.

Focused synthetic MIPS checks cover success, core missing/short/corrupt, original
short/bad header, last preimage mismatch 2MiB alias fallback, and corrupted CPU-copy destination. All four probe
words are restored; 2MiB makes no SKIP open. The model checks load/branch delays
and register preservation. CRC uses zlib stubs in these control-flow tests;
this is not a new runtime or BIOS acceptance claim. The prior high-destination
BIOS-read candidate is preserved privately as v1 but is not the delivery build.

## Reproduce the verified v2 candidate

Use the same pinned inputs/tools and complete resident manifest. `$OUT` must be
absent and inside a private directory. These commands do not install tools.
Set absolute paths for `PROJECT`, `ORIGINAL_BIN`, `ORIGINAL_CUE`, `CORE`,
`CORE_MANIFEST`, `OUT`, and `CHDMAN`; the original CUE references
`SRW3_UI_20261013.bin`. If required, set `LD_LIBRARY_PATH` to the approved private
chdman dependency directory. Keep input hashes and the generated manifest.

```sh
export PROJECT ORIGINAL_BIN ORIGINAL_CUE CORE CORE_MANIFEST OUT
PYTHONPATH="$PROJECT/analysis/ps1-ui/battle-skip/chd-native-resumption/media" python - <<'PY'
import json, os
from pathlib import Path
from build_media import build
report = build(Path(os.environ['ORIGINAL_BIN']),
               Path(os.environ['ORIGINAL_CUE']),
               Path(os.environ['CORE']).read_bytes(),
               json.loads(Path(os.environ['CORE_MANIFEST']).read_text()),
               output=Path(os.environ['OUT']))
print(json.dumps(report, indent=2))
PY
CHD="$OUT/SRW3_UI_20261024_CHD8M_skip_prologue6x_v2.chd"
"$CHDMAN" createcd -i "$OUT/SRW3_UI_20261013.cue" -o "$CHD" -np 2 &&
"$CHDMAN" verify -i "$CHD" &&
"$CHDMAN" info -i "$CHD" &&
mkdir "$OUT/roundtrip" &&
"$CHDMAN" extractcd -i "$CHD" \
  -o "$OUT/roundtrip/SRW3_UI_20261013.cue" \
  -ob "$OUT/roundtrip/SRW3_UI_20261013.bin" &&
cmp "$OUT/SRW3_UI_20261013.bin" "$OUT/roundtrip/SRW3_UI_20261013.bin" &&
cmp "$OUT/SRW3_UI_20261013.cue" "$OUT/roundtrip/SRW3_UI_20261013.cue" &&
sha256sum "$CHD"
```

The checked v2 output is recorded in `BUILD_SUMMARY.json`: all commands exited
successfully, both roundtrip files matched exactly, and original/source hashes
were rechecked. This is media-integrity evidence, not emulator execution.

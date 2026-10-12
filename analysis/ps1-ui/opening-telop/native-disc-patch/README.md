# Fixed-extent native-telop disc patch preparation

Status: corrected candidate copy-v3 was accepted for a private trial disc, generated
in a fresh private directory, and verified byte-for-byte. Candidate copy-v1 remains
rejected. No game was executed by this package. Runtime behavior is a separate
validation task; this is not a distribution-ready release.

## Scope

Only the supplied, SHA-256-pinned SLPS-02530 raw image is accepted. The command-line
interface cannot override its image identity, sizes, ISO paths, extent LBAs, track
boundaries, or original payload hashes. It accepts exactly two same-size replacement
files after the caller supplies each reviewed replacement SHA-256. The candidate
hashes are also pinned in source, with explicit allowed EXE and scenario byte
spans and exact changed-byte counts. CLI hashes cannot authorize another candidate.
A source-level approval gate enables only accepted v3 for this private trial.
Changing candidate hashes or scope requires a new review.

- `SLPS_025.30`: LBA 230042, 1230848 bytes, 601 sectors
- `THIRD/3_SCE.BIN`: LBA 232093, 684344 bytes, 335 sectors
- Raw image: 579191760 bytes, 246255 sectors of 2352 bytes
- Track 1 ends at sector 232605; audio INDEX 00 is 232605 and INDEX 01 is 232755

The patcher parses the actual PVD/root/THIRD directory records and compares each
whole extracted payload with the already-extracted original. Both-endian values,
directory identifiers, single extents, no interleaving, duplicate paths, overlapping
target extents, sector addresses, Mode 2/Form 1 and exact data subheader variants
are gated. Both duplicated subheaders, original EDC, and both ECC planes must pass.
All 936 target sectors are checked, not only the few changed sectors.

`plan` changes nothing except an explicitly requested fresh JSON report. It records
file-byte change ranges, changed LBAs, field lengths/change counts and hashes, with
no raw payload or patch bytes. `apply` creates a fresh directory containing a new
`srw3.bin`, the byte-identical original `srw3.cue`, and a hash-only patch manifest.
Keeping the original basename inside a new directory preserves the entire CUE,
including its file reference and all index values.

For each changed sector only the actual file payload bytes and EDC/ECC may differ.
Sync, address, mode, subheaders, unused final-sector payload padding, all other
sectors, audio, and pregap are retained byte-for-byte. There is no filesystem rebuild,
LBA movement, root directory write, relocation, or whole-disc ECC regeneration.
A full-image comparison against the original plus planned sectors checks the copy.
The original is opened read-only and hashed again after inspection/application.

Outputs must be under this package directory and fresh. Existing paths, same-source
paths, symlinks (including parent aliases), hardlink output aliases, length changes,
unreviewed replacement hashes and anomalous media fields fail closed. On an I/O
failure a fresh partial output may remain; an output without a completed verified
manifest must not be used. This is a controlled local workflow, not protection
against a hostile concurrent filesystem actor.

## Commands

From the recovery root, using existing Python standard library only:

    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s opening-telop/native-disc-patch -v
    PYTHONDONTWRITEBYTECODE=1 python3 -O -m unittest discover -s opening-telop/native-disc-patch -v
    PYTHONDONTWRITEBYTECODE=1 python3 opening-telop/native-disc-patch/patch_disc.py inspect

After both replacements are ready and their exact scope is reviewed:

    python3 opening-telop/native-disc-patch/patch_disc.py plan \
      --replacement-exe <reviewed-exe> --expect-exe-sha256 <reviewed-sha256> \
      --replacement-sce <reviewed-sce> --expect-sce-sha256 <reviewed-sha256> \
      --report opening-telop/native-disc-patch/<fresh-plan>.json

Candidate v1 is rejected. Corrected v3 was explicitly accepted for private trial
copy generation. The exact accepted candidate is pinned; any further candidate
requires updated hashes/counts and explicit approval. For an authorized fresh copy,
change `plan` to `apply` and add
`--output-dir opening-telop/native-disc-patch/<fresh-private-output>`.
Do not treat a valid media image as proof the native hook is correct.

## Verification

`original-inspection.json` records fixed original identity, directory confirmation,
936 target sectors plus four ISO descriptor/directory sectors, extracted-payload
identity, and unchanged source hash. It does not claim every sector in the original
image has valid ECC; unchanged media is preserved exactly, including any existing
non-target anomalies.

Synthetic fixtures include a 40-sector image with two files, nonzero final-sector
padding and an audio-like tail. Their raw content is generated during tests and
removed afterward. Independent CRC bit-loop and RS long-division implementations
check the equation-solver encoder. Negative tests flip each of the 280 EDC/P/Q
bytes, either subheader copy, header bytes, payload, form flags, duplicate/multiple
extents, aliases, lengths, hashes and unplanned output bytes. No fixtures contain
extracted game data. All validation uses explicit exceptions, including under `-O`.

`publication_manifest.json` is a local allowlist, not publication. Real BIN/CUE,
EXE/SCE, ROM, BIOS, saves, raw sectors, screenshots, and output directories must
never be added to it. No repository, GitHub, Drive, or user save was modified.

## Generated private trial image

- Directory: `private/disc-copy-v3/`, relative to this package
- BIN SHA-256: `9e0205243a6fc54beafe5a08969b74739d1bd82ee8b484de7b566532a2151a1d`
- CUE SHA-256: `461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0`
- Changed LBAs: 230477, 230478, 232099
- Changed payload bytes: 323 in the callback region and 6 scenario voice-case bytes
- All 246255 sectors compared; all other bytes identical
- The whole 32104800-byte pregap/audio suffix is unchanged
- Output ISO extraction hashes match the exact accepted EXE/SCE candidates

`disc-copy-v3-manifest.json` contains the approved contract, source hash, per-field
change counts, hashes, and copy verification. `verify_copy.py` independently reads
the two whole images, checks permitted offsets, and uses the synthetic reference's
bitwise CRC and polynomial-division ECC encoder on both original and copied versions
of the three changed sectors. Normal and optimized independent verification agree.
This additional check does not run an emulator or depend on CHD validation.

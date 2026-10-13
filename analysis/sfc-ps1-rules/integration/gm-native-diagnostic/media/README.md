# Phase66 private GM diagnostic media preparation

This directory contains selfcode and scalar verification reports only. Merely
running the default plan never writes an EXE, BIN, CUE, sector dump, or emulator
state. No emulator is launched. Actual media creation requires the explicit
`--generate` flag, after the parent confirms phase65 save/readback.

The replacement is the frozen phase65 1,652-byte whole-function candidate,
SHA-256 `8bc32a034d0a0823941939b6aab0a88cebea9a9e19a8dabe63f1777e470e69c1`.
The generator and compaction source remain unchanged. A scoped in-memory input
resolver maps the generator's one permitted original EXE input to `--exe`.
All frozen artifact hashes and the frozen manifest hash are checked before use,
and their full identities plus original input identities are checked afterward.
Numeric `candidate_labels` and `candidate_mapping` are included in the report.

## Read-only plan

From the recovery workroot:

```sh
python -B private/phase66-gm-native-diagnostic/media/prepare_media.py \
  --exe private/inputs/ps1-original.exe \
  --bin private/inputs/ps1-original.bin \
  --cue private/inputs/ps1-original.cue \
  --phase65-root private/phase65-gm-static-gate
```

An optional `--report /fresh/path.json` writes only a fresh scalar report.
Input paths, phase65 root, and both encoder-source paths are configurable;
content identities are fixed. Existing destinations and path aliases are refused.

## Explicit generation, only after parent release

Use the same arguments plus:

```sh
--generate --output private/phase66-gm-native-diagnostic/media/trial-01
```

The fresh directory receives `phase66-gm-diagnostic.bin`,
`phase66-gm-diagnostic.cue`, and `phase66-gm-diagnostic.exe`.
`media-manifest.json` is written last, only after full verification. A partial
directory without that completion manifest must never be used for native runs.
The program never overwrites or deletes an existing output; select another fresh
directory for an authorized retry.

The BIN is copied sector by sector, changing only the function's user bytes at
LBAs 230257 and 230258 plus their required EDC/P/Q. All 246,255 sectors are then
compared, requiring every other byte to remain unchanged. Candidate and original
changed sectors pass both the production encoder and the independent bitwise
CRC/polynomial-long-division ECC encoder. EXE file size/header, ISO directories,
file extents, CUE tracks/indices, pregap, and audio remain unchanged. Only the CUE
FILE basename changes to name the new copy. The candidate EXE changes 1,211 bytes
within offsets `[0x6BD98,0x6C40C)` and no others.

Normal cold boot is required. SYSTEM.CNF remains at LBA230643, booting
`cdrom:\SLPS_025.30;1`; EXE remains at LBA230042. Do not restore an old emulator
snapshot, which could replace loaded candidate code with original code. Dispose
of test cards by the separately authorized run policy; this tool never reads or
modifies cards.

## Preserved encoder source provenance

Both files under `pinned/` are exact selfcode from repository
`nabu1979/romhack-srw3-rebuild`, commit
`4099439b3a0b43a844a9874693a55290eb0daadd`, directory
`analysis/ps1-ui/opening-telop/native-disc-patch/`:

- `patch_disc.py`: SHA-256
  `250ef161562072a86f32e2edb5947d98e03e988b08a913104964073934ce331b`
- `test_patch_disc.py`: SHA-256
  `fffe7b1e80a07e20e5193e04c1b822ffe9d36fa135c36d0aae220213c6f49f42`

Only their generic parsing/checksum functions are imported. Their historical
CLI/apply routines target another candidate and must not be run for phase66.
The parent-frozen phase65 manifest SHA-256 is
`12e26b3e4deb70fdb4987f6e618d2594c25ff09f1fb8fc204922610c9c07d5bd`.

## Read-only tests

```sh
python -B -m unittest discover \
  -s private/phase66-gm-native-diagnostic/media -p test_prepare_media.py -v
python -O -B -m unittest discover \
  -s private/phase66-gm-native-diagnostic/media -p test_prepare_media.py -v
```

Tests use generated synthetic bytes and virtual streams in memory. They create
no temporary files and do not invoke generation. They test both encoders, each
checksum-byte corruption, range/header guards, the full-stream comparator,
missing/extra/incorrect sectors, source pin/identity guards, and fresh paths.
Native behavior, before-call observation, and the external save/readback gate
are outside these media tests.

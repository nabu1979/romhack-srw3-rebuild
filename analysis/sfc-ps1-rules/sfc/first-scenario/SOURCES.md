# Sources and provenance

## Authoritative input

Owner-provided, headerless 1,572,864-byte SFC input. SHA-256:
`1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34`.
The input was read from the owner's restored private working copy. No game ROM,
font, decompressed map, complete script or save is part of this public directory.

## Existing repository material reused for orientation

Pinned commit: `ba21c5f3e4dbc7838f7eacfd639a3c78d197323e`.

- [SFC report](https://github.com/nabu1979/romhack-srw3-rebuild/blob/ba21c5f3e4dbc7838f7eacfd639a3c78d197323e/analysis/sfc-ps1-rules/sfc/REPORT_ja.md): exact input identification, LoROM mapping, pilot/unit stat pointer locations.
- [Name-mapping report](https://github.com/nabu1979/romhack-srw3-rebuild/blob/ba21c5f3e4dbc7838f7eacfd639a3c78d197323e/analysis/sfc-ps1-rules/sfc/name-mapping/REPORT_ja.md): Amuro/Gundam identity, name-category resolution, font pointer/layout, initial main-VM locator.
- [Selected-name renderer](https://github.com/nabu1979/romhack-srw3-rebuild/blob/ba21c5f3e4dbc7838f7eacfd639a3c78d197323e/analysis/sfc-ps1-rules/sfc/name-mapping/render_selected_names.py): method for private, bounded original-font visual verification. Only three additional pilot/unit pairs were added to the public evidence.
- [Linear decoder](https://github.com/nabu1979/romhack-srw3-rebuild/blob/ba21c5f3e4dbc7838f7eacfd639a3c78d197323e/analysis/sfc-ps1-rules/sfc/disasm65816.py): dependency-free inspection aid, reused privately. M/X entry state and code/data boundaries were selected manually; linear output itself is not a reachability proof.
- [Implementation choices and gates](https://github.com/nabu1979/romhack-srw3-rebuild/blob/ba21c5f3e4dbc7838f7eacfd639a3c78d197323e/analysis/sfc-ps1-rules/integration/IMPLEMENTATION_COST_AND_GATES.md): SFC as content authority, PS1 execution requirement, A/B/C undecided, no game-body implementation authorization.
- [Source handling](https://github.com/nabu1979/romhack-srw3-rebuild/blob/ba21c5f3e4dbc7838f7eacfd639a3c78d197323e/analysis/sfc-ps1-rules/SOURCES.md): external author research is a locator, not authoritative bytes for this revision.

The prior repository contained no SFC scenario-layout parser. The new bounded
parser, compression model, tests and report are self-authored for this one scene.
No new external executable, ROM, BIOS or complete disassembly was downloaded.

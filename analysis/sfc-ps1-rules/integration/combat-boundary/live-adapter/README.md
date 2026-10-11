# Read-only live combat input boundary

See [REPORT_ja.md](REPORT_ja.md) for the findings, exact contracts, and remaining gates.

This portable standard-library package reconstructs one already captured PS1 normal attack/counter exchange from its immutable input snapshot. It does not patch a game or run an emulator. No EXE, ROM, RAM, snapshot, save, font, or screenshot is included.

## Files

- `live_adapter.py`: exact-input extractor; separate native/SFC models; missing target inputs fail closed
- `evidence.json`: selected scalar identities, stats, source hashes, arithmetic, and unresolved fields
- `verify.py`: public scalar validation; optional original-input re-extraction
- `test_live_adapter.py`: synthetic boundaries, public replay, and negative controls
- `terrain-semantics/`: original UI label/consumer proof and bounded terrain contract
- `REPORT_ja.md`: Japanese report

## Public checks

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_live_adapter.py
PYTHONDONTWRITEBYTECODE=1 python -O -m unittest -v test_live_adapter.py
PYTHONDONTWRITEBYTECODE=1 python verify.py
(cd terrain-semantics && PYTHONDONTWRITEBYTECODE=1 python -m unittest -v)
```

Public validation replays saved scalar data. It does not prove that unavailable private originals have been checked on the reader's machine.

## Exact-source check

Supply the exact owned revisions and the existing battle24 input and event capture identified by hashes in `evidence.json`:

```sh
PYTHONDONTWRITEBYTECODE=1 python verify.py \
  --exe OWNED_BOOT_EXE --ram EXISTING_BATTLE24_INITIAL_RAM \
  --rom OWNED_SFC_ROM --events EXISTING_BATTLE24_EVENTS
```

Add the same arguments to `live_adapter.py --output NEW_JSON` to make a new extraction. Existing output paths are refused, including source paths, symlinks, and hardlinks. All scripts are relative-path portable; private input paths are CLI arguments.

The adopted target policy excludes weapon upgrades on both sides; original PS1 stage data remains unchanged diagnostic provenance. Prepared damage cores are325/357 and hit cores99/86 for this bounded input. No menu/cost/display implementation is performed.

Prepared/core readiness, final damage/flags, actual hit/miss, and live game integration are separate fields. An observed native result match is not a completed SFC battle port.

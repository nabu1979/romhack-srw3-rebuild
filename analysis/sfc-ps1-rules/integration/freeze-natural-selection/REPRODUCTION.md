# One natural SFC Freeze Beam selection observation

The observed input was cold boot → ordinary START/prologue/dialogue → cursor to the initial (4,21) actor → A. No unit movement or combat was executed. The initial actor's six weapons were all marked rejected; its command UI showed 移動 / 精神 / 能力 and omitted 攻撃. This is a first refusal, not an accepted target or a Freeze Beam name-menu observation.

The saved `controller-plan.json` records each disposable-state segment. Each private receipt includes input ranges, source state hash, original ROM before/after hashes, and output hashes. The saved state is taken after normal serializer synchronization; frame-end observation and after-serializer state are recorded separately. They must not be treated as the same instant.

## Required private inputs

- Exact user's original 1,572,864-byte SFC ROM; SHA256 in evidence/launcher.
- Approved bsnes115 source at commit 78474e5d39f58872dc21aca18cf9eb583b147fe7 and its already verified local core objects 0.o..32.o. The prior frontend-provenance JSON supplies the object and compile-API pins.
- The same official package's 64-byte IPL, separately restored and provenance checked. No synthetic IPL or alternate version is accepted.
- The naturally reached preselection snapshot; its hash is in evidence.json. No game-owned/user save is opened or overwritten.
- A normal LoROM manifest with ROM size 0x180000 and volatile SRAM size 0x2000. The SRAM is emulator-local and is not persisted to any original path.

No ROM, firmware, RAM, snapshot, screenshot, third-party source copy, or executable is included in this directory.

## Frontend and instrumentation

The initially restored game frontend referenced a CPU researchInstruction hook absent from the pinned extant core. First, a minimal controller/video/frame-reader frontend was linked with the unchanged existing objects and used for the natural episode. For the exact two-frame selection replay only, the normal instruction path in a private copy of cpu.cpp was wrapped with a before/after callback. Existing source, headers and objects remained unchanged. This replaces only linked object22 in the observer executable. CPU interrupt handling, coroutine entry, scheduler, emulated registers and RAM are not modified by the observer.

`build_frontend.py` verifies the prior provenance hashes and a full cpu.cpp hash, then builds one common frontend plus stock and passive-observer binaries into a new private directory. It never downloads, installs or executes the emulator. frontend.cpp preserves GPL-3.0-only from the restored frontend; observer/build/aggregate/test code is self-authored. The existing [GPL license text](../../sfc/frontend/COPYING) accompanies the frontend within this repository.

Example build (substitute existing private locations):

    python build_frontend.py --provenance /private/frontend-provenance.json --upstream-dir /approved/bsnes/upstream --objects-dir /approved/bsnes/build --output-dir /private/new-build

The observer's `--selftest` checks five source/reject guard cases and eight event-classifier cases without starting the emulator. `replay.py` verifies exact ROM/IPL/checkpoint and binary hashes, runs the SAME checkpoint and two A-held frames for stock/off/on, and compares raw WRAM, PPM, synchronized state and frame JSON hashes. Only outputs in a fresh private directory are written.

    python replay.py --rom /private/original.sfc --manifest /private/manifest.bml --ipl /private/ipl.rom --state /private/seg10_cursor_koji.state --build-dir /private/new-build --output-dir /private/new-replay

The completed observation's original filenames use replay_v2_{stock,off,on}. `aggregate.py --private-dir /private/phase62-natural-selection --output /private/new-evidence.json` verifies that original trace and emits only scalars/counts/hashes. Its event validation checks all selected bindings, strict lifecycle ordering, all 64 probes within the call, the six actual callee/cache entries, and DP+$2E=6. It rejects missing/duplicated/reordered/binding-changed evidence. Public tests use entirely self-authored synthetic metadata.

    python -B -m unittest -v test_aggregate
    python -B -O -m unittest -v test_aggregate

## Observed scope

At source byte index12, natural current EN is200, selected cost5. Maximum EN is not established. Equipment slot4 corresponds in this episode to runtime order4/cache BYTE index8; it is not a general slot/index identity rule. Initial robot36 is identified through the existing first-scene deployment, pilot45/position and mount-order binding, not an unverified direct RAM robot-ID field.

At 0098C7 the actual context is M16/X16, binary arithmetic, DP0, DBR1, native mode. All64 candidate probes match the entry snapshot:39 absent,9 relation-mask failures,16 distance failures. There are zero accepted candidates or vector writes. 00992F and caller009884 both have Cset; 00988D changes this mount from2022 toA022. The known consumption boundaries02D1B2/02D53C/02DE86 were not reached and unit12 EN did not change in the two-frame replay. This does not prove all battle writers, full general eligibility, total cost, surcharge order, or exactly-once consumption. No native adapter or excluded parser/helper/skip work is connected.

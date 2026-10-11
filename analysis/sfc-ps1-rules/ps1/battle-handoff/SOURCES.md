# Source identities and reproduction scope

- Owner-provided SLPS-02530 disc: BIN SHA-256 `e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7`; boot EXE `c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7`.
- Previous repository state: commit `ba771dc098e5ee60c559ec47cbc9b45c66f49dcb`. [Natural phase reproduction](https://github.com/nabu1979/romhack-srw3-rebuild/tree/ba771dc098e5ee60c559ec47cbc9b45c66f49dcb/analysis/sfc-ps1-rules/ps1/phase-trace), [local result ownership tests](https://github.com/nabu1979/romhack-srw3-rebuild/tree/ba771dc098e5ee60c559ec47cbc9b45c66f49dcb/analysis/sfc-ps1-rules/ps1/result-ownership), and [static result address audit](https://github.com/nabu1979/romhack-srw3-rebuild/tree/ba771dc098e5ee60c559ec47cbc9b45c66f49dcb/analysis/sfc-ps1-rules/ps1/result-boundary).
- PCSX-Redux build396 / commit `9272f4405b38affe1cf0a866691f43e628cb4a99` and bundled OpenBIOS were restored from the same previously authorized official asset. [Fixed provenance](https://github.com/nabu1979/romhack-srw3-rebuild/blob/ba771dc098e5ee60c559ec47cbc9b45c66f49dcb/validation/ps1-tools/evidence/stage2-tool-provenance.json), local hash identity in `tool-reuse.json`.
- Primary observer API: [pcsxffi.lua at the exact Redux commit](https://github.com/grumpycoders/pcsx-redux/blob/9272f4405b38affe1cf0a866691f43e628cb4a99/src/core/pcsxffi.lua). GPR names are r0/s8, not zero/fp. The CPU write cause is `Lua Breakpoint`; it is a pre-store notification. [Previously bounded API audit](../phase-trace/OBSERVER_API.md) remains applicable.

The fresh reproduction used the existing 18-slice action sequence, then the 31-slice controller/observer sequence in `runtime-manifest.json`. The only battle began in slice24 and returned to map in slice31. Additional startup/observer syntax checks and a one-frame deferred-restore smoke were not battle cases. No retail BIOS, pre-existing owner save, RAM/register patch, or injected game executable was used.

The displayed identity GM / Hayato and the final map return were checked in private captures. Public files retain pixel hashes and a written observation, not the images. The numeric verifier does not independently establish what was displayed on screen.

## Local reproduction

1. Reproduce the previous `phase-trace` run01..18 with exact owned inputs and the approved fixed Redux/OpenBIOS. Keep each new card/snapshot private.
2. Feed each `runtime-manifest.json` row's frames/actions to `run_battle.py`, passing the previous natural snapshot/card copies. Every output directory must be new. Do not restore the old card or game original in place.
3. `summarize_battle.py PRIVATE_DIRECTORY --output NEW_OUTPUT_DIRECTORY` creates only numeric/hash evidence. The source expected exactly these 31 slices, not an arbitrary full-game trace.
4. `python -B verify_public_evidence.py .` verifies the checked-in selected observations without game inputs. `python -B test_public_evidence.py .` runs negative controls; repeat with `-O`.
5. With private captures retained, `verify_private_capture.py PRIVATE_DIRECTORY . --observer observe_battle.lua` checks full RAM/snapshot links, reconstructs observed state samples and store bytes, and audits the projection. This is separate from public hash-declaration verification.
6. `audit_observation_points.py OWNED_BOOT_EXE --output NEW_JSON` rechecks the original-build static witnesses. `test_audit_observation_points.py OWNED_BOOT_EXE --analysis-root .. --output NEW_JSON` checks its gates/output safety in normal/optimized modes.

No game/BIOS/tool binary, font, terrain matrix, full script, memory dump, screenshot, card or snapshot is included. Emulator notification coverage and the one-battle scope remain limits, even when the saved evidence checks pass.

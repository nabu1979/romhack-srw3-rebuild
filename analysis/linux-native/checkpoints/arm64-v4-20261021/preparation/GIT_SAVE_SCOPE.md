# Eligible save scope — review list, not upload

Only authored recipes and sanitized evidence. No remote write or package assembly was performed by this review. Re-fetch latest main before authorized save, preserve concurrent updates and read back all saved files.

## Authored preparation files

- README.md, GIT_SAVE_SCOPE.md
- prepare.py, CMakeLists.txt, native-target.cmake, configure.sh
- audit_compile.py, audit_elf.py, build_owner.py, owner_smoke.py
- launch_arm_trial.py, arm_trial.py, launch_arm_seeded.py, arm_cold_trial.py
- collect_pairs.py, collect_cold.py, assemble_owner_package.py

These are build/test instructions, not copied game source. Cold harness and aggregate now record the bounded result with raw differences retained; independent review and parent confirmation gate package assembly. Do not copy the private folder wholesale.

## Sanitized evidence

- ARM_PAIRS.json: selected numeric metrics, row/snapshot/log hashes, audit counters and comparison caveats; no RAM byte dump.
- WEBP_LINK_FIX.json: adapter/link fix and integrity evidence, no object payload.
- OWNER_PACKAGE_INPUTS.json: allowlisted private input names/hash/size/mode and licence provenance, not binary content.
- tooling/CANDIDATE_TESTS.json: assertion counts and source/build hashes.
- owner-build/ELF_AUDIT.json and COMPANION_FILES.json: ELF/dependency properties and hashes only.
- arm-owner-smoke-2/RESULT.json: bounded sampled no-listener evidence, not game-validation proof.
- arm64-v4-package-setup-qa/RESULT.json: four test commands/log hashes, 108 executions, source preservation and mock-only scope.
- Future package-result JSON only after authorized assembly/readback succeeds; currently not assembled.
- ARM_SAVE_COLD.json: bounded cold Continue UI/persistent-field result, retained raw differences, and separate failed/interrupted attempts; no raw PST/card data.

Use clear relative repository destinations. Raw logs are not automatically suitable merely because they are text; save selected sanitized findings. The root preparation README is concurrently parent-owned; this review did not overwrite it.

## Excluded from Git

No ELF/object/archive/shared library, toolchain package, generated game C, BIOS image, CHD/CUE/BOOT/ROM/ISO, PST, card, raw RAM, texture/pixel assets, screenshot/audio, ZIP, player settings, selected-disc pointer, cache or runtime capture. Exclude __pycache__, .test-work, build trees and entire package/tooling directories. Companion profile.h belongs only to the private package, not this authored-source list. Existing third-party notices do not grant rights in the game's code/data.

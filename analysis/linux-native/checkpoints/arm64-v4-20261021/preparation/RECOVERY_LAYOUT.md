# ARM64 v4 checkpoint recovery layout

The repository checkpoint is an archive of authored recipes and sanitized evidence, not a runnable source checkout and not a game package. Do not execute recipes directly from the deep `analysis/linux-native/checkpoints/arm64-v4-20261021/` path: their `parents[2]` root calculations intentionally expect the original private workspace layout.

Restore `tooling/` to `<workspace>/private/arm64-v4-tooling/` and `preparation/` to `<workspace>/private/arm64-v4-preparation/`. Restore the explicitly mapped reference files to `<workspace>/private/arm64-v4-package-reference/`. The save map's `restore_to` field records each intended path. Evidence files are inspection records; where a recipe consumes one, restore it to that same relative path, never infer its location from its display filename.

The recovery workspace separately requires the owner's existing private generated game tree, framework and patched software source, host CMake/Ninja/Python tooling, vetted v4 candidate and baseline overlays, and owner-provided disc assets. These are deliberately not present in this checkpoint. Exact hashes in the records describe prerequisites; they do not provide the payloads. A clean rebuild is required; no host/x86 object can be reused in ARM compilation. Original input fixtures/cards must not be recreated from numeric metrics or hashes.

Tooling `receipts/` contains the 13 actual local files used in this build. All correspond to the pinned repository commit, with one additional trailing LF introduced during earlier materialization. `RECEIPTS_REVERIFY.json` separately records original Git blob SHA and current local SHA; do not claim the local receipt bytes equal the original Git blob. No package identity/hash or executable statement was changed by that terminal LF.

The package references are the unchanged `portmaster-first-run` helper/launcher/notice/profile fetched from the pinned repository, with a readback manifest. The fresh packager copies only the explicit allowlisted inputs, never a previous package directory. Runtime dependencies/notices are identified by `OWNER_PACKAGE_INPUTS.json` and `REFERENCE_LINKS.json`; binaries/assets and actual external package payloads remain private, outside Git.

`collect_cold.py` and `ARM_SAVE_COLD.json` now record bounded ARM-produced suspend save / cold Continue, no cold PST load, MAP return and normal controls. Raw actor/ammo differences and prior failed/interrupted attempts remain explicit. Their final hashes are included in the save map. Package assembly still requires parent confirmation of the independent review; the eventual package readback result remains pending until actual assembly and verification.

Before authorized remote save, recheck every mapped source SHA against the manifest, re-fetch latest main, preserve concurrent changes, and read back every target. The package and root project README are parent-owned. No remote write is performed by these mapping documents.

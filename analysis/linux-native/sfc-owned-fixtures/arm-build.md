# ARM SFC-owned private trial build

The reviewed `sfc_owned_ps1_selected_actions_fixed_v1` trial was compiled for
AArch64 using the existing audited Bullseye/GCC10 runtime. This integrates the
SFC-owned selected-action arithmetic trial; it is not a new ABI-expansion task.

- Output remains private: `private/bullseye-owned-trial-v1/SRW3_UI_Native_Prototype`
- Trial SHA256: `9a2a15d621c90f568a98330203833b8b22d524687c08e2d32c5cfdfff3f136fb`
- Size: 155,126,640 bytes
- Prepared shards 136 and 137 are replaced only in the new link command.
- Eleven authored C++ components are compiled with the existing ARM/C++17 flags.
- The other normal ARM objects are reused unchanged. All 457 checked original
  link inputs/settings/relevant generated sources remain unchanged.
- Original normal ELF SHA256 remains
  `f71379cf424d2951fc3558c46090d8b8fc24226e87a3f03aae095f760e1f47a9`.
- All 29 selected source/header/manifest/helper inputs are hashed individually in
  `arm-build-validation.json`. Canonical source-inventory SHA256:
  `2c932cfe012a3125efc9daedd7120b43881470936c270d7d39aed701647cbe93`.
- The four C ABI hooks (admit, evasion, barrier, publish) are defined in the ELF.
- No compiler warnings. Static version-needed/provider checks pass, with the
  unchanged maximum GLIBC_2.29 / GLIBCXX_3.4.26 / CXXABI_1.3.9. No RPATH/RUNPATH.

`build_arm_trial.py` defaults to a dry run. Pass the prepared private input and a
new private output directory. Add `--execute` only for an intended build:

```
python public/sfc-owned-fixtures/build_arm_trial.py \
  private/owned-prepared-v1 private/new-arm-owned-trial --execute
```

The helper rejects an existing output directory, mismatched baseline/prepared
hashes, an unexpected compiler or sysroot, an ambiguous compile/link command, or
anything other than exactly two replaced objects and eleven authored components.
All new objects, dependency files, logs and the executable go to the new output.
No original project source/build rules are edited and no post-build shell helper
is executed. Assets, BIOS, bundled mods and execution metadata are staged in the
same style as the existing native trial helper.

No game was run by this build step. The parent owns explicit opt-in environment,
private fixture paths, fresh writable state, normal display/control testing,
and hit/critical/miss result/map-return checks. Existing one-exchange restrictions
and failure-stop semantics apply; the build alone proves neither live behavior
nor unrestricted campaign/device support. No executable or game-derived source
is included in these public documentation files, and no GitHub operation occurred.

## Staging correction after the first ARM launch

The parent observed `cannot create mods directory: Not a directory` and exit 1
when the first ARM trial output used a top-level `mods` symlink. The parent
preserved that link as `mods.original-symlink` and replaced `mods` with an
independent `copytree` of the normal mods directory. The subsequent parent-run
critical fixture reached both visible results and map return. This observation
does not establish the underlying QEMU/filesystem/symlink failure mechanism.

`build_arm_trial.py` now stages future `mods` as a real independent copied
directory. Other asset links retain their behavior, which the parent reports
passed the current run. The existing running trial was not touched by this
helper correction, and no executable was rebuilt or rerun.

Five synthetic staging-only regressions pass: real independent mods tree,
unchanged normal tree after trial-file edits, preserved other asset symlinks,
independent metadata files, missing optional inputs, and refusal to overwrite
an existing destination (the first test covers both tree independence and
source preservation). Results are in `arm-staging-tests.json`; the complete
post-build record is in `arm-staging-validation.json`.

The earlier source inventory remains the exact build-time snapshot, including
the original helper hash. The updated helper hash is recorded separately;
rewriting that old inventory would misrepresent how the existing ELF was built.
All 457 original checked inputs and both normal/trial ELF hashes were rechecked
unchanged after the correction. No GitHub operation was performed.

The same read-only provenance check also found that five SFC-owned source/header
files have changed since this ELF was built: `backend_ranges.hpp`,
`owned_trial.cpp`, `owned_trial.hpp`, `prepare_owned_source.py`, and
`runtime_bridge.cpp`. Those edits were not made by this staging correction.
Their old/current hashes are recorded separately. Do not treat the unchanged
9a2a15… trial binary as a build of those newer source files; a later integration
requires its own prepared inputs, build and validation record.

The parent confirmed that the five source changes belong to the intentional
next-stage six-site commit-lifetime work. The existing ARM ELF and runtime
validation remain the four-site revision. No new ARM rebuild was requested.

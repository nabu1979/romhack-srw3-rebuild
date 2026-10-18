# ARM six-site SFC-owned commit-lifetime trial

This is the separate next-stage build of the reviewed SFC-owned selected-action
trial with commit-entry and commit-finish lifetime hooks. It preserves the
four-site ARM build and its build/runtime records.

- Private ELF: `private/bullseye-owned-trial-v2/SRW3_UI_Native_Prototype`
- SHA256: `8f8d120706b73d9feaa465b8502a42398b86ab40053f3bf719b7731701822996`
- Size: 155,147,584 bytes; AArch64
- Source: current reviewed public components plus `private/owned-prepared-v2`
- Two prepared shards rebuilt; eleven authored components compiled; all other
  normal ARM objects reused from the unchanged baseline
- Six hook symbols defined: admit, evasion, barrier, publish, commit_enter,
  commit_finish
- Six semantic splice sites: 8009426C, 8009461C, 80094D38, 80095194, 800957A8, 80095DA4
- Source/header/manifest/helper files individually hashed: 29
- Canonical source-inventory SHA256: `50d7352f0cf19ad28b19104f94d8df852245b9c5af0af6f42a02c6c8300cb5a5`
- Original normal ELF remains `f71379cf424d2951fc3558c46090d8b8fc24226e87a3f03aae095f760e1f47a9`
- All 457 checked original inputs remain unchanged
- Preserved four-site ELF remains `9a2a15d621c90f568a98330203833b8b22d524687c08e2d32c5cfdfff3f136fb`

`mods` is staged as an independent real directory by the corrected helper.
Other assets retain the previous symlink layout. The source inventory was
checked unchanged through compilation, link and final static validation. No
compiler warning was emitted. The source/build hash records for the four-site
trial were not overwritten.

Static version-needed/provider validation passes for the new ELF and its ten
DT_NEEDED providers, with maximum GLIBC_2.29 / GLIBCXX_3.4.26 / CXXABI_1.3.9.
No RPATH/RUNPATH is present. This reuses the existing audited ABI configuration;
it is not an additional compatibility-expansion effort.

Evidence: `arm-lifecycle-build-validation.json`, and private build logs,
commands, source hashes, normal-input hashes, hook-symbol listing, and full ELF
ABI audit within `private/bullseye-owned-trial-v2`.

Reproduction from the existing verified workspace uses the unchanged corrected
helper and a new private output directory:

```
python public/sfc-owned-fixtures/build_arm_trial.py \
  private/owned-prepared-v2 private/new-six-site-arm-trial --execute
```

No game was run by this build worker, no fixture was applied, and no GitHub
operation occurred. The parent owns runtime testing and any live-result claims.
Successful compilation/static linking is not proof of commit-lifetime behavior,
unrestricted campaign saving, subsequent battles, or target-device support.

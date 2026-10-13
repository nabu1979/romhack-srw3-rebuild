# Same-commit control/getter build

Official PCSX-Redux commit `9272f4405b38affe1cf0a866691f43e628cb4a99`. The getter-only patch retains the upstream GPL-2.0-or-later terms; the official source and license remain available from [the pinned repository](https://github.com/grumpycoders/pcsx-redux/tree/9272f4405b38affe1cf0a866691f43e628cb4a99). No upstream binary/source distribution or original game data is bundled here.

## Provenance and output

- Original build396 AppRun: `bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec`.
- Local unmodified control: `98de683d57bc92056e2eae007c988a93bbc08821dd5983a2412bf567725f8282`.
- Local getter: `8e0e8f4388f8b5174a193a2028e40e21407464de6a284c7f0e49be9395c37ffe`.
- Existing OpenBIOS: `23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f`.
- Patch: `d0b09b35a7dab52db949e3e16828782eb2d0c79b460f6ccffbca0b702b096f89`.

The control/getter use the same GCC/G++14.2 toolchain, official Release flags, Debian SDL3.2.10 and other pinned dependencies. Distributed build396 instead contains GCC15.2/SDL3.4.8 and different linking choices. Neither local binary is claimed to be its bit-identical reproduction. The finite three-way runtime comparisons are recorded in the parent report.

The preserved control was compiled first. Its 415 objects and dependency files were copied; the official make dependency graph selected exactly 56 objects affected by the three changed files. Dry-run and actual compile sets matched. The remaining 359 objects were byte-identical. This is a verified incremental build, not two independent clean builds. The embedded Lua file is included in the FFI object's dependency set. All copied dependency paths resolve in the getter tree without references back to the control tree.

All 6,741 tracked source files and 27 populated submodule pins were verified. Only the 3 getter files differ. Final ELF dependency graphs resolve 168 libraries plus each executable, all rehashed independently. The same DT_NEEDED/RUNPATH lists apply to both builds. This is static dependency resolution, not a guarantee of every optional runtime plugin.

## Dependencies

[Selected Debian packages](dependencies/selected-packages.json) retain official pool filenames, exact versions and SHA256. They were obtained from Debian's signed trixie metadata: existing `sqv` and archive keyring verified InRelease; the authenticated index hash and all 56 package hashes were checked. Extraction used only `dpkg-deb --extract` into a private sysroot. No system install, maintainer script, credential, permission or security-setting change was used.

[Pinned source dependencies](source-provenance/dependencies-pinned.json) distinguish 27 used gitlinks from unpopulated alternatives. Source/dependency inventories and signed metadata remain private reproducibility inputs; their hashes and selected values are retained in the manifests. The self-authored helpers fail if prerequisites or pins are missing rather than silently installing replacements.

## Reproduction in the prepared workspace

Restore these files beneath the existing `private/phase77-redux-fifo-build/`, with the pinned `upstream/`, getter-patched `getter-source/`, selected dependency sysroot, `logs/` and source-provenance inputs. `capture-source-manifest.py` generates tracked-file inventories; `verify-source-contract.py` checks the exact patch reversal, dependency pins and protected original hashes. Source reconstruction must use the official commit and pinned gitlinks, not a moving HEAD.

The recorded sequence is `build-pair.sh control`, `prepare-incremental.py`, `MODE=plan build-pair.sh getter`, `verify-incremental.py plan`, `build-pair.sh getter`, `verify-incremental.py actual`, then source/ELF final validation. These scripts do not start the emulator. Verification helpers using assertions explicitly refuse Python optimization; the separate fixture verifiers work in normal and optimized Python.

The source-root executables are used for fixtures because official `findResource` resolves their adjacent source resources. Preserved copies under `binaries/` have identical hashes but no adjacent resource tree. Set the private sysroot's library directory explicitly, retain the original pinned OpenBIOS and use isolated fixture profiles/cards. Detailed absolute paths and command logs remain private. The 6-line addition is only a read-count API: it does not consume FIFO data or change game/GPU/DMA logic.

## Recorded recoverable failures

An initial multiword LuaJIT flag was incorrectly quoted in the build recipe. It was replaced with one path-map flag without source changes. The next 4-worker compiler attempt was killed; identical source/flags completed at 2 workers. Both failures and the original source/build remain preserved. Final source, object, library and binary hashes are in the private audit and the [public build manifest](build-manifest.json).

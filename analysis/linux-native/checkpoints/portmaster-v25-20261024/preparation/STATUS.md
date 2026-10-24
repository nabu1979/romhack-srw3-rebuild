# PortMaster v25 distribution — preserved

The requested private PortMaster-format distribution is complete and preserved. The scope is the current v25 skip build plus the required ordinary-slot safety fix, not all-combat/SFC/project completion. Work stops after this deliverable; remaining feature work is not resumed.

Versioned layout: `SRW3 Skip v25.sh` beside `srw3-skip-v25/`. The first-run component checks the owner's supported CHD identity and preserves mutable settings/save data. The old `srw3/` installation is not overwritten. Shell syntax and 54 existing authored mock launcher/setup tests passed once; these mocks are not device/game verification.

The owner ARM binary is SHA256 `1e3ec7ebabe3f3e68163e6e2f2cbce27747573a06985655dc3f753a2135be07a`. Its copied main omits exactly debug-server and host-sampler startup calls; inverse-source proof and original artifacts are preserved. Eleven ELF closure objects and seven callback symbols are audited, no RPATH. The owner smoke reached the scheduler, observed no listener in sampled checks for at least45seconds, and exited0 after SIGTERM. This does not prove title/controller/audio or same-owner-binary gameplay.

The separately tested diagnostic ARM binary is SHA256 `44bbe975e96447442af9b412f2899dd8cf840cde28920713c04b59cd90296d5f`. It completed two original commits, withdrawal continuation, MAP operations and normal suspend-save/cold-Continue with no PST load in the cold run. Selected persistent fields match; one withdrawn HP0 ammo reconstruction difference remains raw-false. New linked/bit4/recovery contracts include host-only checks; these are not promoted into live-game coverage.

The ZIP includes the owner runtime, matching execution profile, approved OpenBIOS/license/framework icon, five audited application libraries and notices, launcher/setup, instructions and manifests. It excludes original ROM/CHD, retail BIOS, saves/cards/PST/raw RAM, game-derived generated source, toolchain and user settings. The device needs PortMaster and an appropriate ARM64 Linux environment, not a development/compiler setup; the owner supplies the matching CHD separately.

`SRW3_PortMaster_skip_v25_20261024.zip`: 28,240,923bytes, SHA256 `794446fdbea1325534daf67c5ab385b6486e982ad595375c1fcdca184153f202`. All44files and archive CRC were checked locally, then the new private Drive file was fully downloaded and verified byte-for-byte/hash/CRC/member-manifest. Existing v17 local bytes and v17/v4 Drive metadata remain unchanged. `DRIVE_DISTRIBUTION.json` is the external-storage verification receipt; local PACKAGE_RESULT.json intentionally records assembly-time uploaded:false.

Source files are reproducible by restoring this preparation directory to `private/portmaster-v25`; required prior source/runtime/tooling paths are named in the recipe. No new software, OS setup, permissions, sharing or device connection was added by this packaging step. Physical-device compatibility/performance/audio remain unverified.

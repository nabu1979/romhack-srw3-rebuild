# ARM64 v4 isolated build and bounded QEMU verification

This is an owner-only Linux/AArch64 candidate, not a tested PortMaster handheld release.
The user approved isolated acquisition/use of the pinned Debian toolchain, target libraries,
SDL and QEMU. No OS installation, sudo, binfmt registration or device access is used.

## Reproducible sequence

1. Restore the exact signed-index/package/source receipts with `../arm64-v4-tooling/restore.py`.
2. Relocate and audit isolated roots; build SDL 2.32.4 and stage only verified AArch64 outputs.
3. Run the ARM O2 pure Binding/Machine tests via explicit QEMU. The current pass is
   15,974 / 69,830 assertions; it does not execute the game. The initial harness include-order
   compile failure is retained separately, not silently classified as a pass.
4. `prepare.py` snapshots verified inputs into a fresh private target tree, with a unified
   candidate header set. It validates the five original route overlays, source manifests,
   and inverse proof for the nine sound hooks. No x86 object file is reused.
5. `configure.sh`, `audit_compile.py`, then `cmake --build build/arm64-v4 --parallel 2`.
   Configuration audit currently covers 471 translation units. Software renderer only;
   replacement main explicitly has OpenGL=0. Host build programs remain host programs.
6. After linking, `audit_elf.py` checks AArch64 ELF, interpreter, dependency closure,
   symbol versions, custom callbacks and RPATH classification. A target-private RPATH
   is not suitable for a distributable package and must be removed/rechecked if present.
7. `arm_trial.py NAME PORT` starts a fresh isolated QEMU run, with guest loader environment
   unset and no automatic state load. Only the unchanged normal-control query interface
   is used. Optional input fixtures are exact-hash private copies; originals are preserved.

## Evidence and limits

The fresh 471-TU build completed. A first link failure (`-lwebpdecoder`) is retained;
the target WebP package exports both required APIs through `libwebp`, so only the CMake
adapter link name was corrected, then configuration/link/ELF audit repeated.
Diagnostic binary SHA256: `4d09adebc0d10c71f6b94517568691a63abc610545bfab17be85a46eb7c50d96`.
It is ELF64/AArch64, with all 11 dependency-closure files verified, no RPATH/RUNPATH,
and requirements GLIBC 2.29 / GLIBCXX 3.4.26 / CXXABI 1.3.9. These are not a handheld guarantee.

`ARM_PAIRS.json` records the four completed QEMU game trials: HP10/HP11, normal Circle
and candidate Square. Selected stable MAP snapshots agree for 17 actor/raw/pilot/ammo
rows, resources, money, EXP, VM and immutable damage/flags. Damage is 0/446 or 1/446;
display scratch at result +4 differs and is explicitly retained. Square restores the
whole leased pool and metadata before original commit. All four processes exit 0.
This is bounded result preservation, not whole-RAM/RNG or campaign equivalence.
Earlier snapshots taken during display/postlude are explicitly excluded. Existing
source-reject/cancellation counters and normal sequence-reject are not erased.

The owner variant omits exactly the debug-server and host-sampler startup calls, with
inverse-patch proof. SHA256: `d26a091977aab768b03010e47e16b332b91c6daf781a4707a19c2bfa33351918`.
The first smoke failed because companion BIOS/assets were absent; that failure remains.
With verified companion layout, the same binary reached the scheduler and completed
approximately 75 seconds of sampled observations with no child-owned TCP listener at the sampled instants;
termination returned 0. This does not prove title navigation, a never-transient listener,
or physical controls/audio. The original launcher/first-run setup tests pass 108 mocked
executions (normal and Python -O), not device/game tests.

An actual ARM normal-game suspend save completed to a dedicated new card, with the
Japanese completion dialog observed and process exit 0. Its separate cold Continue
verification completed in `arm-cold-continue-final` with no PST load: actual title Continue,
turn6/funds1000 MAP, cursor movement, phase menu and cancellation, runtime/harness exit0.
`ARM_SAVE_COLD.json` preserves all comparisons: final continued state matches the saved
17 actor/robot/pilot fields except withdrawn actor9 ammo, which reconstructs as zero.
The first cold MAP actor0 raw byte+3 differs by bit1; after ordinary controls its complete
actor row again matches saved. Raw false values remain; neither is silently normalized.
The source-consistent ammo omission and selected-blink explanation do not claim a dynamic
last-writer trace or full-RAM equality. The single quit busy response is distinct from exit0. The first cold run was interrupted by environment loss
before title/load; original seed and binary hashes remained unchanged. The successful fresh retry
used the same verified card copy, never a PST load; the interruption is not a pass.
A recovery attempt ended after an unsupported `status` request was rejected by the unchanged
control allowlist before transmission (harness 1, runtime 0). That failed attempt is retained;
no guard was relaxed, and the subsequent fresh run uses normal UI controls only. Do not infer physical device speed, sound, controls, firmware compatibility,
full-campaign coverage or deterministic RNG equivalence from QEMU or pure host assertions.
Private game-derived sources, fixtures, cards, binaries and assets stay out of GitHub.
Only authored recipes and sanitized verification records are eligible for repository save.

## Private trial package

`SRW3_ARM64_v4_owner_trial_20261021.zip` was assembled in a fresh private directory:
28,226,309 bytes, SHA256 `cd217c0a6ab8110b49680be7e7b12fa85d5bd820c552c3728b81c657722b61af`.
All 44 archive files were read back byte-for-byte and CRC checked; all source input hashes
remain unchanged. No disc, player settings, save/card/PST or selected user media path is
included. The owner binary contains transformed game code and stays private, outside Git.
This package has not been uploaded or tested on a physical PortMaster device. The owner
binary smoke and diagnostic-binary game tests are distinct. See package-result evidence.

The owner subsequently authorized Drive storage. The same file in `agent-work` now
contains the instruction-only correction: explicit `SRW3 Native Trial.sh` name, ports
layout, no direct first_run execution, and no overwrite of prior user data. Only
`はじめに.txt` and MANIFEST changed; all other 57 archive members remain byte-identical.
Current archive: 28,226,753 bytes, SHA256
`bcce4f3fc2243e042c0d2d5dbb69fa239b0a4931aa7a5a7f6622c1177dfd3006`.
Full downloaded bytes, CRC and internal manifest were reverified. Prior local ZIP retained;
Drive file identity, name, parent and private sharing remain unchanged.
See `DRIVE_DISTRIBUTION.json`; reproduce the doc-only revision with
`correct_owner_zip_instructions.py` restored to the private/ directory, not preparation/.

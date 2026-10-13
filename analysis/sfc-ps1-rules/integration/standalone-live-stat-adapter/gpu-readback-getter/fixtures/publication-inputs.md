# Reproduction boundaries and minimal inputs

The finite gate is fixture-only. A native pass does not enable the game observer or authorize a game run.

## Standalone host checks

Only three published source files are needed, side by side:

- `fifo_gate.lua`
- `test_fifo_gate.lua`
- `run_host_tests.py`

Run `python3 run_host_tests.py` and `python3 -O run_host_tests.py`. Both load a preinstalled system Lua 5.4 shared library through Python ctypes and should print `GATE_HOST_PASS 49`. There is no emulator, game, BIOS, card, network, GPU, native binary, or external data input. Alternatively, a Lua 5.4 executable can run `test_fifo_gate.lua` directly with `FIXTURE_SOURCE` pointing at this directory. A missing Lua runtime is a prerequisite failure; the scripts do not install one.

## Native checks in the existing workspace

The native runner intentionally expects the existing authorized workspace layout. It is not a downloadable game package.

Required directory position: the published fixture sources are restored under `private/phase77-fifo-fixtures/` within the existing project root. Its sibling private directories retain their original inputs and evidence.

Required existing inputs:

1. `private/redux-396/squashfs-root/AppRun`, SHA-256 `bfb13a206f9ac14c8e371709fda11d7dade53fba6b7c8d84570b2b468d9a3cec`, and its existing bundled libraries.
2. Existing `usr/share/pcsx-redux/resources/openbios.bin` below that AppRun root, SHA-256 `23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f`.
3. Existing `private/phase76-standalone-media/protected-before.json` and `private/phase75-standalone-adapter/protected-before.json`, the existing protected files they name, existing private cards and phase76 evidence. These are consulted only to establish and compare protection hashes. No game file is loaded by the emulator or decoded by the fixture.
4. For legacy checks, the listed copied legacy Lua/program/validator sources must be present beside the canonical `run_legacy.py` wrapper. The copied old runner is imported only for its self-authored MIPS generation function.
5. For the unchanged observer installation smoke, the existing `private/phase76-owner-observer/owner_observer.lua` and `owner_manifest.lua` are required. Their pinned hashes are respectively `d3c77996a1201f84e012fa25531c5f259dfd97af165b8bba6726a74f7df50eaf` and `f802a14359775adc5dfd1dec9d1476eb9d2a2a385e6371e93bae645e799a1ea5`. They are copied into the new private profile for installation and are never edited.
6. For either new binary, a reviewed, hash-pinned run receipt must name its exact binary and SHA-256, optional private library directory, build kind (`control` or `getter`), `root_review_approved: true` and purpose `self_authored_no_disc_fixtures`. The record identifies the reviewed binary and the bounded test scope. Reviewed source/build hashes come from the separate build report.

Canonical commands, only after the appropriate run authorization:

- `python3 run_fifo.py --output <fresh-name> [--review-receipt <reviewed-json>]`
- `python3 run_legacy.py --output <fresh-name> [--review-receipt <reviewed-json>]`
- `python3 run_install_smoke.py --output <fresh-name> [--review-receipt <reviewed-json>]`

Then independently verify the native FIFO output with normal Python and Python -O using `verify_fifo.py <run> --negative-tests`, and use `--compare <other-run>` for cross-build comparison. Legacy output uses `legacy_verify_fixtures.py <run> --negative-tests` in both Python modes. All output names must be fresh and remain inside this private fixture directory.

Each process has a new HOME/XDG/portable profile and fresh card paths. It starts paused without a disc, uses Interpreter/Debug/2 MiB/softGPU with no fastboot, no PCdrv, no GDB, no webserver, and no update. Only self-authored MIPS is executed after the initial paused PC/cycle check. Runners have per-process time and address-space limits and verify pinned binary/source and protected-input hashes.

## Published versus private evidence

The source and concise numerical summaries can be published by the parent. Raw main RAM, VRAM, MIPS outputs, cards/profiles, exact runtime logs, detailed command records, protected-file manifests, game/media/BIOS contents and failed-run records stay private. The root's independent verifier can inspect those private records without copying them to a public repository.

The aggregate label `fixture_generated_fifo_bytes` deliberately separates the original/control setup sizes from native getter observations. The earlier private verifier field `natural_fifo_sizes` names the GPU-command-generated fixture sizes; on an original/control binary it does not claim a native length measurement. The getter build's eventual exact residual values must be reported separately as observed values.

# Clean private rebuild checkpoint — 2026-10-19

The current executor does not contain the former `srw-linux-20261018` worktree.
This is a recovery of verified inputs and saved source, not a claim that every
private experiment or savestate was backed up. Current GitHub plan commit:
`4dffe297aa62f746c4d52782787be43b6738f090`.

## Scope

Priority is the owner's latest decision: finish a PS1-result-preserving,
Square-once battle skip first; investigate campaign data correspondence after
that; leave SFC battle replacement/run005 repair paused. Existing UI improvements
remain in the input. The earlier semantic experiment is fixed-fixture and tied
to a single-use SFC owner; it cannot simply become the PS1 product by removing a
guard.

## Verified recovery

- Four owner-specified `SRW3_UI_20261013.zip.001` through `.004` parts were checked
  against their existing SHA256SUMS before concatenation and safe ZIP extraction.
- CHD, reconstructed BIN and extracted boot EXE match the required SHA256 values
  in `input-verification.json`. Original downloads remain unchanged.
- Approved psxrecomp revision `53a057f548cd1f93f1b4d8300caaeded72f4160d` was
  obtained from its official GitHub revision archive.
- Debian 13 build tools/headers were extracted into a project-local sysroot.
  Package SHA256 values were checked against a Packages index authenticated by
  Debian-signed InRelease. No system package installation or settings changes.
- CMake recompiler build and OpenBIOS regeneration succeeded. Codegen hash is
  `1b6950cb`. Boot probe has 987 JAL seeds. Generation emitted 283 shards plus
  dispatch. The five prior skip hook shards and dispatch exactly reproduce the
  stored recipe input hashes.
- `software-only-port/software-only.patch`, applied to a separate framework
  copy, reproduces all six runtime-v4 input hashes exactly.
- Native runtime configure succeeded using SDL2 and the Debian WebP decoder.
  Runtime compilation is still in progress at this checkpoint; no restored
  runtime boot, battle or skip acceptance is claimed here.

## Missing earlier materials

The saved recipes reference `public/visual-skip-scope/visual_skip_scope.h` and
`.cpp`; neither file exists in the current complete GitHub tree or the queried
history of those exact paths. The checked existing Drive project folder contains
the UI input, earlier media/evidence and the ARM64 UI trial, but no such source
backup. This search does not establish absence from every possible storage.

The older trial ZIP is a delivered ARM64 UI boot/operation trial, not the later
skip development tree. Earlier private states, generated data-derived headers,
object maps and incremental build inputs have not been recovered. They cannot
be silently substituted by guessed data.

A separately named coordinator recovery revision is being implemented against
retained interfaces and tests. It must receive its own source identities and
validation; the earlier hash pins are not relaxed or represented as reproduced.

## Reproduction layout and commands

All paths below are relative to a fresh private project root. `public/` contains
only authored recipes from GitHub. Game data/generated C/objects stay in `input/`,
`private/` and `build/`; none are uploaded to GitHub.

1. Restore and verify owner-provided CHD in `input/expanded/`; keep the four parts.
2. Extract the approved framework archive into `upstream/psxrecomp-<revision>`.
3. Source the verified local Debian dependency `dependencies/env.sh`.
4. Configure `cmake -S upstream/psxrecomp-<revision>/recompiler -B build/recompiler
   -G Ninja -DCMAKE_BUILD_TYPE=Release -DPSXRECOMP_ENABLE_CHD=OFF`; build targets
   `psxrecomp-game psxrecomp-bios psxrecomp-toml`. CHD extraction uses Debian
   chdman, so the recompiler media CLI is unnecessary.
5. `chdman extractcd -i input/expanded/SRW3_UI_20261013.chd
   -o input/disc/SRW3_UI_20261013.cue -ob input/disc/SRW3_UI_20261013.bin`.
   Check BIN SHA before continuing; do not overwrite a mismatching existing file.
6. Run the fixed upstream `tools/new_project_layout/probe_disc.py` on that CUE,
   writing `private/project/game.toml`, `private/project/disc/SLPS_025.30`,
   `private/project/seeds/ghidra_funcs.txt` and a private probe JSON. Players=1.
7. Add relative `[recompiler] bios_config` pointing to fixed `bios/OpenBIOS.toml`;
   set video renderer=software and runtime openbios=true. Place the upstream
   license at `private/project/licenses/psxrecomp-LICENSE` for root identification.
8. Set PSXRECOMP_BIOS_BUILD to the absolute local `build/recompiler`; run fixed
   `tools/regen_bios.sh --config bios/OpenBIOS.toml`.
9. From `private/project`, run `../../build/recompiler/psxrecomp-game --config
   game.toml`. Recheck the saved dispatch and hook-shard hashes.
10. Use the supplied `CMakeLists.txt` in `private/project`; configure
    `cmake -S private/project -B build/runtime -G Ninja -DCMAKE_BUILD_TYPE=Release
    -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DPSX_SDL_BACKEND=SDL2
    -DPSX_RECOMP_UI=OFF -DPSX_NETPLAY=OFF -DPSX_ENABLE_VULKAN=OFF
    -DPSX_REWIND=OFF -DPSX_DEBUG_TOOLS=ON -DPSXRECOMP_BIOS_STEMS=OpenBIOS
    -DPSX_DEPS_OFFLINE=ON '-DCMAKE_C_FLAGS_RELEASE=-O2 -DNDEBUG'
    '-DCMAKE_CXX_FLAGS_RELEASE=-O2 -DNDEBUG'`; build with bounded parallelism.

The project defines the upstream texture decoder target against the approved
Debian WebP library before including runtime.cmake, using its existing target
extension point. It does not fetch an unapproved WebP source revision. Config
paths are relative; the dependency environment resolves its own root.

## Acceptance still required

Normal PS1 battle baseline, single press admission, correct result and map return,
next-battle noncarry, attack/counter/kill coverage, audio cleanup and physical
PortMaster controls remain separate acceptance gates. Source/hash reproduction
and pure host tests are not game execution evidence.

## Recovered host coordinator preparation

The new coordinator's retained integration suites and own exhaustive input suite
pass in host-only builds. The original coordinator is still not claimed recovered.
`prepare_skip.py` seals the retained recipe inputs and new coordinator separately,
checks original BOOT/dispatch/five shards, and emits20 files to a fresh private
output. Removing its tagged insertions restores each original shard byte-for-byte.
The first local preparation attempt caught a Python Path/string expression error
before creating outputs; the corrected preparation succeeded and every output
hash was read back. It does not link or run a game.

`skip-target.cmake` is the planned incremental CMake integration of these sources.
It is not yet built/validated at this checkpoint. The baseline is retained before
relinking. Only the original main/debug-server and five hook shards are replaced;
all SFC sources remain absent. Game runtime validation is still pending.

## Native rebuild and fresh boot — 10:44–10:54 UTC

The full O2 native link completed. Three separate binary copies are retained:

- original PS1 baseline: `5becd8cebd36154ecb2d6ddd53ed372d4d48e83df6a045570fc333da38850db1`
- recovered output-only skip: `348fc0b721005d1c8813c2e1156dbaa9e0c8a989f62d5681eaeadd23b1cfc27b`
- recovered wait-v2 candidate: `315377575c772c70f3844391a52babee20fe6b8a526602f524e77c5e351364f7`

Both incremental source selections were checked for uniqueness: 465 translation
units for output-only, 467 for wait-v2. All intended replacements occur exactly
once, and no SFC source is present. Both links completed; this is not yet battle
acceptance of either candidate.

Cold baseline startup exposed packaging/test-environment issues:

1. The bundled OpenBIOS image must be next to the executable as
   `bios/openbios.bin`, even when an explicit BIOS argument is supplied. Its
   copied SHA256 is `fabe498fbf224e4721f12f31b6f5fe0659205e341dc4e5c5f91b9bd1a1011c57`.
2. The unpatched baseline requires `SDL_RENDER_DRIVER=software` when using the
   SDL dummy video driver. The restored software-only patch includes a software
   renderer fallback, but this original baseline does not.
3. Each executor invocation has a distinct process/network namespace. Sending
   local control requests from another invocation fails to connect. The updated
   launch helper accepts bounded normal-control JSON through its own stdin and
   sends requests from the same process namespace. No network access rule was
   changed.
4. A first windowed/dummy attempt was terminated by the upstream wall-clock
   watchdog after 4,265,179 us without a heartbeat. In a subsequent fresh run,
   `PSX_STARVATION_TIMEOUT_US=30000000` used the upstream documented renderer
   bring-up setting. That run reached the title, accepted Start/new game,
   displayed the preserved introduction/conversation and episode-one title.
   This does not prove the original timeout's cause or permanent correctness.

The fresh run is non-headless, SDL dummy video/audio, software renderer, explicit
30-second watchdog and isolated new saves. Physical output/audio/controllers
remain untested. The old approximately 96-second title observation was headless,
so it is not a timing deadline for this windowed/dummy run. Baseline battle and
fresh-state candidate comparison remain pending.

`dependencies/` contains the already-used local Debian recipe and exact package
manifest. Restore these files to the workspace's `dependencies/` directory.
The authenticated index provenance and prerequisites are explained there. It is
not a complete portable system image. Never execute package maintainer scripts
or modify system configuration as part of this recipe.


## Fresh PS1 battle and one-battle skip checkpoint (2026-10-19)

The recovered baseline completed the first episode-one enemy attack against
Hayato/GM. A new slot07 test checkpoint was made at its reaction menu; source
media, old saves, and old validation results were not overwritten. With the
wait-recovery candidate, press **Square once at the reaction menu instead of
Circle**. Pressing Circle first starts an ordinary battle and is not this test.

The corrected single-Square trial recorded accepted=1, begin=1, normal_end=1,
cancel=0 and 127,223 guarded wait applications. It returned to the next reaction
menu. Normal and skipped results agreed on the visible GM HP564/900, EN80,
morale101. Existing-schema static comparison of the two generated test states
additionally agrees on both damage records, both participants' HP/EN/morale/
level, selected GM ammunition and known commit map flags. These are a bounded
nonlethal, normal-hit enemy attack/counter case, not complete battle coverage.
The following battle was started with Circle: animation was visible and it
returned to the map experience display, without a second scope begin.

The same candidate binary is now compared sequentially with audit disabled,
identical fixture/settings and ordinary controls. See `battle-validation.json`
for the measured display-return times and limitations. Screenshot polling is
included in those times; no physical-device performance claim is made.
`compare_battle_controls.py` is the reproducible bounded normal-control harness.

A private recovery backup is saved under the existing approved SRW Drive folder:
`SRW3_private_recovery_linux_x86_64_20261019_1104UTC.zip`.
Its 84,976,536 bytes have SHA256
`3f7206b72605205fc31cccab4a2db1537350fbe22c61772c0f0f540abf840982`.
Full redownload, ZIP CRC and all 64 payload checksums passed (65 archive entries).
It includes three executable builds, OpenBIOS/required notices, slots01/07/08,
stopped test cards, reference images, approved Debian runtime dependencies and
restoration instructions. Permission readback remains owner-only. Byte recovery
and local dependency resolution were checked, not a separate-machine launch.
No game media or generated game C/binaries/states are included in this repo.

Remaining acceptance: player-initiated attacks, misses/critical/lethal branches,
audio cleanup on real output, and portable-device controller behavior. The
current primary normal-hit/nonlethal restriction is deliberate and retained;
unsupported cases must remain normal rather than be silently called skipped.
SFC battle integration remains paused. Complete the PS1-preserving skip first,
then investigate all-map data correspondence and let the owner decide the rest.


A separate diagnostic-ON phase observation (same binary and fixture) recorded
begin at5.780s and normal end at42.851s after Square; next-menu observation was
51.433s. Thus the measured quiet interval was37.071s, with5.780s before it and
8.582s after it. Log polling is50ms and display polling1s. This is attribution
of one instrumented observation, not a speed comparison with audit-OFF trials.
The missing bundled overlay toolchain warning is not a proved cause: no additive
overlay-capture file was produced in these runs. Do not install more toolchains
or claim fallback cost without evidence.

# PS1-only VSync wait recovery v1

This is a new additive composition of saved VSync wait-v2 and title
game-admission-v3 over `private/skip-recovery-v1`. It is not a reproduction of the
missing historical coordinator or old incremental-build objects. No SFC source,
result adapter, fixture, asset or kernel is required. Wait-v3 and CD wait are not
included. No third-party license grant is made by this authored package.

## Inputs and composition

`source-pins.json` seals the saved authored packages at commit
`4dffe297aa62f746c4d52782787be43b6738f090`, the complete prepared baseline and its
new coordinator identities. `prepare.py` pins that manifest itself. All original
runtime-v4/wait-v1 source pins, BOOT/dispatch/shard pins and transitive authored
pins remain unchanged. Existing files are never patched.

The recipe briefly replaces two Python preparation entry points in its own
process with the verified new runtime/title bases; it restores those functions
in `finally` blocks. This bypasses only the unavailable historical coordinator
preparation. It does not relax the underlying original runtime, BOOT, generated
shard or saved authored-source checks. The baseline's five existing v6 shards
are restored to original C byte-for-byte and remain identical in the new output.
The newly patched shard172 also reverses exactly to its original input.

Retained transformation chains:

- runtime-v4 base → wait-v1 → host admission-v1 → wait admission-v1 → wait-v2
- game-v6 base → game admission-v1 → game admission-v2 → game admission-v3

The new coordinator is copied unchanged, with separate SHA256 identities:

- header: `4045a96fc14ee4742322b4e9c82c93cb3672b559320e2bc5ddafcd1882d24144`
- implementation: `111c9c7629836697921243586b037f57df4a7c04c683d44179eb0f0b1b0d36f6`

## One explicit diagnostic compatibility adaptation

The first host compile found that retained admission-v1 references the missing
historical enum `Result::stale_sample`. The new coordinator already rejects zero,
mismatched and nonfresh generations as `Result::invalid_generation`.

Only the new decoder output's diagnostic ternary is adapted:
`invalid_generation` is counted as `sample_invalid`. The `sample_stale` label is
retained but unused by this composition. We do not assert that the unavailable
historical coordinator classified every such case identically. No acceptance,
return, state transition, input sampling, memory read or coordinator source is
changed by this adaptation. Tests exercise stale, zero and mismatched generation
rejection and verify the actual prepared source against this exact transform.

## Preserved scope

Title admission still requires primary RESULT exactly 3 and secondary RESULT
exactly 0, 2 or 6. Primary miss/critical, lethal and unknown-result combinations
are still refused. All native/source/VM/caller/stack/root/input/commit/tail guards
are retained. A declined skip continues the original PS1 battle normally.

Wait-v2 recognizes only its pinned native VSync loop after four stable traversals.
Generic interrupt notifications never learn or apply a plan. Source identity,
ordinary stack ownership, cache/load timing, pending IRQ/device/service limits,
scope resets and canonical final write/time-advance behavior remain unchanged.
The private expected-byte header is regenerated only from the pinned BOOT. No
old savestate, RNG recording or RAM-derived private data header is needed.

## Prepare and host tests

From the recovery project root, choose a new absent private destination:

```sh
python public/visual-skip-wait-recovery-v1/prepare.py \
  --output "$PWD/private/NEW_WAIT_OVERLAY"
```

Preparation emits 32 files plus a manifest, entirely under that destination.
Generated game C and the BOOT-derived signature stay private. The source recipe
does not build or run a game. Output reuse, protected-input overlap and paths
outside the selected project's private root are rejected before writing.

For full host-only validation, choose a different new absent destination:

```sh
sh public/visual-skip-wait-recovery-v1/run_host_tests.sh \
  "$PWD/private/NEW_WAIT_HOST_VALIDATION"
```

The tests redirect retained fixture emitters to the new private tree; old package
files and their `.build` directories remain untouched. Python bytecode writes
are disabled. The actual wait adapter, IRQ wrapper, title decoder, runtime bridge,
planner, deadline/plain-memory helpers and host admission implementation are
compiled against fake hosts in O0/O2/NDEBUG/UBSan/ASan+UBSan. The coordinator is
the unchanged new implementation. Leak detection alone is disabled under the
supervisor. Source restoration, unchanged read/mutation sites, output safety and
exact audit opt-in vocabulary are also checked.

`test_support.py` configures a synthetic CMake target to test the incremental
source substitutions and main compiler-definition preservation. It does not
invoke any runtime/game build. A duplicate baseline source must be rejected.

## Precise incremental build change

Use `wait-target.cmake` only after the existing
`recovery-build-20261019/skip-target.cmake` has configured the output-only target.
Set `SRW_WAIT_RECOVERY` to the absolute prepared overlay path, then include this
fragment. It verifies all 32 manifest output hashes and requires exactly one
occurrence of every replaced source.

Replace seven translation units:

1. recovered `runtime/main.cpp` (the new host include adds wait lifecycle and
   existing host admission diagnostics)
2. original `runtime/src/interrupts.c`
3. original `runtime/src/memory.c`
4. original `runtime/src/psx_cycles.c`
5. recovered `game/srw_visual_title_decoder.cpp`
6. recovered `game/srw_visual_runtime_bridge.cpp`
7. original `generated/SLPS_025.30_full_172.c`

Add two translation units: `runtime/wait_plan.cpp` and `runtime/wait_runtime.cpp`.
The target source count increases by exactly two. Keep the original recovered
debug-server/coordinator objects, five v6 notification shard objects, and all
other runtime/game objects. Never link original and replacement objects together.

Place new runtime/game include directories first for the replaced/added files.
The fragment preserves existing source compile definitions/options/flags,
including the current main.cpp OpenGL compile branch; it does not change active
renderer selection, global optimization, target definitions or libraries.
The emitted copy of runtime.cmake is intentionally omitted; this additive
fragment is the only supplied build integration. The active project and build
have not been changed by this work.

## Acceptance remaining

Host tests and source hashes are not a new native battle result. The parent must
build a separate candidate and compare it with the retained output-only baseline
using a freshly reached ordinary PS1 battle: accepted fresh Square, begin1 /
normal_end1 / cancel0, wait applications greater than zero, real presentation
hold/resume, original PS1 result and commit, map/next prompt and next-battle
noncarry. Keep rejection trials. Audit-off sequential timings must use identical
settings. No historical timing, application count or screenshot is reproduced by
this recovery. Full animation branch/wait coverage, audible cleanup and physical
PortMaster input remain separate acceptance gates.

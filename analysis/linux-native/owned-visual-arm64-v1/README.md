# Fixed GM SFC-owned + scoped visual wait on ARM64

Private local validation, 2026-10-18. This carries the exact old fixed-GM source
combination from `../owned-visual-integration-v1/` to the existing ARM64 GCC 10 /
bullseye target ABI. It does not incorporate the later Gundam profile-2 kernel.
No new license grant, guest observer, profiler or combat profile is introduced.

## Minimal object delta

The base is `private/lethal-native-arm64-v3-o2`, SHA256
`eb7cb86cda0226d628cb9012389f86970738b79a27c4f3b7560dbe2796a9204f`.
All 457 old objects are retained as files. The new link reuses 439, replaces 13,
adds 8 and excludes 5 lethal-only components, for 460 linked objects.

The 21 O2 compilations are:

- Runtime replacements: main.cpp, debug_server.c, interrupts.c, memory.c,
  psx_cycles.c. psx_sdl_audio.cpp is byte-identical and is reused.
- Game replacements: shards 115, 122, 123, 133, 136, 137, 158, 172. Shard 133
  returns to the original unmodified version, removing its lethal hook.
- Additions: wait_plan.cpp, wait_runtime.cpp, visual_skip_scope.cpp, the visual
  title decoder and bridge, owned_trial.cpp, its runtime bridge, and
  sfc_exchange_state.cpp.

Eight existing SFC common components and their header dependencies exactly match
this old snapshot and are reused. All old runtime headers are byte-identical
apart from one additive non-consuming getter declaration in debug_server.h;
eight new headers do not change existing layouts or inline interfaces. The
four-argument wait-note ABI moves together with interrupts.c and shard 172.

The new source snapshot explicitly includes runtime .inc files, new headers,
generated expected-instruction data and the old authored component sources.
The host runtime .inc matches the frozen wait-v2 manifest SHA256
`7d6455a980d79d4307ef93a9a37ff78f0708dd37a5f68780d3ee802d1e56f12a`.
All 21 actual dependency files were checked against pre-build source/header
bytes. The original macros, compiler/sysroot options and linker library tail
are preserved; new snapshot include paths take precedence. OpenGL remains off.

## Build

From the project root, with an absent private destination:

```sh
python3 public/owned-visual-arm64-v1/build_arm64.py \
  --output private/owned-visual-arm64-o2-v1
python3 public/owned-visual-arm64-v1/test_build_contract.py
```

The six read-only build-contract checks passed. The initial build completed all
compiles and the link, then a post-link checker used an incorrect expected
symbol name. The checker was corrected to the existing `srw_visual_wait_note`
and `srw_visual_wait_check_native` names; verification was repeated without
recompiling or changing the executable. This is recorded rather than treated as
a guest/runtime failure.

```sh
python3 public/owned-visual-arm64-v1/build_arm64.py \
  --output private/owned-visual-arm64-o2-v1 --verify-existing
```

The binary SHA256 is
`5e232aec923af952aa8a12df7685cacede7d13e90d210169e016dd7d18d268df`.
It is ELF64 little-endian AArch64. Required version sets exactly match the ARM
base, including GLIBC 2.29 and GLIBCXX 3.4.26. This is the existing bullseye ABI,
not a new older-distribution compatibility claim. Static auxiliary libraries
retain their existing build settings. The symbol table has the owned, visual
and native-wait entry points and no lethal hook symbols.

## Normal-control trials

The original slot 7 and the existing `ordinary_hits` RNG wire are copied/pinned
exactly as for x86. Each process receives only the normal one-frame confirmation
or one-frame Square. There is no pad identity override, state save after
admission, second owned exchange or new guest read. Existing lifecycle audit
and the actual composed presentation queue establish hold and resume.

```sh
python3 public/owned-visual-arm64-v1/run_trial.py \
  --binary private/owned-visual-arm64-o2-v1/SRW3_UI_Native_Prototype \
  --run private/owned-visual-arm64-normal001 --port 4522
python3 public/owned-visual-arm64-v1/run_trial.py \
  --binary private/owned-visual-arm64-o2-v1/SRW3_UI_Native_Prototype \
  --run private/owned-visual-arm64-square001 --port 4523 --square
```

The harness invokes the previously verified official Debian qemu-aarch64
explicitly with the existing target root. QEMU SHA256 is
`73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943`;
package provenance is in `../qemu-user-packages.json`. SDL software video and
audio use dummy devices. Do not add `--headless`: this deliberately prevents
feature admission. Generous host timeouts accommodate QEMU and do not establish
handheld speed or a performance comparison.

The result contract is unchanged: both publications must be 3/325 and 2/357,
one original commit-tail completion, unchanged original inputs and exit 0. The
Square trial additionally requires begin 1/end 1/cancel 0, positive wait
application count, held/resumed composed presentation and a subsequent ordinary
presentation. The final image must be reviewed for the next response prompt.

Both authorized runs passed and exited with code 0. Each published the same
3/325 and 2/357 pair and completed one original commit tail. The normal run
kept the visual scope inactive. The Square run had begin 1/normal-end 1/cancel 0,
134,091 wait applications, composed sequence 1 held while active, sequence 2
after normal end and a subsequent ordinary sequence 3. The SFC commit finish
line preceded visual normal end. Both quit requests returned the existing busy
response; process exit 0 was observed separately, without forced termination.

Both reviewed completion images show the next counterattack prompt with GM
HP 575/900 and EN 80/80. The paired initial and completed images are entirely
pixel-identical. Compared with the prior x86 normal completion image, the
status and menu regions also match, while 2,735 pixels differ in the map-unit
area. Those cross-architecture pictures were not synchronized to a guest-frame
phase, so full image equality is not claimed. See `native-validation.json`.
This is functional QEMU evidence and is not a hardware performance measurement.

## Evidence limits

SFC normal-tail completion includes the existing sealed pair / authoritative
RNG after-state guards. No final RNG or guest-memory dump is added. This does
not establish equality of PS1 visual/FX RNG or every guest byte. Original
commit, cleanup, canonical SPU/CD input progression and save/rewind blockers
remain the owners of their effects. A one-use terminal SFC trial does not imply
campaign integration. Audible cleanup and real ARM handheld performance remain
unverified by dummy-device QEMU tests.

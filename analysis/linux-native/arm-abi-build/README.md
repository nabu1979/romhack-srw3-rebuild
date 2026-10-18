# Isolated Bullseye aarch64 ABI experiment

This is a private build experiment of the owner-approved psxrecomp revision
`53a057f548cd1f93f1b4d8300caaeded72f4160d` plus the existing software-renderer
prototype changes. It is not a qualified PortMaster release. No game data,
generated game C, BIOS image, executable, OS, glibc or loader is distributed here.

## Isolation and source provenance

- The existing native and trixie/aarch64 builds are untouched.
- The source copy is `private/psxrecomp-bullseye`; the fresh project is
  `private/project-bullseye`. Its generated game C is a read-only shared input.
- GCC 10.2.1 comes from the official Debian Bullseye cross packages. Explicit
  include paths use only that compiler's matching C++/builtin headers and the
  Bullseye arm64 target headers. Target libc/startup/libraries take priority.
- Original signed-index package/source receipts are in `public/arm-abi-plan`.
  Five extra DRM/GBM development/runtime packages are in
  `extra-packages-receipt.json`, retaining exact SHA256, byte size and index hash.
- Packages are extracted with `dpkg-deb -x`, with no install, maintainer scripts,
  root, binfmt registration, container, host networking or security changes.
- Absolute symlinks in the extracted target sysroot were converted to equivalent
  relative paths within that root; see `sysroot-symlink-relocations.json`.
  Unresolved non-library paths were left unchanged.
- Host CMake/Ninja use the preexisting host tool directory. The extra host
  library search directory contains only old binutils support libraries, not
  old libc/libstdc++ and not arm64 target libraries.

## SDL and optional backends

Official Debian `libsdl2 2.32.4+dfsg-1` was unpacked with its two Debian patches
and rebuilt with the old compiler/sysroot. `sdl-stage-receipt.json` lists every
installed/overlaid file. The original 2.0.14 package is not used for this build.

Configured and compiled: KMSDRM/GBM, OpenGL ES 1/2, X11, ALSA, PulseAudio, udev,
Linux joystick/evdev and HIDAPI including Steam Deck support. Most external
backends are dynamically loaded. This preserves real display/audio/input
capability; dummy/offscreen are additional backends, not the only backends.

Wayland and PipeWire are explicitly off in this experiment. A future device
requiring either needs a separate qualified configuration. No target Wayland
scanner was run on the host and no newer host display/audio libraries were used.
PSX OpenGL/Vulkan GPU backends remain disabled in the prototype; SDL's GLES
presentation capability is distinct and retained.

The newer SDL APIs `SDL_GetTicks64` and `SDL_RenderSetVSync` are available without
semantic emulation shims. OpenSSL is explicitly disabled in fresh CMake
configuration; the existing portable SHA256 implementation is selected. WebP
headers/library are the same old sysroot's official `libwebp` family, with no
SONAME-renaming trick.

## Static checks

- `sdl-abi.json`: SDL's own and direct static closure maximum is GLIBC_2.29.
- `sdl-dynamic-backends-abi.json`: 17 selected dynamic backend roots and their
  DT_NEEDED closures resolve; the combined numeric maximum is GLIBC_2.30.
- `compile-isolation.json`: compiler/header/sysroot command-line isolation.
- `runtime-abi.json`: the executable and its 10-object static dependency closure
  both require at most GLIBC_2.29 / GLIBCXX_3.4.26 / CXXABI_1.3.9.
  Every provider-version-node check passes. No OpenSSL dependency, RPATH or
  RUNPATH remains. The AArch64 interpreter is `/lib/ld-linux-aarch64.so.1`.
- `link-and-header-isolation.json`: all 1,217 recorded header dependencies are
  inside the private workspace; a compiler-driver `-###` dry-run selects the
  Bullseye target startup objects and GCC10's matching crtbegin/crtend.
- `validation.json`: final binary SHA256, gates and explicit validation limits.

Final private ELF: `private/project-bullseye/build/SRW3_UI_Native_Prototype`,
154,638,672 bytes, SHA256
`f71379cf424d2951fc3558c46090d8b8fc24226e87a3f03aae095f760e1f47a9`.
No compiler warning was reported by the completed SDL or runtime build.
No game ELF was executed by this build worker. Parent-run runtime tests are
separate evidence and do not change the static audit's scope.

Version needs (`.gnu.version_r`) are kept separate from provided version nodes
(`.gnu.version_d`). A library's highest exported version does not become the
application's requirement. GPU vendor modules, DRI/ALSA plugins, NSS and other
further `dlopen` dependencies are not exhaustively modeled. GLIBC_PRIVATE inside
the coherent sysroot is not permission to distribute a mix-and-match glibc.

## Reproduction in the existing private workspace

1. Use the preserved baseline hash-verified extraction receipts in
   `public/arm-abi-plan`, then `fetch-extra-packages.py` for the five added packages.
2. Relocate absolute links within the extracted root as in
   `sysroot-symlink-relocations.json`; `prepare-sysroot.py` performs this step,
   then deliberately stops if the built SDL install tree does not yet exist.
3. Unpack the verified SDL DSC using `dpkg-source --no-check -x` into
   `private/bullseye-sdl-src`. The `--no-check` is only after signed Sources index
   and every archive's SHA256 verification recorded in the source receipt.
4. Run `configure-sdl.sh`; source `build-env.sh` from the experiment root;
   build with `cmake --build private/bullseye-sdl-build --parallel 2` and install
   using `DESTDIR=$PWD/private/bullseye-sdl-install cmake --install
   private/bullseye-sdl-build`. Stage it with `prepare-sysroot.py`.
5. Run `configure-runtime.sh` and
   `cmake --build private/project-bullseye/build --parallel 2`.
6. Run `audit_version_requirements.py` from the prior plan with the new ELF and
   `private/bullseye-target-root`; run `audit-dynamic-backends.py` separately.

The `--help` flag is not implemented by this prototype's runtime and must not be
used as a presumed no-game smoke test. This build worker executes no game ELF.
The parent coordinates normal runtime testing with explicit paths/fresh saves.

## Limits and lifecycle

The target gate is GLIBC <=2.31, GLIBCXX <=3.4.28, CXXABI <=1.3.12. Passing a
static floor gate establishes neither game correctness nor PortMaster/device
support. CPU, kernel, real GPU, renderer, audio, controllers, saves, timing and
performance still require the exact handheld and firmware.

Debian Bullseye LTS ended 2026-08-31. An old-ABI build environment is not an
endorsement to deploy an obsolete OS or distribute old security-sensitive
libraries. Preserve the psxrecomp personal/noncommercial restrictions and
upstream provenance caveats. SDL's license and Debian dependency copyright
files remain with the private source/sysroot. No new distribution is authorized.

## Parent-run startup observation and unmeasured hypothesis

The parent reports that the first controlled Bullseye/QEMU run took roughly
100 seconds to reach its loopback control endpoint, then accepted the copied
normal slot-7 state and a normal confirm input. Its early screenshots showed the
PS1 space map. These are preliminary parent observations, not a completed battle
regression or a handheld performance result. The new-ABI ARM cold-start duration
has not been compared under the same conditions.

The strongest source-based hypothesis for the long pre-BIOS interval is full
disc SHA256 work, not an established SDL/thread/loader fault:

- The TCC-toolchain diagnostic is emitted by overlay initialization; it says
  missing overlay code will use the interpreter and is not itself an error.
- Before the `loading BIOS` print, `main.cpp:19757–19773` calls
  `mod_runtime_commit`. `mod_runtime.cpp:2167–2178` measures the disc digest when
  the selected disc differs from the initially empty path.
- This build has `PSX_LAUNCHER_MOD_COMMIT_WORKER_SAFE=OFF` (an independent,
  default-off capability option); the offline digest-cache path is therefore
  not selected. Do not turn that capability on merely to bypass hashing: its
  documented contract requires a title/media-preparer safety audit.
- The CUE resolves to the 579,191,760-byte BIN. `mod_runtime.cpp:501–532` hashes
  that full data file through `psx_sha256_file`.
- OpenSSL was deliberately disabled for ABI isolation. On this Linux build,
  `psx_sha256_file.cpp:63–66,93–108` therefore selects the portable implementation.
  `psx_sha256.c` is compiled in Debug with `-g` and no optimization flag, and its
  work is translated by QEMU. This is consistent with a long CPU-heavy hash.

This cause is **not timed or proven** in the current run. The existing read-only
`host_launch_timings` protocol can provide `disc_hash`, `runtime_commit`, and
`overlay_join` durations in microseconds. Nested durations overlap and must not
be added together. The current parent harness intentionally permits only
normal display/control commands, so it was not changed or interrupted for this
query. If a later comparison needs it, the parent can explicitly add only this
host timing query. The build worker started no additional runtime, changed no
runtime behavior, and made no performance claim from the unmeasured hypothesis.

## Parent normal-game regression result

The completed private Bullseye/QEMU run001 returned from battle to the next
enemy manual-response prompt: frame700 shows GM HP564/900 and EN80/80. Process
exit was0. The quit control response itself reported busy; it is not treated
as an acknowledged request. See normal-run-validation.json. This is baseline
game-rule behavior, separate from the SFC-owned trial. Physical handhelds,
controller hardware and device-specific render/audio libraries remain untested.

The owner subsequently narrowed delivery priority: first make a PortMaster-form
artifact they can try; adjust individual device/CFW failures when encountered.
Universal or older-environment compatibility is not a completion gate. Existing
ABI results remain useful but further ABI expansion must not block game work.

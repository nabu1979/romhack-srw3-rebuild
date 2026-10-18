# Optional desktop OpenGL backend: review proposal

Base: psxrecomp 53a057f548cd1f93f1b4d8300caaeded72f4160d.

This directory contains original portability glue and a small diff against the
approved base. No existing psxrecomp source was edited by the proposal generator.
Only source reads and nm inspection of the existing baseline object were used.
No compilation, linking, game execution, or ARM test was performed by its author.

## Files

- software-only.patch: complete patch (runtime CMake, main frontend, quality
  probe, new stub source). Apply only after parent review and baseline backup.
- gpu_gl_renderer_stub.c: standalone copy of the new implementation.
- test_gl_stub_contract.c: all 170 GL/XR function exports are referenced and linked, with
  representative failure/diagnostic/clock/JSON contracts tested.
- expected-exports.txt: 157 header declarations, gl_backend_get, and the two
  private legacy exports gl_renderer_get_wide_fast and gl_renderer_vram_diff, plus
  10 mod-facing OpenXR exports. baseline-exports.txt/abi-audit.json additionally
  cover 13 legacy debug globals and six existing postfx_chain.c functions.
- create_proposal.py: deterministic generator reading the pinned Git revision;
  writes only this proposal directory. It does not apply the patch.

## What changes

PSX_ENABLE_OPENGL defaults ON, preserving the desktop renderer. When OFF,
gpu_gl_renderer.c is replaced by an inert ABI-compatible stub plus the existing
GL-free postfx_chain.c parser, preserving its six exported helper functions and all explicit
OpenGL dependency discovery and link entries are skipped. UI and OpenXR are
rejected if enabled because those features require desktop OpenGL. Macro changes
are limited to main.cpp and quality_probe.c, avoiding a global flag change on
the large generated guest shard set.

OpenGL configuration/CLI requests are normalized to software before SDL window
creation. A Vulkan request in a build without Vulkan also falls back to software
when OpenGL is disabled. Explicit --headless-opengl validation fails clearly;
it cannot silently become a software validation run. GL quality probing and mods
that require GL interpolation/bezel presentation are disabled. The normal SDL
presenter retains accelerated/GLES capability and gains a final software-renderer
fallback.

No real rendering occurs in the stub. Capability probes report unavailable,
render-pass refusal uses PSX_MOD_RENDER_PASS_BACKEND, diagnostic outputs are
initialized, and JSON output is bounded. XR input/view structs are cleared only
when their declared struct_size matches; hands report UINT32_MAX age (unavailable). Failed image reads and empty record
listings return zero without modifying destination image/record buffers. Aspect
fit preserves the caller's ratio. The monotonic performance clock uses the
existing psx_host_mono_ms API with a nonzero 1000-Hz frequency.

## Parent validation commands (not run by proposal author)

From the checkout, after preserving the existing baseline:

    git apply --check ../public/software-only-port/software-only.patch
    cc -std=gnu11 -O1 -g -Wall -Wextra -Werror \
       -Iruntime/include \
       ../public/software-only-port/gpu_gl_renderer_stub.c \
       ../public/software-only-port/test_gl_stub_contract.c runtime/src/postfx_chain.c \
       -o ../public/software-only-port/test_gl_stub_contract
    ../public/software-only-port/test_gl_stub_contract

Optional sanitizer build: repeat the contract test with
-fsanitize=address,undefined -fno-omit-frame-pointer.

After applying the patch, configure the existing approved runtime build with:

    -DPSX_SDL_BACKEND=SDL2 -DPSX_ENABLE_OPENGL=OFF
    -DPSX_RECOMP_UI=OFF -DPSX_OPENXR=OFF -DPSX_ENABLE_VULKAN=OFF

Verify compile commands select the stub, omit gpu_gl_renderer.c, and change only
frontend/probe flags rather than guest-shard commands. Inspect the executable's
ELF NEEDED entries with readelf -d and undefined imports with nm -u; there should
be no libGL/libOpenGL/libGLX/libGLdispatch or directly imported gl* APIs. SDL_GL_*
imports are SDL API entry points and do not themselves link the executable to GL.
Also inspect the chosen SDL2 binary and transitive dependency closure; a system
SDL2 build could itself link GL. The patch cannot change third-party SDL linkage.

Test default config, --renderer software, explicit OpenGL request fallback,
explicit Vulkan request fallback with Vulkan OFF, hidden-GL rejection, and
software-only presenter under a suitable dummy or real video driver. Repeat the
approved headless CPU smoke/capture comparison against the baseline. Finally
cross-build and run on the actual aarch64 PortMaster target; x86 tests do not
establish ARM portability or performance.

## Scope limits

This removes the runtime's direct desktop GL requirement. SDL may dynamically
choose GLES/OpenGL for accelerated presentation; a CPU-only SDL presentation run
can request SDL_RENDER_DRIVER=software. Existing software rasterizer correctness,
ARM code generation, SDL KMSDRM support, controller mapping, audio, and hardware
performance remain separate validation requirements. No game code or timing path
was intentionally changed.

## Validation performed by integrator (2026-10-18)

The patch passed `git apply --check` and was applied to the pinned private source.
The standalone test passed with GNU C11 at O1 and AddressSanitizer+UBSan (leak
detection disabled for the documented executor ptrace restriction). Strict C11
without POSIX feature definitions is insufficient for the upstream parser's
strdup declaration; use GNU C11 for the complete stub+postfx_chain test.

The existing x86-64 runtime rebuilt and linked successfully with OpenGL OFF.
ELF NEEDED no longer includes libGL.so.1, and ldd's dependency closure contains
no libGL/libOpenGL/libGLX/libGLdispatch/EGL/GLES entry in this environment.
The selected Debian SDL2 also has no direct GL-family NEEDED entry. This does
not prohibit SDL from dynamically choosing a supported presentation backend.

Native game execution through SDL_VIDEODRIVER=dummy and SDL_AUDIODRIVER=dummy
was started without --headless; results are recorded separately. It is not
hardware audio/display or PortMaster validation. The baseline executable was
preserved (SHA-256 993d4e4c7186c8be24e40566cbe5d888689618ebfff1a3a0f55a9235c4fab68e).

Title and START menu were visually confirmed in run008. In run009, an explicit
OpenGL request fell back to software; a copied unchanged memory card restored
episode1 via CONTINUE in a new process with no savestate, and the unit menu
accepted input. validation.json records conditions, hashes and limitations.
A Vulkan request also fell back to software; --headless-opengl correctly exited1.

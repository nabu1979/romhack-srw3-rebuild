# Shared Session/card ARM64 composition

Private prototype validation, 2026-10-18. Uses the existing approved
psxrecomp revision and isolated official Debian GCC 10 / Bullseye target root.
No package download, host install, binfmt registration, system setting change,
new third-party source, or compatibility-range expansion is involved.

## Build result

- ELF: `private/sfc-profile-card-arm64-o2-v1/SRW3_UI_Native_Prototype`
- SHA256: `44e661fc733c5ea7c6f292f9f7e0517726af883466c1912519268284fb0a74be`
- ELF64 little-endian AArch64; 77,989,184 bytes
- 29 O2 compilations, 441 existing O2 objects reused, 470 objects linked
- 2,859 protected inputs unchanged; 470 desired source files hash-verified
- 29 actual full dependency lists exactly match GCC preflight lists
- Seven read-only build-contract tests passed; zero compiler/linker warnings

The source composition and object order match the frozen x86 card build
`c7c54b37da56f0566e5a74038c18f8722dbd5846295a5e95c38069285d1e1f04`.
The ARM base is the existing owned/visual O2 executable
`5e232aec923af952aa8a12df7685cacede7d13e90d210169e016dd7d18d268df`.
Both and the original normal ARM executable remain unchanged.

Eight runtime/generated translation units change: main, boot_state, savestate,
and shards 122, 123, 133, 136, 137. All 21 current SFC/scene components are
compiled, including six whose source bytes are unchanged, because the
resolution-kernel header has evolved. Four old fixed-GM components are excluded
from this link. The old objects and files remain intact. The reused runtime,
source-adjacent and visual-scope header pairs are byte-identical (247 pairs).

ARM macros, compiler/sysroot options and the existing ARM library tail remain
in effect. Host/x86 include or library paths are not used for target compiling
or linking. OpenSSL remains disabled and the software renderer stays selected.
Static auxiliary libraries retain their prior build settings. This is the
same fixture-qualified normal-input composition as x86; it does not establish
Square/visual-skip composition for the replaced rifle/card seams.

Required versions, from version-needs records only, are unchanged:
GLIBC 2.29, GLIBCXX 3.4.26, CXXABI 1.3.9. All ten DT_NEEDED closure providers
pass the existing static version-node check. There is no RPATH or RUNPATH.
This is not a real-device, driver, complete-symbol or older-firmware guarantee.

The 470-source inventory digest is
`ebe92039cccbb71097ab95fbf192a15e5d511ead41b0aae6644a81f28f6d0a7c`.
It hashes the build plan's absolute-path-to-SHA256 mapping with JSON sorted keys,
compact comma/colon separators, UTF-8 and no trailing newline. Relative source
paths and their individual hashes are also retained in `build-validation.json`.

## Reproduction

From the experiment root, with a new private destination:

```sh
python3 -B public/sfc-profile-card-arm-build/build_arm64.py \
  --output private/sfc-profile-card-arm64-o2-v1
python3 -B public/arm-abi-plan/audit_version_requirements.py \
  --exe private/sfc-profile-card-arm64-o2-v1/SRW3_UI_Native_Prototype \
  --sysroot private/bullseye-target-root \
  --output private/sfc-profile-card-arm64-o2-v1/abi-validation.json
python3 -B public/sfc-profile-card-arm-build/test_build_contract.py
```

The helper refuses an existing destination. It never executes the target.
Build plans, generated-source inputs, object maps, logs and the ELF remain
private. Runtime assets, BIOS, mods and execution configuration are independent
copies of the frozen x86 staging tree. In particular, `mods` is a real copied
directory, not the symlink that failed in an earlier ARM trial.

## Authorized functional trial

The separate runner explicitly invokes the already verified official Debian
`qemu-aarch64` using the existing target root. Its SHA256 is
`73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943`.
It uses dummy video/audio, an isolated HOME and private copies of the pre-battle
fixture and matching reference cards. The original inputs are hash-checked.
Use `--static-only` to select the already tested no-overlay game configuration;
the staged default `game.toml` is preserved unchanged from x86.

```sh
python3 -B public/sfc-profile-card-arm-build/run_arm64.py \
  --binary private/sfc-profile-card-arm64-o2-v1/SRW3_UI_Native_Prototype \
  --run private/sfc-profile-card-arm64-run001 --port 4540 \
  --static-only --interactive-after-cleanup \
  --cards private/sfc-profile-session-native-run001/saves
```

The accepted sequence is one initial fixture load, one ordinary rifle battle,
full original cleanup, ordinary Save, wait for the finished question, Down to
No, title, Start, Right twice to CONTINUE, then normal map-menu input and quit.
After admission, the harness permits only bounded ordinary button presses and
composed display captures. It exposes no snapshot reload or reseed command.
Acceptance requires boot=1, publication=1, completed battle=1, save=1, load=1,
one initial snapshot load, unchanged source cards/inputs, and exit 0 without
forced termination. Existing card callbacks internally assert ring equality;
the ring value is not read or logged by the harness.

### Observed result

`private/sfc-profile-card-arm64-run002` completed that sequence and exited 0.
The original map and the Move / Attack / Spirit / Ability unit menu were
visually confirmed after CONTINUE before the quit request was sent. Counts
were boot=1, publication=1, completed battle=1, save=1, load=1, cancel=0.
Both card completion records report the internal `ring_unchanged=1` assertion.
There was exactly one initial fixture load and no post-admission snapshot
restore, reseed, pad-identity override, rejection or forced termination.
The original binary, source cards, fixture, RNG input, game config, ROM, BOOT,
BIOS and disc inputs all retained their hashes. The initial composed image
also matches the native reference's initial image hash.

See `qemu-validation.json` for the normal-button sequence, lifecycle events,
image hashes and preserved-input evidence. All seven build-contract checks
were repeated successfully after the run. The quit response was the existing
busy response; process exit 0 was independently observed.

The earlier `run001` is preserved separately in
`run001-partial-validation.json`. It reached normal title after one Save but
the controller sent finish in the same tool call as retrieving the final
image, before inspecting that image. It therefore quit without attempting
CONTINUE and is explicitly a partial result, not an acceptance pass.

The ending conversation required substantial QEMU host waiting and ordinary
neutral / Circle / Start controls in both runs. In run002, waiting without
input showed a later conversation line; subsequent controls and waits reached
the normal title. Neither guest PC nor audio/CD wait state was read. These
observations do not isolate a button-release cause or prove an ARM-specific
fault. No runtime/source change was made between the two trials.

This uses the explicit one-time test-ring bootstrap. Product cold-boot policy,
full campaign support, unsupported card paths and hardware performance remain
outside this validation. QEMU host durations are functional wait observations,
not ARM handheld speed measurements. Game images, data, BIOS and saves remain
private; no OS/glibc bundle or game-derived source is distributed here.

## Authored helper notice correction

The newly authored build helper initially received an automatic MIT SPDX header.
That new grant was not requested and has been corrected to the approved private
prototype policy. No third-party notice or earlier-version permission is revoked.
This comment-only correction does not change the previously built executable.

The existing debug-server quit path explains the false reply: handle_quit buffers
success, then shuts down and exits before normal dispatch promotes IO_RESP. The
I/O thread wakes with running cleared and sends its default busy response. The
runner then reaps exit 0; its timeout terminate/kill branch was not entered. This
is a protocol acknowledgement defect, not evidence of a frozen game.

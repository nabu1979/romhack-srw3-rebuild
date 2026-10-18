# SRW3 private PortMaster first-run component

This is **self-authored setup and launcher code with host mock tests**, not a
playable package or a device-compatibility claim. A separately reported native
x86 direct-runtime CHD smoke test is recorded below; it does not validate this
new wrapper on ARM64 or a handheld. It contains no runtime ELF, disc/CHD, BOOT,
BIOS image, generated game source, overlay cache, or game artwork. Existing
`portmaster-package` files and policy documents are unchanged.

## What is implemented

- Bash 4+ on the device; no Python, compiler, TCC, `chdman`, or package-manager
  setup is required by this component. Python 3.11+ is only the development test
  runner (`tomllib`). Required shell utilities: `sha256sum`, GNU/BusyBox-style
  `stat -c`, `readlink -f`, `mktemp`, `cmp`, `cat`, `mv`, `mkdir`, `rm`, `rmdir`.
- Select `--chd PATH` once, or place exactly one `.chd` (case-insensitive suffix)
  directly inside `srw3/gamedata/`. Multiple candidates require an explicit choice.
  There is no new graphical picker. A handheld user can copy one file then launch.
- Require **exact CHD container bytes**: SHA256
  `f5da2a09288cbc89bf639a59b478913179dea7581787d0f807bd85f739b93b97`,
  size `347569213`, UI version `SRW3_UI_20261013 / SLPS-02530`.
  The owner-provided digest is public metadata. Size was checked with filesystem
  metadata on the existing private input. This task did not open a CHD in a game.
- Hash on **every preparation**, including remembered paths. A same-size changed
  file is rejected. Recompressed equivalent discs are intentionally rejected.
  This is an integrity/version gate against a trusted profile, not a signature.
- Store the canonical absolute path as inert one-line text in
  `selected-disc.path`. Never source it or interpolate it into TOML or shell.
  The CHD can remain outside the package, is not copied, and is not modified.
- Copy the fixed product `profile/game.toml` once. An existing different
  `game.toml` is preserved and setup fails pending a reviewed migration.
  Seed an absent `settings.toml`; preserve existing settings byte-for-byte.
- Preserve saves, input.ini, keybinds.ini, BIOS/disc preferences, mod state,
  caches, unknown files, and capture files. These are not update payloads.
- Reject mutable-state symlink components, invalid/multiline/NUL pointer files,
  malformed profiles, wrong size/hash, nonregular/missing discs, and busy locks.

## Integration contract

`first_run.sh` can run alone for setup:

```sh
bash first_run.sh --state-dir /absolute/ports/srw3 --chd '/media/owned game.chd'
```

The state directory must already exist. Success prints exactly the selected
absolute CHD path. Diagnostics go to stderr. Exit codes: 64 arguments, 65 content
or config mismatch, 69 missing utility, 73 state I/O/path error, 75 lock conflict.
Standalone setup releases its lock on exit and **never launches anything**.

For the real launcher, source this trusted installed helper, acquire the existing
`.srw3-lock` once, and call:

```sh
srw3_first_run_locked "$GAMEDIR" "$requested_chd" "$FIRST_RUN_BUNDLE" || exit $?
# On success: SRW3_PREPARED_GAME and SRW3_PREPARED_DISC are absolute paths.
```

The caller must own that same lock through preflight, game execution, and cleanup.
A lock directory's presence does not prove ownership; this API is for a cooperating
launcher, not a security boundary. Do not nest the standalone helper while the
launcher already owns the lock. After successful preparation the integration
should pass the returned paths using separately quoted CLI arguments:
`--game`, `--disc`, `--renderer software`, `--memcard-dir "$GAMEDIR/saves"`,
`--no-launcher`. The existing PortMaster control setup and exit-helper lifecycle
remain the caller's responsibility. Keep `APPIMAGE` unset. Set
`PSX_OVERLAY_AUTOCOMPILE_OFF=1` for the compiler-free trial.

All product/profile/helper files are trusted immutable package files. The future
private updater must validate them and keep the helper, profile, runtime, BIOS,
and library manifest aligned. A modified trusted profile can approve other data;
this helper cannot authenticate its publisher. Per-file atomic writes are not a
multi-file transaction or power-loss durability guarantee. A failed preparation
never authorizes launch; reapplying the same profile is idempotent. The lock does
not stop a hostile same-user process changing a CHD between hash and launch.

## Why this fixed template is sufficient in principle

Pinned framework: `53a057f548cd1f93f1b4d8300caaeded72f4160d`, private Bullseye copy.
The template is independently written metadata, not copied game bytes or a full
private development configuration. It omits disc paths, host paths, digest lists
for extracted BIN files, seeds content, code-generation commands and netplay.

- `recompiler/src/config_loader.cpp:1592–1703`: `[game] name`, `exe`, and explicit
  `load_address`, `entry_pc`, `text_size`, `stack_base` avoid opening a loose EXE
  to infer its header. Values match the fixed private UI build metadata.
- `config_loader.cpp:1863–1891`: `[recompiler] seeds` is **syntactically mandatory**,
  even for runtime config. Its placeholder path is resolved but not opened by
  this startup path. No seed file or user compiler is needed to Play.
- `runtime/src/main.cpp:288–380,17974–17981,20387–20390`: the dirty-text guard
  falls back from the absent loose EXE to BOOT extracted from the selected disc;
  `SYSTEM.CNF` is a fallback for finding its filename.
- `runtime/src/iso_reader.cpp:198–310`: CHD is opened through built-in libchdr;
  first-run setup does not have to unpack or convert it.
- `config_loader.cpp:1058–1061`, `main.cpp:17373–17390`: `p1_device="auto"` is an
  actual parsed key. It avoids the Release build's initial keyboard-only default.
  Existing player settings still override it; preferences are not reset.
- `config_loader.cpp:1137–1158`: `licenses/psxrecomp-LICENSE` next to `game.toml`
  pins the packaged config root. Include that exact filename in the private
  bundle to avoid accidentally anchoring at an ancestor `.gitignore`/project.
- `main.cpp:3150–3182`: built-in disc validation is not a fixed-version guard;
  it only checks openability/header/serial and can continue after a warning.
  This helper therefore rejects wrong SHA before any runtime launch.

These are static source findings. The template has additionally passed the
separate native x86 direct-runtime CHD smoke test reported below. Wrapper tests
still use authored mocks; neither result establishes ARM64 handheld behavior.

## Minimal private playable package work still required

1. Stage a separate **private**, explicit allowlisted payload. The existing
   skeleton rejects real ELFs and all new file paths; do not silently remove its
   public guard. A separate private packager can reuse its validation design.
2. Add the owner-only ARM64 ELF at `srw3/srw3-runtime`. Existing Bullseye artifact
   is 154638672 bytes, SHA256
   `f71379cf424d2951fc3558c46090d8b8fc24226e87a3f03aae095f760e1f47a9`.
   The skeleton's GLIBC 2.38 warning refers to the old build; this artifact's
   static floor is GLIBC 2.29 / GLIBCXX 3.4.26 / CXXABI 1.3.9.
3. Stage matching `bios/openbios.bin` and `bios/OpenBIOS.LICENSE`. The actual
   generated registry links OpenBIOS only. The image is still required even
   though BIOS native code is linked. No retail BIOS is needed for this build.
4. Stage `licenses/psxrecomp-LICENSE`, relevant runtime third-party notices and
   actual dependency notices. The Bullseye build uses system `libwebp.so.6`,
   unlike upstream's default static WebP 1.6 notes: use the matching Debian
   copyright/provenance rather than claiming that upstream default was linked.
5. For an initial private trial, ship audited app libraries as regular files
   under `srw3/libs/`: built SDL2 2.32.4 (`libSDL2-2.0.so.0`), `libwebp.so.6`,
   `libz.so.1`, and if needed the matching `libstdc++.so.6` / `libgcc_s.so.1`.
   Prepend that directory to the launcher's library search path. Keep the device's
   coherent loader/glibc/libm/libdl/libpthread; **do not bundle a mixed glibc**.
   SDL's dlopen-loaded KMSDRM/GBM/GLES, ALSA/PulseAudio, udev and firmware-specific
   graphics drivers remain device requirements. Wayland/PipeWire are off here.
6. Stage the supplied `launch_private.sh` and `srw3/setup/` layout described
   below. Its source/call integration already keeps the setup operation under
   the launcher lock, preserves the PortMaster interfaces, and appends runtime
   output to a private log. The new wrapper itself has only mock validation.
7. Keep `input.ini` auto-generated/seed-once. Do not package the build's mutable
   `mods/state.toml` with its absolute workstation path. Bundled optional mod
   manifests are all disabled by default; either stage the matching catalogue
   as immutable files or explicitly validate an empty-mod minimal bundle.
   Icon `assets/psxrecomp.png` is presentation metadata, not a game requirement.
8. Expand the **private** immutable update manifest only. Never replace/delete
   `settings.toml`, `input.ini`, `keybinds.ini`, `selected-disc.path`, `saves/`,
   `cache/`, `mods/state.toml`, user media, or unknown files. Product config
   changes require a versioned migration; this helper deliberately stops instead
   of overwriting a different `game.toml`.
9. Validate the staged package with the normal runtime, then deliver it only to
   the owner to try on the target ARM64 device. Observe startup, native controller,
   display/audio, normal battle, quit/relaunch, saves and an update-preservation
   smoke test. Adjust the failing device rather than requiring every handheld to
   pass in advance. No such runtime/device test was performed by this component.

The existing artifact is a Debug build with debug tools enabled. Its large size,
startup hashing and interpreter performance are trial limitations, not evidence
that setup needs a player-side compiler. A later Release/off-debug build is a
separate private build/validation step, not a requirement for this setup code.

## Compiler-free fallback and privacy

`main.cpp:18500–18643` explicitly handles a missing bundled TCC toolchain:
compiled main-game/native BIOS code remains available, valid matching prebuilt
cache shards can load, and uncovered/dirtied overlay paths fall to the existing
interpreter. No compiler command is configured by this template. The explicit
`PSX_OVERLAY_AUTOCOMPILE_OFF=1` launcher setting also suppresses inherited
compiler-command overrides. An interpreter fallback is not proof of acceptable
speed, full-game correctness, or handheld compatibility.

Overlay capture can still write `overlay_captures.json` and related history.
Those contain game-code snapshots. Keep them, generated C, cache shards, logs
containing game data, the runtime ELF and all disc/BOOT images private. Private repository
content is limited to this authored setup, metadata, docs and mock tests.
No game download, game-data upload, public release or catalogue submission is
implemented or authorized here.

The local upstream license states PolyForm Noncommercial 1.0.0; OpenBIOS's local
notice states MIT and records uC-sdk attribution. Dependency terms also apply.
Those notices do **not** grant rights in the original game's code/assets, and
upstream's description of recompiled executable distribution is not permission
from the game's rights holder. The present deliverable is an owner-only trial
path, not a conclusion that third-party distribution is cleared. No legal
clearance or new licence acceptance was performed.

## Integrated private launcher

Stage `launch_private.sh` as a PortMaster-visible script alongside `srw3/`:

```text
ports/SRW3 Private.sh              <- launch_private.sh
ports/srw3/srw3-runtime            <- private parent-owned ELF
ports/srw3/setup/first_run.sh
ports/srw3/setup/profile/{game.toml,disc.sha256,disc.size}
ports/srw3/setup/PRIVATE_NOTICE.txt
ports/srw3/bios/{openbios.bin,OpenBIOS.LICENSE}
ports/srw3/licenses/psxrecomp-LICENSE
ports/srw3/licenses/...            <- all actual dependency notices
ports/srw3/libs/...                <- private qualified app libraries, if needed
ports/srw3/gamedata/owned.chd       <- owner copies the supported CHD here
```

The wrapper accepts only `--chd PATH`, which is optional when one CHD is in
`gamedata/` or a stored selection exists. It canonicalizes the **root** with
`readlink -f` to tolerate CFW mount aliases, then retains strict no-symlink checks
for mutable config and output locations. `first_run.sh` itself remains strict
when called directly; callers must canonicalize intentionally accepted roots.

- Acquire `.srw3-lock` before loading the setup helper or trusted PortMaster
  controls; retain it through CHD hash, game execution and cleanup. A preexisting
  lock blocks launch without sourcing controls and is never removed by a
  process that does not own it.
- Discover controls in the same four locations as the original skeleton, before
  changing XDG paths. `SRW3_CONTROL_DIR` is a trusted test/development override.
- Source `control.txt`, validated-name CFW mod, then call `get_controls`, export
  SDL mapping, call `pm_platform_helper`, and use GPTOKEYB only as exit helper.
  GPTOKEYB retains the existing whitespace-argument grammar without `eval`;
  embedded shell quotes or executable paths containing spaces are not supported
  inside that command-string variable.
- Require an executable regular runtime, nonempty regular bundled BIOS and
  primary notices, and the trusted setup bundle. These are presence/safety
  checks, not ELF/BIOS authentication or a complete licence audit. The private
  packager must hash all files and stage every actual dependency notice.
- Pass explicit `--game`, `--disc`, `--bios`, `--renderer software`,
  `--memcard-dir`, and `--no-launcher`. Unset APPIMAGE immediately before launch,
  set `PSX_OVERLAY_AUTOCOMPILE_OFF=1`, and optionally prepend `srw3/libs` to the
  PortMaster-provided library search path. Nothing downloads or installs tools.
- Append runtime/exit-helper output to `logs/runtime.log`; never truncate it.
  Initial preflight errors remain on launcher stderr/PortMaster messages. Logs
  are private and unbounded in this prototype; the owner can archive them.
- On normal exit/failure or HUP/INT/TERM, stop/wait for the owned runtime/helper,
  call `pm_finish` once after setup completed, and release the owned lock.
  Preserve the game's exit code even if `pm_finish` fails/exits. SIGKILL/power
  loss cannot run cleanup, so a stale lock still needs inspection. Tests cover
  cooperative child termination; a child ignoring TERM can delay cleanup.

No official control script or actual ELF/BIOS is executed by the mock tests.
The wrapper does not replace the existing skeleton or its updater. The immutable
update allowlist must be expanded only by the separate private packager.

## Separately reported native x86 smoke test

On 2026-10-18 the parent performed a direct-runtime test in the private
`first-run-real001` directory, without running this new launcher wrapper:

- `first_run.sh` succeeded with explicit real CHD, then again with its saved path.
- The staged `game.toml` matches the public template exactly: SHA256
  `edf4391ebbda49761dc094c6c397c3d85b2f220d0e32d0c7b9a493e78fe6e8ed`.
- Native x86 baseline, matching BIOS/assets/mods/execution metadata/licenses;
  no loose BOOT; real CHD passed directly, software renderer, launcher disabled,
  and `PSX_OVERLAY_AUTOCOMPILE_OFF=1`.
- Existing runtime logs independently read for this report show the config
  loaded as SLPS-02530, disc region NTSC-J, and the text guard armed from
  `disc SLPS_025.30` at `0x80010000..0x8013C800`.
- The parent reports a visible title in `third_90.png`, continued captures through
  `third_180.png`, and exit 0 using its private `run_first_smoke_third.py` harness.
  Screenshots were not reproduced or published by this component.

This closes the minimal-template/direct-CHD/absent-loose-BOOT question for that
native x86 smoke case. It does not verify the new wrapper with a real runtime,
ARM64 CHD startup, a physical device, performance, or a release package.

## Tests

```sh
bash -n first_run.sh
bash -n launch_private.sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

All CHD-named test files contain an authored text marker, not CHD/game data.
Tests replace the profile digest/size in an isolated temporary trusted bundle.
They prove shell setup/launcher/state contracts, not CHD decoding, real C++
config loading, ARM ABI resolution or gameplay. The separate parent-run smoke
result below is not counted as a mock test. Temporary files stay in ignored `.test-work/`.
See `TEST-RESULTS.txt` and `validation.json` for the final tested file hashes.

## Actual wrapper smoke (2026-10-18)

The wrapper itself launched the approved normal x86-64 native executable from a new private bundle, through authored mock PortMaster control functions. Direct verified CHD input reached the title screen; quit ended with exit0, pm_finish ran, and the shared launch lock was removed. No loose boot executable or player compiler was required. This used SDL dummy video/audio with screenshots and debug button input. Physical handheld/CFW/controller behavior and ARM wrapper execution remain unverified. This tests the UI-integrated reference runtime, not campaign-wide SFC integration. See validation.json.

## Personal-use decision

The owner confirmed personal use only and no intention to publish on 2026-10-18. This new setup code grants no third-party licence. The repository was verified private. Public releases and official PortMaster catalogue submission are outside the current target; PortMaster-format personal installation remains the target. Existing third-party notices are retained.

## 携帯機向け初期設定（2026-10-18）

新規settingsだけ `[video] fullscreen = 1` で作成する。新規inputだけ十字キーと左stickを同じ方向入力に割り当てる。既存settings/inputは完全保持し、symlinkは拒否する。入力名はSDL標準（右faceがcircle、下がcross）で、実機の印字との対応は端末側のmappingに従う。controller実機動作は未確認。初回生成・再実行・既存編集保持を含む54テストを通常/最適化Pythonで通過。

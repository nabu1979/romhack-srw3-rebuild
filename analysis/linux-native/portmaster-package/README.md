# SRW3 PortMaster packaging prototype

**Not a release, not ready to play, and not a claim of handheld compatibility.**
The earlier ARM64 runtime required GLIBC 2.38. An isolated later rebuild passed static GLIBC 2.29 / GLIBCXX 3.4.26 gates and a QEMU fixed-state regression; physical handheld support remains untested. Both binaries are deliberately absent here.
No actual game binary, disc/ROM/CHD, BIOS, generated game configuration, or game
art is in this directory or the skeleton ZIP. Mock code is self-authored in tests.

## Owner priority update, 2026-10-18

Owner messages1792327520.349819 and1792327563.332829 explicitly narrow the acceptance scope: first provide an ARM64 PortMaster-format artifact the owner can try. Do not require advance compatibility with every device, CFW or older environment. If their trial fails on a specific environment, diagnose and adapt that environment then. Preserve existing ABI work, but do not let further compatibility expansion block game-rule integration or the playable trial package. Basic input, display and save/settings preservation remain required. No untested hardware is declared compatible. The package is still a prototype, not yet a playable delivery.

## What works in host mocks

- Standard PortMaster control discovery and trusted `control.txt` / CFW-mod sourcing;
  `get_controls`, SDL controller mapping, exit-helper invocation,
  `pm_platform_helper`, and exactly-once `pm_finish` cleanup after setup.
- Explicit first launch: `bash "SRW3 Prototype.sh" --gamedata "/my/data folder"`.
  The directory is stored as inert text. Later launches reuse it.
- Default settings copied once. Existing settings, saves, caches, gamedata pointer,
  and unknown player files survive our updater, byte for byte.
- Whole-archive validation before installation; explicit immutable-file allowlist,
  SHA256 checks, path/duplicate/symlink checks, bounded archive size, and a shared
  launcher/update lock. Archive contents are never executed during installation.

**The final “choose a CHD and play” requirement is still unmet.** A user must
prepare a matching `game.toml`; the default disc name is `disc.cue`. To select a
CHD, `disc.path` inside that data directory must contain its relative filename.
There is no file picker, CHD autodetection, or automatic game-config generation.
The asset-free launcher exits with an explanation when data/runtime is missing.

## Layout and state ownership

The future executable belongs at `srw3/srw3-runtime`. Upstream anchors settings
and its overlay cache beside the executable, not merely at the process cwd or XDG
locations. We therefore retain that directory as the stable state anchor and pass
an explicit `--memcard-dir srw3/saves` absolute path. `APPIMAGE` is unset so a
stray inherited value cannot redirect that anchor.

Update payload paths are exactly:

- `SRW3 Prototype.sh`
- `srw3/README.txt`
- `srw3/defaults/settings.toml`
- `srw3/licenses/LICENSE-launcher.txt`
- `srw3/srw3-runtime` only for an explicitly allowed self-authored mock

Everything else is outside the update allowlist, including `settings.toml`,
`saves/`, `cache/`, `logs/`, `gamedata.path`, user assets and arbitrary notes.
No delete-and-reinstall of the `srw3` directory is used.

The package builder rejects real ELF files and requires an explicit
`--allow-mock-runtime` opt-in for the test marker. This is a development guard,
not proof that an arbitrary script is safe. Only build/install trusted artifacts.

## Reproduce on the host

Requires host Python 3.9+ and Bash 4+; no third-party Python packages.
All test fixtures and temporary output stay beneath this directory.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tests/test_package.py
python3 package_tool.py build payload dist/srw3-prototype-skeleton.zip --version prototype.1
# Use the SHA printed by the build, from your trusted local output:
python3 package_tool.py install dist/srw3-prototype-skeleton.zip /your/test/ports --sha256 PRINTED_SHA256
```

The ZIP is deterministic for unchanged payload/version. The provided ZIP contains
no executable runtime, including no mock runtime. `package_tool.py` is a host-side
prototype utility, not a requirement that a handheld ship Python.

The device-side shell needs Bash 4+, `readlink -f`, `mktemp`, and common core tools.
The actual installed PortMaster scripts must be trusted; `SRW3_CONTROL_DIR` is a
trusted development override. The official scripts can themselves touch device
state. Tests source only our harmless mocks, never those official scripts.
The `GPTOKEYB` command uses whitespace-separated arguments without `eval`, matching
the ordinary official command-string form; quoted executable paths containing
spaces inside that variable are not a supported command grammar.

## Boundaries and failure behavior

- This updater uses **per-file atomic replacement, not a whole-package transaction**.
  Power loss or I/O failure during commit can leave a mix of package versions.
  A verified archive can be reapplied after examining/removing a genuinely stale
  lock. No automatic lock removal risks disrupting a running game.
- Hashes check integrity against a caller-approved value; there is no publisher
  signature/authentication scheme here.
- Symlink checks protect ordinary archive/destination misuse. The lock coordinates
  cooperating launcher/updater processes, not a hostile same-user process racing
  filesystem changes. This is not a sandbox.
- Archive preservation results apply to **this tool**, not an untested official
  PortMaster upgrade/uninstall workflow. No catalogue submission was made.
- A complete PortMaster submission still needs approved device binaries/dependencies,
  target ABI and input tests, licence review, official metadata, screenshots and
  game information. Those are deliberately not fabricated.

## Evidence

- [Official packaging contract](https://portmaster.games/packaging.html), checked
  2026-10-18. The launcher interfaces are followed without bundling official scripts.
- [Pinned control.txt](https://github.com/PortsMaster/PortMaster-GUI/blob/1958bbf1107ae12b78d044c553afc4539ac4493a/PortMaster/control.txt)
  defines controller setup and the GPTOKEYB command.
- [Pinned funcs.txt](https://github.com/PortsMaster/PortMaster-GUI/blob/cdd475ce08df0d72e333f47cca3ee88b9663b89a/PortMaster/funcs.txt)
  defines `pm_platform_helper` / `pm_finish`.
- Approved psxrecomp base `53a057f548cd1f93f1b4d8300caaeded72f4160d`,
  `runtime/src/main.cpp`: CLI recognizes `--game`, `--disc`, `--renderer software`,
  `--memcard-dir`, and `--no-launcher`. `exe_dir_from_argv`, the settings-loading
  block, and overlay-cache initialization establish the state anchor.
- `TEST-RESULTS.txt` and `test-results.json`: actual host mock test results.

The earlier skeleton version contained an MIT notice at
`payload/srw3/licenses/LICENSE-launcher.txt`; that historical notice remains
part of the earlier version, and this update does not claim to revoke its terms.
The newly authored owner-only first-run bundle is separate and grants no new
third-party licence. Its PRIVATE_NOTICE.txt documents personal testing only.
Existing upstream notices remain intact. No upstream game/runtime source is
copied into this repository package.


### 2026-10-18: 本人専用の私的利用

本人は「私が遊ぶだけ」「公開するつもりも無い」と明示した。現在の目標は本人が使うPortMaster形式の私的試作で、公開リリース・PortMaster公式収録・新規の第三者利用許諾は対象にしない。新規の起動・初回設定コードには第三者へのライセンスを付与しない。既存の第三者ソフトのライセンス・権利表示は保全する。正本リポジトリはprivateであることを確認済みで、公開設定は変更していない。

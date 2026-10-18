SRW3 PortMaster prototype skeleton. NOT A RELEASE.
No game executable, ROM/disc image, BIOS, private configuration, or screenshots are included.
The current Debian-built ARM64 runtime is not a broadly compatible PortMaster release.

Bring your own legally obtained gamedata in a separate directory:
  game.toml       Runtime configuration prepared for your exact supported game build
  disc.cue       Default disc descriptor, with its referenced tracks beside it
  disc.path      Optional plain relative disc filename instead (for example game.chd)

First launch from a shell:
  bash "SRW3 Prototype.sh" --gamedata "/absolute/path/to/my gamedata"
Or create srw3/gamedata.path containing that absolute path on one line.
A local srw3/gamedata directory is the fallback. No asset is downloaded or copied.
Changing the selected directory requires an explicit --gamedata argument or pointer edit.
Do not put shell commands in pointer files: they are inert text.

Persistent files are not update payloads:
  settings.toml, gamedata.path, saves/, cache/, logs/, and all unlisted user files.
Defaults are copied to settings.toml only if it does not exist.
The executable must live at srw3/srw3-runtime because upstream anchors settings/cache
on the executable directory, not just XDG variables or the working directory.

The launcher sources the trusted installed PortMaster control.txt and CFW mod.
Those external scripts can have platform-specific effects; they were not run in mock tests.
SRW3_CONTROL_DIR is a development-only override for a trusted control directory.
Requires Bash 4+, readlink -f, mktemp, standard core utilities, and writable storage.
No device compatibility or PortMaster catalogue acceptance has been established.

Known setup gap: this is NOT yet a "choose a CHD and play" interface. You must
prepare game.toml and, for CHD, write its relative filename to disc.path. No
file picker, automatic game-configuration generation, or verified device binary exists here.

Updates use an explicit host-side allowlist and per-file atomic replacement, not
a whole-package transaction. A mid-commit I/O failure/power loss can leave mixed
package versions. Retry the same verified archive after inspecting any stale lock.
The preservation tests cover package_tool.py, not an untested PortMaster updater.

#!/bin/bash
# Private-bundle launcher integration. No game/runtime is shipped here.
# Install beside srw3/, with this component at srw3/setup/.

srw3_launch_fail() {
    local rc=$1 message=$2
    printf 'SRW3 skip v25: %s\n' "$message" >&2
    if declare -F pm_message >/dev/null; then (pm_message "$message") || :; fi
    exit "$rc"
}

requested_chd=''
while (( $# )); do
    case "$1" in
        --chd) (( $# >= 2 )) && [[ -n "$2" ]] || srw3_launch_fail 64 '--chd requires a path.'; requested_chd=$2; shift 2 ;;
        *) srw3_launch_fail 64 'Only --chd PATH is accepted.' ;;
    esac
done
command -v readlink >/dev/null || srw3_launch_fail 69 'readlink is required.'
scriptdir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P) || exit 73
# CFW /roms aliases may be symlinks. Resolve ONLY the package root here.
# Child settings/save symlinks remain disallowed by the setup/helper checks.
GAMEDIR=$(readlink -f -- "$scriptdir/srw3-skip-v25") || srw3_launch_fail 73 'Cannot resolve srw3 directory.'
[[ -d "$GAMEDIR" && "$GAMEDIR" != *$'\n'* && "$GAMEDIR" != *$'\r'* ]] || srw3_launch_fail 73 'Missing or invalid srw3 directory.'
SRW3_ROOT=$GAMEDIR
FIRST_RUN_BUNDLE="$SRW3_ROOT/setup"

lock_owned=0; helper_pid=''; game_pid=''; pm_ready=0
srw3_launch_cleanup() {
    local rc=$?
    trap - EXIT HUP INT TERM
    if [[ -n "$game_pid" ]]; then kill "$game_pid" 2>/dev/null || :; wait "$game_pid" 2>/dev/null || :; fi
    if [[ -n "$helper_pid" ]]; then kill "$helper_pid" 2>/dev/null || :; wait "$helper_pid" 2>/dev/null || :; fi
    if (( pm_ready )); then (pm_finish) || :; fi
    if (( lock_owned )); then rmdir -- "$SRW3_ROOT/.srw3-lock" 2>/dev/null || :; fi
    exit "$rc"
}
trap srw3_launch_cleanup EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
mkdir -- "$SRW3_ROOT/.srw3-lock" 2>/dev/null || srw3_launch_fail 75 'Another launch/update is active, or a stale lock needs inspection.'
lock_owned=1

[[ -d "$FIRST_RUN_BUNDLE" && ! -L "$FIRST_RUN_BUNDLE" && -f "$FIRST_RUN_BUNDLE/first_run.sh" && ! -L "$FIRST_RUN_BUNDLE/first_run.sh" ]] || srw3_launch_fail 69 'Trusted first-run component is missing.'
# This is immutable installed product code, never a player pointer or config.
source "$FIRST_RUN_BUNDLE/first_run.sh" || srw3_launch_fail 69 'Cannot load first-run component.'

# Source only the owner's trusted installed PortMaster scripts. The override
# permits isolated authored mocks in tests; no official script is run by tests.
controlfolder=${SRW3_CONTROL_DIR:-}
if [[ -z "$controlfolder" ]]; then
    for candidate in /opt/system/Tools/PortMaster /opt/tools/PortMaster "${XDG_DATA_HOME:-$HOME/.local/share}/PortMaster" /roms/ports/PortMaster; do
        if [[ -f "$candidate/control.txt" ]]; then controlfolder=$candidate; break; fi
    done
fi
[[ -n "$controlfolder" && -f "$controlfolder/control.txt" ]] || srw3_launch_fail 66 'PortMaster control.txt was not found.'
source "$controlfolder/control.txt" || srw3_launch_fail 66 'PortMaster control setup failed.'
if [[ -n ${CFW_NAME:-} ]]; then
    [[ "$CFW_NAME" =~ ^[a-zA-Z0-9_-]+$ ]] || srw3_launch_fail 66 'Unsafe CFW name.'
    if [[ -f "$controlfolder/mod_${CFW_NAME}.txt" ]]; then
        source "$controlfolder/mod_${CFW_NAME}.txt" || srw3_launch_fail 66 'PortMaster CFW setup failed.'
    fi
fi
for function_name in get_controls pm_platform_helper pm_finish; do
    declare -F "$function_name" >/dev/null || srw3_launch_fail 66 "PortMaster function missing: $function_name"
done
pm_ready=1
get_controls || srw3_launch_fail 66 'PortMaster controller setup failed.'
export SDL_GAMECONTROLLERCONFIG="${sdl_controllerconfig:-}"
GAMEDIR=$SRW3_ROOT

runtime="$GAMEDIR/srw3-runtime"
[[ -f "$runtime" && -s "$runtime" && -x "$runtime" && ! -L "$runtime" ]] || srw3_launch_fail 69 'Private device runtime is missing or not executable.'
for path in bios licenses setup/profile; do
    [[ -d "$GAMEDIR/$path" && ! -L "$GAMEDIR/$path" ]] || srw3_launch_fail 69 "Required private-bundle directory is missing or unsafe: $path"
done
for path in bios/openbios.bin bios/OpenBIOS.LICENSE licenses/psxrecomp-LICENSE setup/PRIVATE_NOTICE.txt; do
    [[ -f "$GAMEDIR/$path" && -s "$GAMEDIR/$path" && ! -L "$GAMEDIR/$path" ]] || srw3_launch_fail 69 "Required private-bundle file is missing or unsafe: $path"
done
# These are runtime-owned player settings. Do not follow symlinks while the
# runtime may write defaults or remembered choices. Existing bytes stay intact.
for path in input.ini keybinds.ini bios.cfg disc.cfg; do
    srw3_fr_file_or_absent "$GAMEDIR/$path" || srw3_launch_fail 73 "Unsafe player settings file: $path"
done
if [[ -e "$GAMEDIR/mods" || -L "$GAMEDIR/mods" ]]; then
    [[ -d "$GAMEDIR/mods" && ! -L "$GAMEDIR/mods" ]] || srw3_launch_fail 73 'Unsafe mods directory.'
    srw3_fr_file_or_absent "$GAMEDIR/mods/state.toml" || srw3_launch_fail 73 'Unsafe mod settings file.'
fi
if [[ -e "$GAMEDIR/libs" || -L "$GAMEDIR/libs" ]]; then
    [[ -d "$GAMEDIR/libs" && ! -L "$GAMEDIR/libs" ]] || srw3_launch_fail 69 'Unsafe private library directory.'
fi
# No nested lock: this launcher owns the lock from hashing until game cleanup.
srw3_first_run_locked "$GAMEDIR" "$requested_chd" "$FIRST_RUN_BUNDLE" || exit $?
for path in saves/card1.mcd saves/card2.mcd logs/runtime.log; do
    srw3_fr_file_or_absent "$GAMEDIR/$path" || srw3_launch_fail 73 "Unsafe runtime output path: $path"
done
log_file="$GAMEDIR/logs/runtime.log"
printf '\nSRW3 private trial start\n' >> "$log_file" || srw3_launch_fail 73 'Cannot append runtime log.'

export XDG_CONFIG_HOME="$GAMEDIR" XDG_CACHE_HOME="$GAMEDIR/cache" XDG_DATA_HOME="$GAMEDIR/saves"
cd -- "$GAMEDIR" || srw3_launch_fail 73 'Cannot enter game directory.'
pm_platform_helper "$runtime" || srw3_launch_fail 70 'PortMaster platform helper failed.'
# Keep native SDL input. GPTOKEYB provides only the PortMaster exit helper.
if [[ -n ${GPTOKEYB:-} ]]; then
    read -r -a helper_command <<< "$GPTOKEYB"
    (( ${#helper_command[@]} )) && command -v "${helper_command[0]}" >/dev/null || srw3_launch_fail 70 'Configured exit helper is unavailable.'
    "${helper_command[@]}" srw3-runtime >> "$log_file" 2>&1 & helper_pid=$!
fi
if [[ -d "$GAMEDIR/libs" ]]; then
    export LD_LIBRARY_PATH="$GAMEDIR/libs${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
unset APPIMAGE
export PSX_OVERLAY_AUTOCOMPILE_OFF=1
"$runtime" --game "$SRW3_PREPARED_GAME" --disc "$SRW3_PREPARED_DISC" \
    --bios "$GAMEDIR/bios/openbios.bin" --renderer software \
    --memcard-dir "$GAMEDIR/saves" --no-launcher >> "$log_file" 2>&1 &
game_pid=$!
wait "$game_pid"; result=$?; game_pid=''
exit "$result"

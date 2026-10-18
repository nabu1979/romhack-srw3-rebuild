#!/bin/bash
# SPDX-License-Identifier: MIT
# Asset-free, unvalidated PortMaster launcher prototype. Requires Bash 4+.
# Never source gamedata.path, disc.path, or user settings as shell code.

fail() { printf 'SRW3 prototype: %s\n' "$2" >&2; if declare -F pm_message >/dev/null; then pm_message "$2"; fi; exit "$1"; }
read_line() {
    local -a lines=()
    [[ -f "$1" && ! -L "$1" ]] || return 1
    mapfile -t lines < "$1" || return 1
    [[ ${#lines[@]} == 1 && -n ${lines[0]} && ${lines[0]} != *$'\r'* ]] || return 1
    REPLY=${lines[0]}
}
# Refuse pre-existing symlinks in every mutable location we own.
plain_dir() { [[ ! -L "$1" ]] && { [[ -d "$1" ]] || mkdir -- "$1"; }; }
plain_file_or_absent() { [[ ! -L "$1" ]] && { [[ ! -e "$1" ]] || [[ -f "$1" ]]; }; }

scriptdir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P) || exit 73
GAMEDIR="$scriptdir/srw3"
[[ -d "$GAMEDIR" && ! -L "$GAMEDIR" ]] || fail 73 'Missing or unsafe srw3 directory.'
requested_data=''
while (( $# )); do
    case "$1" in
        --gamedata) (( $# >= 2 )) || fail 64 '--gamedata requires a directory.'; requested_data=$2; shift 2 ;;
        *) fail 64 'Only --gamedata DIRECTORY is accepted by this prototype.' ;;
    esac
done
if [[ -n "$requested_data" ]]; then
    requested_data=$(cd -- "$requested_data" && pwd -P) || fail 65 'Gamedata directory does not exist.'
    [[ "$requested_data" != *$'\n'* && "$requested_data" != *$'\r'* ]] || fail 65 'Newlines in gamedata paths are unsupported.'
fi

lock_owned=0; helper_pid=''; game_pid=''; pm_ready=0
cleanup() {
    local rc=$?
    trap - EXIT HUP INT TERM
    if [[ -n "$game_pid" ]]; then kill "$game_pid" 2>/dev/null || :; wait "$game_pid" 2>/dev/null || :; fi
    if [[ -n "$helper_pid" ]]; then kill "$helper_pid" 2>/dev/null || :; wait "$helper_pid" 2>/dev/null || :; fi
    if (( pm_ready )); then ( pm_finish ) || :; fi
    if (( lock_owned )); then rmdir -- "$GAMEDIR/.srw3-lock" 2>/dev/null || :; fi
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
mkdir -- "$GAMEDIR/.srw3-lock" 2>/dev/null || fail 75 'Another launch/update is active, or a stale .srw3-lock needs inspection.'
lock_owned=1

# Standard PortMaster control discovery; override is for trusted development mocks.
controlfolder=${SRW3_CONTROL_DIR:-}
if [[ -z "$controlfolder" ]]; then
    for candidate in /opt/system/Tools/PortMaster /opt/tools/PortMaster "${XDG_DATA_HOME:-$HOME/.local/share}/PortMaster" /roms/ports/PortMaster; do
        if [[ -f "$candidate/control.txt" ]]; then controlfolder=$candidate; break; fi
    done
fi
[[ -n "$controlfolder" && -f "$controlfolder/control.txt" ]] || fail 66 'PortMaster control.txt was not found.'
source "$controlfolder/control.txt"
if [[ -n ${CFW_NAME:-} ]]; then
    [[ "$CFW_NAME" =~ ^[a-zA-Z0-9_-]+$ ]] || fail 66 'Unsafe CFW name.'
    [[ ! -f "$controlfolder/mod_${CFW_NAME}.txt" ]] || source "$controlfolder/mod_${CFW_NAME}.txt"
fi
for function_name in get_controls pm_platform_helper pm_finish; do
    declare -F "$function_name" >/dev/null || fail 66 "PortMaster function missing: $function_name"
done
pm_ready=1
get_controls || fail 66 'PortMaster controller setup failed.'
export SDL_GAMECONTROLLERCONFIG="${sdl_controllerconfig:-}"

for path in saves cache logs; do plain_dir "$GAMEDIR/$path" || fail 73 "Unsafe writable directory: $path"; done
for path in settings.toml gamedata.path; do plain_file_or_absent "$GAMEDIR/$path" || fail 73 "Unsafe writable file: $path"; done

# Seed once. noclobber refuses replacement; future defaults never overwrite preferences.
if [[ ! -e "$GAMEDIR/settings.toml" ]]; then
    ( set -o noclobber; cat -- "$GAMEDIR/defaults/settings.toml" > "$GAMEDIR/settings.toml" ) || fail 73 'Could not seed settings.toml.'
fi
if [[ -n "$requested_data" ]]; then
    # Store inert text, never executable shell. Atomic replacement under our lock.
    temp=$(mktemp "$GAMEDIR/.gamedata-path.XXXXXX") || fail 73 'Could not create gamedata pointer.'
    printf '%s\n' "$requested_data" > "$temp" && mv -f -- "$temp" "$GAMEDIR/gamedata.path" || fail 73 'Could not save gamedata pointer.'
fi
if [[ -f "$GAMEDIR/gamedata.path" ]]; then
    read_line "$GAMEDIR/gamedata.path" || fail 65 'gamedata.path must contain one plain absolute directory path.'
    [[ "$REPLY" == /* ]] || fail 65 'gamedata.path must be absolute.'
    DATA=$(cd -- "$REPLY" && pwd -P) || fail 65 'Stored gamedata directory no longer exists.'
else
    DATA="$GAMEDIR/gamedata"
fi
[[ -f "$DATA/game.toml" ]] || fail 65 'Supply your own gamedata directory containing game.toml and disc.cue; launch with --gamedata DIRECTORY.'
disc=disc.cue
if [[ -e "$DATA/disc.path" || -L "$DATA/disc.path" ]]; then
    read_line "$DATA/disc.path" || fail 65 'disc.path must contain one plain relative disc filename.'
    disc=$REPLY
fi
case "$disc" in /*|..|../*|*/../*|*/..|*\\*|*$'\n'*|*$'\r'*) fail 65 'Unsafe relative disc path.';; esac
[[ -f "$DATA/$disc" ]] || fail 65 'Configured disc file is missing.'
# Resolve links too: disc links may not escape the explicitly selected asset directory.
disc_absolute=$(readlink -f -- "$DATA/$disc") || fail 65 'Cannot resolve disc path.'
[[ "$disc_absolute" == "$DATA/"* ]] || fail 65 'Disc path escapes gamedata directory.'

runtime="$GAMEDIR/srw3-runtime"
[[ -f "$runtime" && -x "$runtime" && ! -L "$runtime" ]] || fail 69 'No device-compatible runtime is included. This package is a mock-tested skeleton, not a release.'
export XDG_CONFIG_HOME="$GAMEDIR" XDG_CACHE_HOME="$GAMEDIR/cache" XDG_DATA_HOME="$GAMEDIR/saves"
unset APPIMAGE  # Upstream uses this as an alternative writable-state anchor.
cd -- "$GAMEDIR" || fail 73 'Cannot enter game directory.'
# Native SDL controller input remains native. GPTOKEYB is only the exit helper.
if [[ -n ${GPTOKEYB:-} ]]; then
    read -r -a helper_command <<< "$GPTOKEYB"
    "${helper_command[@]}" srw3-runtime & helper_pid=$!
fi
pm_platform_helper "$runtime" || fail 70 'PortMaster platform helper failed.'
"$runtime" --game "$DATA/game.toml" --disc "$disc_absolute" --renderer software --memcard-dir "$GAMEDIR/saves" --no-launcher &
game_pid=$!
wait "$game_pid"; result=$?; game_pid=''
exit "$result"

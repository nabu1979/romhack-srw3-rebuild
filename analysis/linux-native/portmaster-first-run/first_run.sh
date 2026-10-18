#!/bin/bash
# Trusted product code, Bash 4+. Does not execute a runtime, compiler or game.
# Source this file and call srw3_first_run_locked under the launcher's owned
# .srw3-lock. On success SRW3_PREPARED_DISC/GAME are absolute paths.

srw3_fr_error() { printf 'SRW3 setup: %s\n' "$2" >&2; return "$1"; }
srw3_fr_plain_path() {
    local item=$1
    [[ "$item" == /* ]] || return 1
    while :; do
        [[ ! -L "$item" ]] || return 1
        [[ "$item" != / ]] || break
        item=${item%/*}; [[ -n "$item" ]] || item=/
    done
}
srw3_fr_line() {
    local -a rows=()
    local probe bytes
    [[ -f "$1" && ! -L "$1" ]] || return 1
    bytes=$(stat -c '%s' -- "$1") || return 1
    [[ "$bytes" =~ ^[0-9]+$ && "$bytes" -le 4096 ]] || return 1
    # Bash variables cannot represent NUL; reject it before mapfile could drop it.
    if IFS= read -r -d '' probe < "$1"; then return 1; fi
    mapfile -t rows < "$1" || return 1
    [[ ${#rows[@]} == 1 && -n ${rows[0]} && ${rows[0]} != *$'\r'* ]] || return 1
    SRW3_FR_LINE=${rows[0]}
}
srw3_fr_file_or_absent() {
    [[ ! -L "$1" ]] && { [[ ! -e "$1" ]] || [[ -f "$1" ]]; }
}
srw3_first_run_locked() {
    # Contract: caller owns root/.srw3-lock for this entire call AND game run.
    # Presence is an accidental-misuse check, not proof of ownership/security.
    [[ $# == 3 ]] || { srw3_fr_error 64 'Expected state directory, optional CHD path, and trusted bundle directory.'; return $?; }
    local root=$1 requested=${2:-} bundle=$3 candidate='' expected size actual temp path
    SRW3_PREPARED_DISC=''; SRW3_PREPARED_GAME=''
    [[ "$root" != *$'\n'* && "$root" != *$'\r'* ]] || { srw3_fr_error 65 'Newlines in state paths are unsupported.'; return $?; }
    srw3_fr_plain_path "$root" && [[ -d "$root" ]] || { srw3_fr_error 73 'State directory must exist with no symlink components.'; return $?; }
    root=$(cd -- "$root" && pwd -P) || return 73
    [[ -d "$root/.srw3-lock" && ! -L "$root/.srw3-lock" ]] || { srw3_fr_error 75 'Caller must own the launch/update lock.'; return $?; }
    for path in sha256sum stat readlink mktemp cmp; do
        command -v "$path" >/dev/null || { srw3_fr_error 69 "Required device utility is missing: $path"; return $?; }
    done
    srw3_fr_line "$bundle/profile/disc.sha256" && [[ "$SRW3_FR_LINE" =~ ^[0-9a-f]{64}$ ]] || { srw3_fr_error 65 'Trusted SHA256 profile is invalid.'; return $?; }
    expected=$SRW3_FR_LINE
    srw3_fr_line "$bundle/profile/disc.size" && [[ "$SRW3_FR_LINE" =~ ^[1-9][0-9]{0,14}$ ]] || { srw3_fr_error 65 'Trusted size profile is invalid.'; return $?; }
    size=$SRW3_FR_LINE
    [[ -f "$bundle/profile/game.toml" && ! -L "$bundle/profile/game.toml" ]] || { srw3_fr_error 65 'Trusted game template is missing.'; return $?; }
    for path in game.toml selected-disc.path settings.toml input.ini; do
        srw3_fr_file_or_absent "$root/$path" || { srw3_fr_error 73 "Unsafe state file: $path"; return $?; }
    done
    for path in saves cache logs; do
        [[ ! -L "$root/$path" ]] && { [[ ! -e "$root/$path" ]] || [[ -d "$root/$path" ]]; } || { srw3_fr_error 73 "Unsafe state directory: $path"; return $?; }
    done
    # A changed product template requires an explicit reviewed migration. Never
    # silently overwrite a user's or another version's existing configuration.
    if [[ -f "$root/game.toml" ]] && ! cmp -s -- "$bundle/profile/game.toml" "$root/game.toml"; then
        srw3_fr_error 65 'Existing game.toml differs; preserve it and review migration before launch.'; return $?
    fi
    if [[ -n "$requested" ]]; then
        candidate=$requested
    elif [[ -e "$root/selected-disc.path" ]]; then
        srw3_fr_line "$root/selected-disc.path" || { srw3_fr_error 65 'Saved CHD pointer must be one inert absolute path.'; return $?; }
        [[ "$SRW3_FR_LINE" == /* ]] || { srw3_fr_error 65 'Saved CHD pointer is not absolute.'; return $?; }
        candidate=$SRW3_FR_LINE
    else
        # Controller-only first use: copy one CHD into srw3/gamedata, then launch.
        # No graphical picker dependency. Multiple candidates never choose silently.
        local -a candidates=()
        [[ ! -L "$root/gamedata" ]] || { srw3_fr_error 73 'gamedata must not be a symlink.'; return $?; }
        for path in "$root"/gamedata/*; do
            [[ -f "$path" && "${path,,}" == *.chd ]] && candidates+=("$path")
        done
        [[ ${#candidates[@]} == 1 ]] || { srw3_fr_error 65 'Place exactly one supported CHD in srw3/gamedata, or select it with --chd PATH.'; return $?; }
        candidate=${candidates[0]}
    fi
    [[ "$candidate" != *$'\n'* && "$candidate" != *$'\r'* && "${candidate,,}" == *.chd ]] || { srw3_fr_error 65 'Select a .chd path without newline characters.'; return $?; }
    candidate=$(readlink -f -- "$candidate") || { srw3_fr_error 65 'Cannot resolve selected CHD.'; return $?; }
    [[ "$candidate" != *$'\n'* && "$candidate" != *$'\r'* && -f "$candidate" && -r "$candidate" ]] || { srw3_fr_error 65 'Selected CHD is not a readable regular file.'; return $?; }
    actual=$(stat -c '%s' -- "$candidate") || return 65
    [[ "$actual" == "$size" ]] || { srw3_fr_error 65 'CHD size does not match the supported UI build.'; return $?; }
    printf 'SRW3 setup: verifying selected CHD SHA256...\n' >&2
    # Read on stdin: arbitrary path punctuation cannot affect sha256sum output.
    actual=$(sha256sum < "$candidate") || { srw3_fr_error 65 'CHD hash read failed.'; return $?; }
    actual=${actual%% *}
    [[ "$actual" == "$expected" ]] || { srw3_fr_error 65 'CHD SHA256 mismatch; no launch or settings replacement.'; return $?; }
    # All content/format checks precede state mutation. Per-file atomicity only.
    if [[ ! -e "$root/game.toml" ]]; then
        temp=$(mktemp "$root/.srw3-game.XXXXXX") || return 73
        if ! cat -- "$bundle/profile/game.toml" > "$temp" || ! mv -- "$temp" "$root/game.toml"; then
            rm -f -- "$temp"; srw3_fr_error 73 'Could not seed game.toml.'; return $?
        fi
    fi
    if [[ ! -e "$root/settings.toml" ]]; then
        temp=$(mktemp "$root/.srw3-settings.XXXXXX") || return 73
        if ! printf '# Player settings. Preserved by setup and updates.\n[video]\nfullscreen = 1\n' > "$temp" || ! mv -- "$temp" "$root/settings.toml"; then
            rm -f -- "$temp"; srw3_fr_error 73 'Could not seed settings.toml.'; return $?
        fi
    fi
    if [[ ! -e "$root/input.ini" ]]; then
        temp=$(mktemp "$root/.srw3-input.XXXXXX") || return 73
        if ! printf '%s\n' '[controller]' 'enabled = true' 'device = 0' 'deadzone = 8000' '' '[mapping]' 'up = dpup,lefty-' 'down = dpdown,lefty+' 'left = dpleft,leftx-' 'right = dpright,leftx+' 'cross = a' 'circle = b' 'square = x' 'triangle = y' 'l1 = leftshoulder' 'r1 = rightshoulder' 'l2 = lefttrigger' 'r2 = righttrigger' 'start = start' 'select = back' > "$temp" || ! mv -- "$temp" "$root/input.ini"; then
            rm -f -- "$temp"; srw3_fr_error 73 'Could not seed input.ini.'; return $?
        fi
    fi
    for path in saves cache logs; do [[ -d "$root/$path" ]] || mkdir -- "$root/$path" || return 73; done
    temp=$(mktemp "$root/.srw3-disc.XXXXXX") || return 73
    if ! printf '%s\n' "$candidate" > "$temp" || ! mv -f -- "$temp" "$root/selected-disc.path"; then
        rm -f -- "$temp"; srw3_fr_error 73 'Could not save selected CHD pointer.'; return $?
    fi
    SRW3_PREPARED_DISC=$candidate
    SRW3_PREPARED_GAME=$root/game.toml
}

srw3_first_run_main() (
    local root='' selected='' bundle lock_owned=0
    while (( $# )); do
        case "$1" in
            --state-dir) (( $# >= 2 )) || exit 64; root=$2; shift 2 ;;
            --chd) (( $# >= 2 )) || exit 64; selected=$2; [[ -n "$selected" ]] || exit 64; shift 2 ;;
            *) srw3_fr_error 64 'Usage: first_run.sh --state-dir ABSOLUTE_SRW3_DIR [--chd PATH]'; exit $? ;;
        esac
    done
    [[ -n "$root" && "$root" != *$'\n'* && "$root" != *$'\r'* ]] && srw3_fr_plain_path "$root" && [[ -d "$root" ]] || { srw3_fr_error 73 'Existing absolute state directory required.'; exit $?; }
    root=$(cd -- "$root" && pwd -P) || exit 73
    bundle=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P) || exit 73
    trap 'rc=$?; if (( lock_owned )); then rmdir -- "$root/.srw3-lock" 2>/dev/null || :; fi; exit "$rc"' EXIT
    trap 'exit 129' HUP; trap 'exit 130' INT; trap 'exit 143' TERM
    mkdir -- "$root/.srw3-lock" 2>/dev/null || { srw3_fr_error 75 'Launch/update lock exists; inspect before retry.'; exit $?; }
    lock_owned=1
    srw3_first_run_locked "$root" "$selected" "$bundle" || exit $?
    printf '%s\n' "$SRW3_PREPARED_DISC"
)
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then srw3_first_run_main "$@"; fi

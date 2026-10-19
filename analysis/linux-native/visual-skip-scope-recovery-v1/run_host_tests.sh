#!/bin/sh
# Host-only recovery tests. Does not run the legacy preparation scripts, guest
# code, ROM readers, or a game. All build outputs stay in this new directory.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
BUILD=$(mktemp -d "$HERE/.build-host-XXXXXXXX")
printf 'Isolated test output: %s\n' "$BUILD"
CXX=${CXX:-g++}
CC=${CC:-gcc}
UPSTREAM=${SRW_RECOVERY_TEST_UPSTREAM:-$ROOT/upstream/psxrecomp-53a057f548cd1f93f1b4d8300caaeded72f4160d}
GAME="$ROOT/public/visual-skip-game-recipe-v6"
HOST="$ROOT/public/visual-skip-runtime-v4"
COMMON='-std=c++17 -Wall -Wextra -Werror -Wpedantic'
for mode in o0 o2 ndebug ubsan asan; do
    case "$mode" in
        o0) flags='-O0' ;;
        o2) flags='-O2' ;;
        ndebug) flags='-O2 -DNDEBUG' ;;
        ubsan) flags='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all' ;;
        asan) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -no-pie' ;;
    esac
    printf "Mode: %s\n" "$mode"
    # Explicit new source and include override; no legacy pin substitutions.
    "$CXX" $COMMON $flags -I"$HERE" "$HERE/visual_skip_scope.cpp" \
        "$HERE/test_visual_skip_scope.cpp" -o "$BUILD/scope-$mode"
    ASAN_OPTIONS=detect_leaks=0 "$BUILD/scope-$mode" > "$BUILD/scope-$mode.log"
    cat "$BUILD/scope-$mode.log"
    for binding in decoder bridge; do
        if [ "$binding" = bridge ]; then
            set -- -DSRW_TEST_RUNTIME_BRIDGE "$GAME/runtime_bridge.cpp"
        else
            set --
        fi
        "$CXX" $COMMON $flags "$@" -I"$HERE" -I"$GAME" -I"$HOST" \
            -I"$UPSTREAM/runtime/include" "$GAME/title_decoder.cpp" \
            "$HERE/visual_skip_scope.cpp" "$GAME/test_title_decoder.cpp" \
            -o "$BUILD/$binding-$mode"
        ASAN_OPTIONS=detect_leaks=0 "$BUILD/$binding-$mode" > "$BUILD/$binding-$mode.log"
        cat "$BUILD/$binding-$mode.log"
    done
    "$CXX" $COMMON $flags -I"$HERE" -I"$HOST" -I"$UPSTREAM/runtime/src" \
        "$HERE/visual_skip_scope.cpp" "$HOST/test_runtime_host.cpp" -o "$BUILD/host-$mode"
    env -u PSX_SRW_VISUAL_SCOPE_AUDIT ASAN_OPTIONS=detect_leaks=0 \
        "$BUILD/host-$mode" > "$BUILD/host-$mode.log"
    cat "$BUILD/host-$mode.log"
done
"$CC" -std=c11 -O2 -Wall -Wextra -Werror -Wpedantic \
    "$HOST/test_debug_input_pending.c" -o "$BUILD/debug-pending"
"$BUILD/debug-pending" > "$BUILD/debug-pending.log"
cat "$BUILD/debug-pending.log"
env PSX_SRW_VISUAL_SCOPE_AUDIT=1 "$BUILD/host-o0" > "$BUILD/audit.stdout" 2> "$BUILD/audit.log"
env PSX_SRW_VISUAL_SCOPE_AUDIT=0 "$BUILD/host-o0" > "$BUILD/audit-off.stdout" 2> "$BUILD/audit-off.log"
env PSX_SRW_VISUAL_SCOPE_AUDIT=01 "$BUILD/host-o0" > "$BUILD/audit-other.stdout" 2> "$BUILD/audit-other.log"
# Copy the exact retained audit test and its log inputs; assertions and the
# source file remain byte-identical. The test's relative .build locator is valid.
mkdir -p "$BUILD/audit-check/.build"
cp "$HOST/test_audit_output.py" "$BUILD/audit-check/test_audit_output.py"
cp "$BUILD/audit.log" "$BUILD/audit-off.log" "$BUILD/audit-other.log" "$BUILD/audit-check/.build/"
python3 "$BUILD/audit-check/test_audit_output.py"
printf 'PASS all recovery host-only modes; artifacts %s\n' "$BUILD"

#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 verify_sources.py
mkdir -p .build
cc=${CC:-cc}
for mode in debug optimized sanitized; do
    case "$mode" in
        debug) flags='-O0 -g';;
        optimized) flags='-O2 -DNDEBUG';;
        sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;
    esac
    "$cc" -D_POSIX_C_SOURCE=200809L -std=c11 -Wall -Wextra -Wpedantic -Werror $flags \
        -I../../psxrecomp/runtime/include -I../../psxrecomp/runtime/src \
        cd_volume_wire.c test_cd_volume_stage.c -o ".build/test-$mode"
    echo "=== CD volume $mode ==="
    ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ".build/test-$mode"
done

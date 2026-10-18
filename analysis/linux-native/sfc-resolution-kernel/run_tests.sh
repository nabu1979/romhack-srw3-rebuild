#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
cd "$(dirname "$0")"
CXX=${CXX:-g++}
mkdir -p .build
python3 -B generate_saved_vectors.py
common='-std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror -I.build'
for mode in debug optimized sanitized; do
    case "$mode" in
        debug) flags='-O0 -g' ;;
        optimized) flags='-O2 -DNDEBUG' ;;
        sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer' ;;
    esac
    # Fixed flag lists intentionally split. This compiles only our pure kernel/tests.
    "$CXX" $common $flags sfc_resolution_kernel.cpp test_sfc_resolution_kernel.cpp \
        -o ".build/test-$mode"
    echo "=== $mode ==="
    if [ "$mode" = sanitized ]; then
        # This executor does not support LeakSanitizer under ptrace. Address
        # and undefined-behavior checks remain enabled, halt-on-error.
        ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 \
            UBSAN_OPTIONS=halt_on_error=1 ".build/test-$mode"
    else
        ".build/test-$mode"
    fi
done

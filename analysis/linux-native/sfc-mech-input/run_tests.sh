#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
cd "$(dirname "$0")"
CXX=${CXX:-g++}
mkdir -p .build
common='-std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror -I../sfc-prepared-input -I../sfc-core -I../sfc-growth-input'
echo "Compiler: $("$CXX" --version | head -n 1)"
for mode in debug optimized sanitized; do
    case "$mode" in
        debug) flags='-O0 -g' ;;
        optimized) flags='-O2 -DNDEBUG' ;;
        sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer' ;;
    esac
    "$CXX" $common $flags sfc_mech_input.cpp test_sfc_mech_input.cpp \
        ../sfc-growth-input/sfc_growth_input.cpp \
        ../sfc-prepared-input/sfc_prepared_input.cpp ../sfc-core/sfc_core.cpp \
        -o ".build/test-$mode"
    echo "=== $mode ==="
    if [ "$mode" = sanitized ]; then
        # LeakSanitizer alone is disabled for the executor's ptrace restriction.
        ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 \
            ".build/test-$mode"
    else
        ".build/test-$mode"
    fi
done

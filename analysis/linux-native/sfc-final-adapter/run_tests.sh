#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
cd "$(dirname "$0")"
CXX=${CXX:-g++}
mkdir -p .build
common='-std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror -I../sfc-core'
for mode in debug optimized sanitized; do
    case "$mode" in
        debug) flags='-O0 -g' ;;
        optimized) flags='-O2 -DNDEBUG' ;;
        sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer' ;;
    esac
    # Intentional word splitting: fixed compiler-flag lists, no external code.
    "$CXX" $common $flags sfc_final_adapter.cpp test_sfc_final_adapter.cpp \
        ../sfc-core/sfc_core.cpp -o ".build/test-$mode"
    "$CXX" $common $flags sfc_final_adapter.cpp test_dependency_contract.cpp \
        -o ".build/dependency-$mode"
    echo "=== $mode ==="
    if [ "$mode" = sanitized ]; then
        # LeakSanitizer is unsupported under the executor's ptrace; ASan and
        # UBSan remain enabled and halt immediately on any detected violation.
        ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 \
            UBSAN_OPTIONS=halt_on_error=1 ".build/test-$mode"
        ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 \
            UBSAN_OPTIONS=halt_on_error=1 ".build/dependency-$mode"
    else
        ".build/test-$mode"
        ".build/dependency-$mode"
    fi
done

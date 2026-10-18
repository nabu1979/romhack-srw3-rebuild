#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
cd "$(dirname "$0")"
CXX=${CXX:-g++}
mkdir -p .build
common='-std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror -I../sfc-core -I../sfc-prepared-input -I../sfc-growth-input -I../sfc-mech-input'
sources='fixed_exchange.cpp ../sfc-growth-input/sfc_growth_input.cpp ../sfc-mech-input/sfc_mech_input.cpp ../sfc-prepared-input/sfc_prepared_input.cpp ../sfc-core/sfc_core.cpp'
for mode in debug optimized sanitized; do
    case "$mode" in
        debug) flags='-O0 -g' ;;
        optimized) flags='-O2 -DNDEBUG' ;;
        sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer' ;;
    esac
    "$CXX" $common $flags $sources test_fixed_exchange.cpp -o ".build/test-$mode"
    "$CXX" $common $flags $sources verify_private_rom.cpp -o ".build/verify-$mode"
    echo "=== $mode ==="
    if [ "$mode" = sanitized ]; then
        ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ".build/test-$mode"
    else
        ".build/test-$mode"
    fi
done

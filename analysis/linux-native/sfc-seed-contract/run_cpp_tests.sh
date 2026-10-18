#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';; optimized) flags='-O2 -DNDEBUG';; sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';; esac
 ${CXX:-g++} -std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror $flags reset_seed.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp test_reset_seed.cpp -o .build/reset-$mode
 echo "=== $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/reset-$mode
done

#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 verify_sources.py
rom=${1:-../../private/sfc-source/srw3-original.sfc}
mkdir -p .build
cxx=${CXX:-c++}
for mode in debug optimized sanitized; do
    case "$mode" in
        debug) flags='-O0 -g';;
        optimized) flags='-O2 -DNDEBUG';;
        sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;
    esac
    "$cxx" -std=c++17 -Wall -Wextra -Wpedantic -Werror $flags \
      card_rng_lifecycle.cpp posix_boot_store.cpp test_card_rng_lifecycle.cpp \
      ../sfc-seed-contract/reset_seed.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp \
      -o ".build/test-$mode"
    echo "=== card RNG lifecycle $mode ==="
    ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ".build/test-$mode" "$rom"
done

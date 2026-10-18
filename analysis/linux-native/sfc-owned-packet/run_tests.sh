#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';; optimized) flags='-O2 -DNDEBUG';; sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';; esac
 ${CXX:-g++} -std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror $flags sfc_owned_packet.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp ../sfc-core/sfc_core.cpp test_packet.cpp -o .build/packet-$mode
 echo "=== $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/packet-$mode
 ${CXX:-g++} -std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror $flags sfc_owned_packet.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp test_dependency.cpp -o .build/dependency-$mode
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/dependency-$mode
done

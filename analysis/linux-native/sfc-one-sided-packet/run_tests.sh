#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
for mode in O0 O2 sanitizer; do
 case "$mode" in O0) flags='-O0 -g';; O2) flags='-O2';; sanitizer) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';; esac
 c++ -std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror $flags one_sided_packet.cpp ../sfc-owned-packet/sfc_owned_packet.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp ../sfc-core/sfc_core.cpp test_one_sided.cpp -o .build/test-$mode
 echo "$mode"
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/test-$mode
done

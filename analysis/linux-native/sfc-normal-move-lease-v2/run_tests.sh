#!/bin/sh
# Private authored tests; no new license grant.
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d /tmp/srw-move-lease-v2.XXXXXX)
trap 'rm -rf "$out"' EXIT HUP INT TERM
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';; optimized) flags='-O2 -DNDEBUG';; sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie -no-pie';; esac
 ${CXX:-c++} -std=c++17 -Wall -Wextra -Wpedantic -Werror $flags move_lease.cpp test_move_lease.cpp -o "$out/$mode"
 echo "=== $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 "$out/$mode"
done

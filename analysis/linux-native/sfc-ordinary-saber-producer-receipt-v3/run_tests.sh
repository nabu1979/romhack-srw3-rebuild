#!/bin/sh
# Private authored host-only tests; no new license grant.
set -eu
cd "$(dirname "$0")"
python3 -B verify_revision.py
python3 -B verify_sources.py
python3 -B test_source.py
python3 -B -O test_source.py
out=$(mktemp -d /tmp/srw-saber-selection.XXXXXX)
trap 'rm -rf "$out"' EXIT HUP INT TERM
rom=$(realpath "${1:-../../private/sfc-source/srw3-original.sfc}")
boot=$(realpath "${2:-../../private/project/disc/SLPS_025.30}")
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';;optimized) flags='-O2 -DNDEBUG';;sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;esac
 ${CXX:-c++} -std=c++17 -Wall -Wextra -Wpedantic -Werror $flags producer_receipt.cpp test_producer.cpp \
 ../sfc-profile-boot-posix/boot_runtime.cpp ../sfc-profile-session-production/profile_session.cpp \
 ../sfc-card-rng-lifecycle/card_rng_lifecycle.cpp ../sfc-seed-contract/reset_seed.cpp \
 ../sfc-resolution-kernel/sfc_resolution_kernel.cpp -o "$out/test-$mode"
 echo "=== ordinary producer receipt $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 python3 -B test_source.py --feed "$out/test-$mode" "$rom" "$boot"
done
python3 -B verify_sources.py

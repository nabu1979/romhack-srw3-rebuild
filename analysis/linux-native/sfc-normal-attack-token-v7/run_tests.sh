#!/bin/sh
# Private prototype additions; no new license grant.
set -eu
cd "$(dirname "$0")"
python3 -B ../sfc-normal-move-action-source/verify_sources.py
python3 -B ../sfc-normal-target-response-source/verify_sources.py
python3 -B verify_sources.py
mkdir -p .build
out=$(mktemp -d /tmp/srw-action-v5.XXXXXX)
trap 'rm -rf "$out"' EXIT HUP INT TERM
rom=$(realpath "${1:-../../private/sfc-source/srw3-original.sfc}")
boot=$(realpath "${2:-../../private/project/disc/SLPS_025.30}")
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';; optimized) flags='-O2 -DNDEBUG';; sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';; esac
 ${CXX:-c++} -std=c++17 -Wall -Wextra -Wpedantic -Werror $flags action_token.cpp test_action_token.cpp ../sfc-normal-move-lease-v2/move_lease.cpp \
  ../sfc-profile-boot-posix/boot_runtime.cpp ../sfc-profile-session-production/profile_session.cpp \
  ../sfc-card-rng-lifecycle/card_rng_lifecycle.cpp ../sfc-seed-contract/reset_seed.cpp \
  ../sfc-resolution-kernel/sfc_resolution_kernel.cpp -o "$out/test-$mode"
 echo "=== action-token $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 python3 -B feed_tests.py "$out/test-$mode" "$rom" "$boot"
done
python3 -B ../sfc-normal-target-response-source/verify_sources.py
python3 -B verify_sources.py

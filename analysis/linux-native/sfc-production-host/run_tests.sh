#!/bin/sh
# Private prototype additions; no new license grant.
set -eu
cd "$(dirname "$0")"
python3 -B verify_migration.py
mkdir -p .build
rom=$(realpath "${1:-../../private/sfc-source/srw3-original.sfc}")
boot=$(realpath "${2:-../../private/project/disc/SLPS_025.30}")
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';;optimized) flags='-O2 -DNDEBUG';;sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;esac
 ${CXX:-c++} -std=c++17 -Wall -Wextra -Wpedantic -Werror $flags production_host.cpp card_owner_bridge.cpp test_host.cpp \
  ../sfc-profile-boot-posix/boot_runtime.cpp ../sfc-profile-session-production/profile_session.cpp \
  ../sfc-card-rng-lifecycle/card_rng_lifecycle.cpp ../sfc-seed-contract/reset_seed.cpp \
  ../sfc-resolution-kernel/sfc_resolution_kernel.cpp -o .build/test-$mode
 echo "=== production-host $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/test-$mode "$rom" "$boot"
done
python3 -B verify_migration.py

#!/bin/sh
# Private prototype additions; no new license grant.
set -eu
cd "$(dirname "$0")"
mkdir -p .build
rom=$(realpath "${1:-../../private/sfc-source/srw3-original.sfc}")
boot=$(realpath "${2:-../../private/project/disc/SLPS_025.30}")
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';;optimized) flags='-O2 -DNDEBUG';;sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;esac
 ${CXX:-c++} -std=c++17 -Wall -Wextra -Wpedantic -Werror $flags -DSRW_SFC_TITLE_PROBE_TEST \
  runtime_bridge.cpp test_bridge.cpp ../sfc-production-host/production_host.cpp ../sfc-production-host/card_owner_bridge.cpp \
  ../sfc-profile-boot-posix/boot_runtime.cpp ../sfc-profile-session-production/profile_session.cpp \
  ../sfc-card-rng-lifecycle/card_rng_lifecycle.cpp ../sfc-seed-contract/reset_seed.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp -o .build/test-$mode
 echo "=== title-probe $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/test-$mode "$rom" "$boot"
done
# Production branch also compiles; it is not run and has no test hook export.
${CXX:-c++} -std=c++17 -Wall -Wextra -Wpedantic -Werror -O2 -c runtime_bridge.cpp -o .build/production-bridge.o
! nm -g --defined-only .build/production-bridge.o | grep srw_sfc_title_test_failure

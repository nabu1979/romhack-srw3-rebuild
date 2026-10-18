#!/bin/sh
# Private prototype additions; no new license grant.
set -eu
cd "$(dirname "$0")"
python3 -B ../sfc-profile-session-production/verify_migration.py
python3 -B verify_sources.py
rom=${1:-../../private/sfc-source/srw3-original.sfc}
mkdir -p .build
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';;optimized) flags='-O2 -DNDEBUG';;sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;esac
 ${CXX:-c++} -std=c++17 -Wall -Wextra -Wpedantic -Werror $flags \
   boot_runtime.cpp test_boot_runtime.cpp ../sfc-profile-session-production/profile_session.cpp \
   ../sfc-card-rng-lifecycle/card_rng_lifecycle.cpp ../sfc-seed-contract/reset_seed.cpp \
   ../sfc-resolution-kernel/sfc_resolution_kernel.cpp -o .build/test-$mode
 echo "=== production candidate $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/test-$mode "$rom"
 # Frozen legacy Session/wire suite, built and run here in synthetic temp roots.
 ${CXX:-c++} -std=c++17 -Wall -Wextra -Wpedantic -Werror $flags \
   ../sfc-card-rng-lifecycle/card_rng_lifecycle.cpp ../sfc-card-rng-lifecycle/posix_boot_store.cpp \
   ../sfc-card-rng-lifecycle/test_card_rng_lifecycle.cpp ../sfc-seed-contract/reset_seed.cpp \
   ../sfc-resolution-kernel/sfc_resolution_kernel.cpp -o .build/legacy-$mode
 echo "=== preserved legacy $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/legacy-$mode "$rom"
done
python3 -B verify_sources.py
python3 -B ../sfc-profile-session-production/verify_migration.py

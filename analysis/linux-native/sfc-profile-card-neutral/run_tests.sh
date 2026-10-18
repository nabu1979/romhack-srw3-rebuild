#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
boot=${1:-../../private/project/disc/SLPS_025.30}
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';; optimized) flags='-O2 -DNDEBUG';; sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';; esac
 common='-std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror'
 ${CXX:-c++} $common $flags card_owner_bridge.cpp ../sfc-profile-session-v2/profile_session.cpp test_card_bridge.cpp -o .build/test-$mode
 echo "=== neutral card pure $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/test-$mode "$boot"
 ${CXX:-c++} $common $flags -I../../psxrecomp/runtime/include card_owner_bridge.cpp ../sfc-profile-session-v2/profile_session.cpp ../sfc-profile-neutral-runtime/host_contract.cpp test_native_bridge.cpp -o .build/native-$mode
 echo "=== neutral card native stub $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/native-$mode "$boot"
done

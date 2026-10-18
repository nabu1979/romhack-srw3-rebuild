#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -B verify_sources.py
python3 -B test_prepare.py
mkdir -p .build
boot=${1:-../../private/project/disc/SLPS_025.30}
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';; optimized) flags='-O2 -DNDEBUG';; sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';; esac
 ${CXX:-c++} -std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror $flags card_owner_bridge.cpp ../sfc-profile-session/profile_session.cpp test_card_bridge.cpp -o .build/test-$mode
 echo "=== card bridge $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/test-$mode "$boot"
 ${CXX:-c++} -std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror $flags -I../../psxrecomp/runtime/include card_owner_bridge.cpp ../sfc-profile-session/profile_session.cpp test_native_bridge.cpp -o .build/native-$mode
 echo "=== card native stub $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/native-$mode "$boot"
done
python3 -B verify_sources.py

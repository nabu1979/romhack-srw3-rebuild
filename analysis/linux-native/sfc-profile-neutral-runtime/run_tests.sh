#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
common='-std=c++17 -Wall -Wextra -Wpedantic -Werror -I../scene1-source-adapter -I../scene1-actor-mapping -I../sfc-growth-input -I../sfc-mech-input -I../sfc-prepared-input -I../sfc-core -I../../psxrecomp/runtime/include'
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';; optimized) flags='-O2 -DNDEBUG';; sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';; esac
 ${CXX:-c++} $common $flags host_contract.cpp ../sfc-profile-session-v2/profile_session.cpp test_host.cpp -pthread -o .build/host-$mode
 echo "=== neutral host $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/host-$mode
 ${CXX:-c++} $common $flags host_contract.cpp ../sfc-profile-session-v2/profile_session.cpp ../sfc-rng-wire/sfc_rng_wire.cpp ../sfc-gundam-rifle-runtime/fixture_gate.cpp test_native_routing.cpp -o .build/routing-$mode
 for selected in rifle saber; do
  echo "=== actual native wrapper / $selected link stub $mode ==="
  ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/routing-$mode "$selected"
 done
done

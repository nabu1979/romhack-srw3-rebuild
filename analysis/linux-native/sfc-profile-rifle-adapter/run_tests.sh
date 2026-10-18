#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$#" -ne 4 ]; then echo 'Usage: sh run_tests.sh SFC BOOT CHECKPOINT ORDINARY_RNG' >&2; exit 2; fi
mkdir -p .build
common='-std=c++17 -Wall -Wextra -Wpedantic -Werror -I../scene1-source-adapter -I../scene1-actor-mapping -I../sfc-growth-input -I../sfc-mech-input -I../sfc-prepared-input -I../sfc-core -I../../psxrecomp/runtime/include'
real='../sfc-gundam-rifle-runtime/runtime_reader.cpp ../sfc-gundam-rifle-runtime/source_proof.cpp ../sfc-gundam-rifle-runtime/fixture_gate.cpp ../sfc-gundam-rifle-owner/gundam_rifle_owner.cpp ../sfc-gundam-rifle-arithmetic/gundam_rifle_arithmetic.cpp ../sfc-gundam-rifle-source/gundam_rifle_source.cpp ../sfc-one-sided-packet/one_sided_packet.cpp ../sfc-owned-packet/sfc_owned_packet.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp ../sfc-prepared-input/sfc_prepared_input.cpp ../sfc-core/sfc_core.cpp ../scene1-source-adapter/scene1_source_adapter.cpp ../scene1-actor-mapping/scene1_actor_mapping.cpp ../sfc-growth-input/sfc_growth_input.cpp ../sfc-mech-input/sfc_mech_input.cpp ../sfc-rng-wire/sfc_rng_wire.cpp ../sfc-profile-session/profile_session.cpp rifle_session_adapter.cpp'
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';; optimized) flags='-O2 -DNDEBUG';; sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';; esac
 ${CXX:-g++} $common $flags $real test_bridge.cpp -lz -o .build/bridge-$mode
 echo "=== shared bridge $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/bridge-$mode "$1" "$2" "$3" "$4"
done

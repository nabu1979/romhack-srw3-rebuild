#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$#" -ne 3 ]; then echo 'Usage: sh run_tests.sh ORIGINAL_SFC UI_BOOT FRESH_CHECKPOINT' >&2; exit 2; fi
CXX=${CXX:-g++}
mkdir -p .build
common='-std=c++17 -Wall -Wextra -Wpedantic -Werror -I../scene1-source-adapter -I../scene1-actor-mapping -I../sfc-growth-input -I../sfc-mech-input -I../sfc-prepared-input -I../sfc-core'
real='runtime_reader.cpp source_proof.cpp fixture_gate.cpp ../sfc-gundam-rifle-owner/gundam_rifle_owner.cpp ../sfc-gundam-rifle-arithmetic/gundam_rifle_arithmetic.cpp ../sfc-gundam-rifle-source/gundam_rifle_source.cpp ../sfc-one-sided-packet/one_sided_packet.cpp ../sfc-owned-packet/sfc_owned_packet.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp ../sfc-prepared-input/sfc_prepared_input.cpp ../sfc-core/sfc_core.cpp ../scene1-source-adapter/scene1_source_adapter.cpp ../scene1-actor-mapping/scene1_actor_mapping.cpp ../sfc-growth-input/sfc_growth_input.cpp ../sfc-mech-input/sfc_mech_input.cpp ../sfc-rng-wire/sfc_rng_wire.cpp'
for mode in debug optimized sanitized; do
 case "$mode" in
 debug) flags='-O0 -g';;
 optimized) flags='-O2 -DNDEBUG';;
 sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;
 esac
 "$CXX" $common $flags $real test_reader.cpp -lz -o .build/reader-$mode
 echo "=== reader $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/reader-$mode "$1" "$2" "$3"
 "$CXX" $common $flags -I../../psxrecomp/runtime/include $real test_bridge.cpp -lz -o .build/bridge-$mode
 echo "=== bridge $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/bridge-$mode "$1" "$2" "$3"
done
for optimization in normal optimized; do
 if [ "$optimization" = optimized ]; then pyflags='-B -O'; else pyflags='-B'; fi
 echo "=== static writer $optimization ==="
 python3 $pyflags test_writer_fields.py
 echo "=== static cleanup $optimization ==="
 python3 $pyflags test_cleanup_fields.py
 echo "=== original splice $optimization ==="
 python3 $pyflags test_prepare.py
done

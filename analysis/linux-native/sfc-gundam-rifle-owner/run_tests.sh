#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$#" -ne 2 ]; then echo 'Usage: sh run_tests.sh ORIGINAL_SFC CURRENT_UI_BOOT' >&2; exit 2; fi
CXX=${CXX:-g++}
mkdir -p .build
common='-std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror -I../scene1-source-adapter -I../scene1-actor-mapping -I../sfc-growth-input -I../sfc-mech-input -I../sfc-prepared-input -I../sfc-core'
pure='gundam_rifle_owner.cpp test_owner.cpp test_arithmetic_double.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp'
real='gundam_rifle_owner.cpp test_private.cpp ../sfc-gundam-rifle-arithmetic/gundam_rifle_arithmetic.cpp ../sfc-gundam-rifle-source/gundam_rifle_source.cpp ../sfc-one-sided-packet/one_sided_packet.cpp ../sfc-owned-packet/sfc_owned_packet.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp ../sfc-prepared-input/sfc_prepared_input.cpp ../sfc-core/sfc_core.cpp ../scene1-source-adapter/scene1_source_adapter.cpp ../scene1-actor-mapping/scene1_actor_mapping.cpp ../sfc-growth-input/sfc_growth_input.cpp ../sfc-mech-input/sfc_mech_input.cpp'
for mode in debug optimized sanitized; do
 case "$mode" in
 debug) flags='-O0 -g';;
 optimized) flags='-O2 -DNDEBUG';;
 sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;
 esac
 "$CXX" $common $flags -DSRW3_RIFLE_OWNER_SYNTHETIC_TEST $pure -o .build/synthetic-$mode
 echo "=== synthetic $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/synthetic-$mode
 "$CXX" $common $flags $real -o .build/private-$mode
 echo "=== original-input $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/private-$mode "$1" "$2"
done
if nm -C .build/private-debug | grep -q 'synthetic_outcome'; then
 echo 'ERROR: synthetic arithmetic linked into original-input executable' >&2; exit 1
fi
for member in phase_ token_; do
 if printf '#include "gundam_rifle_owner.hpp"\nint main(){srw3::gundam_rifle_owner::Owner x; (void)x.%s;}\n' "$member" | "$CXX" $common -x c++ -c -o .build/private-member.o - >.build/private-member.log 2>&1; then
  echo 'ERROR: owner state publicly mutable' >&2; exit 1
 fi
 grep -q 'private' .build/private-member.log
done
echo 'production_double_absent=true private_state_compile_rejections=2'

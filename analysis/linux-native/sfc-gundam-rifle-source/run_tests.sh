#!/bin/sh
set -eu
cd "$(dirname "$0")"
CXX=${CXX:-g++}
mkdir -p .build
common='-std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror -I../scene1-source-adapter -I../scene1-actor-mapping -I../sfc-growth-input -I../sfc-mech-input -I../sfc-prepared-input -I../sfc-core'
sources='gundam_rifle_source.cpp ../scene1-source-adapter/scene1_source_adapter.cpp ../scene1-actor-mapping/scene1_actor_mapping.cpp ../sfc-growth-input/sfc_growth_input.cpp ../sfc-mech-input/sfc_mech_input.cpp'
for mode in debug optimized sanitized; do
 case "$mode" in
 debug) flags='-O0 -g';;
 optimized) flags='-O2 -DNDEBUG';;
 sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;
 esac
 "$CXX" $common $flags -DGUNDAM_RIFLE_SOURCE_TESTING -DSCENE1_SOURCE_ADAPTER_TESTING $sources test_gundam_rifle_source.cpp -o .build/test-$mode
 echo "=== $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/test-$mode
done
"$CXX" $common -O2 -c gundam_rifle_source.cpp -o .build/production.o
if nm -C .build/production.o | grep -E 'test_only|derive_actor|fixed_exchange::selections'; then
 echo 'Forbidden production symbol' >&2; exit 1
fi
echo 'production_symbol_boundary=PASS'
for misuse in qualification role; do
 case "$misuse" in
 qualification) construct='srw3::gundam_rifle_source::Qualification q(true);';;
 role) construct='srw3::gundam_rifle_source::InitialRoleMetadata r(0U, true);';;
 esac
 printf '#include "gundam_rifle_source.hpp"\nint main() {%s}\n' "$construct" > .build/reject-$misuse.cpp
 if "$CXX" $common -I. -c .build/reject-$misuse.cpp -o .build/reject-$misuse.o > .build/reject-$misuse.log 2>&1; then
  echo "Unexpected public constructor: $misuse" >&2;exit 1
 fi
done
echo 'unchecked_constructor_rejections=2'

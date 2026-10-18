#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
common='-std=c++17 -Wall -Wextra -Wpedantic -Werror -I../scene1-source-adapter -I../scene1-actor-mapping -I../sfc-growth-input -I../sfc-mech-input -I../sfc-prepared-input -I../sfc-core -I../../psxrecomp/runtime/include'
sources=$(sed 's|^|../|' sources.list)
rom=../../private/sfc-source/srw3-original.sfc
boot=../../private/project/disc/SLPS_025.30
rifle=../../private/owned-fixtures-v1/ordinary_hits.rng
saber=../../private/lethal-fixtures-v3/miss_ordinary_then_miss_critical.rng
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';; optimized) flags='-O2 -DNDEBUG';; sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';; esac
 ${CXX:-c++} $common $flags $sources test_production_link.cpp -o .build/production-$mode
 echo "=== all 31 production host TUs rebuilt $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/production-$mode rifle_fixture_v3 "$rom" "$boot" "$rifle"
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/production-$mode gm_saber_initial_nonlethal_v1 "$rom" "$boot" "$saber"
done

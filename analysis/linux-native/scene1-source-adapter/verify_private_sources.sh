#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$#" -ne 2 ]; then echo 'Usage: verify_private_sources.sh ORIGINAL_SFC BOOT' >&2; exit 2; fi
CXX=${CXX:-g++}
mkdir -p .build
common='-std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror -I../scene1-actor-mapping -I../sfc-growth-input -I../sfc-mech-input -I../sfc-prepared-input -I../sfc-core'
sources='scene1_source_adapter.cpp verify_private_sources.cpp ../scene1-actor-mapping/scene1_actor_mapping.cpp ../sfc-growth-input/sfc_growth_input.cpp ../sfc-mech-input/sfc_mech_input.cpp ../sfc-prepared-input/sfc_prepared_input.cpp ../sfc-core/sfc_core.cpp'
for mode in debug optimized sanitized; do
    case "$mode" in
        debug) flags='-O0 -g';;
        optimized) flags='-O2 -DNDEBUG';;
        sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;
    esac
    "$CXX" $common $flags $sources -o ".build/verify-private-$mode"
    echo "=== $mode ==="
    if [ "$mode" = sanitized ]; then
        ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ".build/verify-private-$mode" "$1" "$2"
    else
        ".build/verify-private-$mode" "$1" "$2"
    fi
done

#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
sources='owned_trial.cpp ../sfc-owned-packet/sfc_owned_packet.cpp ../sfc-exchange-state/sfc_exchange_state.cpp ../sfc-rng-wire/sfc_rng_wire.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp ../sfc-fixed-exchange/fixed_exchange.cpp ../sfc-growth-input/sfc_growth_input.cpp ../sfc-mech-input/sfc_mech_input.cpp ../sfc-prepared-input/sfc_prepared_input.cpp ../sfc-core/sfc_core.cpp'
includes='-I../sfc-growth-input -I../sfc-mech-input -I../sfc-prepared-input -I../sfc-core'
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';; optimized) flags='-O2 -DNDEBUG';; sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';; esac
 ${CXX:-g++} -std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror $flags $includes $sources test_owned_trial.cpp -o .build/test-$mode
 echo "=== $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/test-$mode
done
python3 test_prepare_owned_source.py

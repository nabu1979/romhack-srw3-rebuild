#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 verify_sources.py
mkdir -p .build
cxx=${CXX:-c++}
sources="sfc_snapshot_preflight.cpp ../sfc-save-codec/sfc_save_codec.cpp ../sfc-exchange-state/sfc_exchange_state.cpp ../sfc-owned-lethal-trial/trial_model.cpp ../sfc-lethal-contract/sfc_lethal_contract.cpp ../sfc-owned-packet/sfc_owned_packet.cpp ../sfc-rng-wire/sfc_rng_wire.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp ../sfc-fixed-exchange/fixed_exchange.cpp ../sfc-growth-input/sfc_growth_input.cpp ../sfc-mech-input/sfc_mech_input.cpp ../sfc-prepared-input/sfc_prepared_input.cpp ../sfc-core/sfc_core.cpp"
# Check the new translation units with the stricter conversion warnings too.
for unit in sfc_snapshot_preflight test_sfc_snapshot_preflight; do
    "$cxx" -I../sfc-core -I../sfc-prepared-input -I../sfc-growth-input -I../sfc-mech-input \
        -std=c++17 -O2 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror \
        -c "$unit.cpp" -o ".build/$unit-strict.o"
done
echo '=== strict conversion compile passed ==='
for mode in debug optimized sanitized; do
    case "$mode" in
        debug) flags='-O0 -g';;
        optimized) flags='-O2 -DNDEBUG';;
        sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;
    esac
    "$cxx" -I../sfc-core -I../sfc-prepared-input -I../sfc-growth-input -I../sfc-mech-input -std=c++17 -Wall -Wextra -Wpedantic -Werror $flags $sources test_sfc_snapshot_preflight.cpp -o ".build/test-$mode"
    echo "=== $mode ==="
    ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ".build/test-$mode"
done

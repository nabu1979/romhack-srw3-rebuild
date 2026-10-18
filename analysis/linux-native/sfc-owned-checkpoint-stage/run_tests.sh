#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 verify_sources.py
mkdir -p .build
cc=${CC:-cc}
for mode in debug optimized sanitized; do
    case "$mode" in
        debug) flags='-O0 -g';;
        optimized) flags='-O2 -DNDEBUG';;
        sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;
    esac
    "$cc" -std=c11 -Wall -Wextra -Wpedantic -Werror $flags \
        -I../../psxrecomp/runtime/include test_mdec_checkpoint_stage.c -o ".build/mdec-$mode"
    echo "=== MDEC $mode ==="
    ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ".build/mdec-$mode"
done

cxx=${CXX:-c++}
sources="native_owner_stage.cpp ../sfc-save-codec/sfc_save_codec.cpp ../sfc-exchange-state/sfc_exchange_state.cpp ../sfc-owned-lethal-trial/trial_model.cpp ../sfc-lethal-contract/sfc_lethal_contract.cpp ../sfc-owned-packet/sfc_owned_packet.cpp ../sfc-rng-wire/sfc_rng_wire.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp ../sfc-fixed-exchange/fixed_exchange.cpp ../sfc-growth-input/sfc_growth_input.cpp ../sfc-mech-input/sfc_mech_input.cpp ../sfc-prepared-input/sfc_prepared_input.cpp ../sfc-core/sfc_core.cpp"
for mode in debug optimized sanitized; do
    case "$mode" in
        debug) flags='-O0 -g';;
        optimized) flags='-O2 -DNDEBUG';;
        sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;
    esac
    "$cxx" -std=c++17 -Wall -Wextra -Wpedantic -Werror $flags \
        -I../sfc-core -I../sfc-prepared-input -I../sfc-growth-input -I../sfc-mech-input \
        $sources test_native_owner_stage.cpp -o ".build/owner-$mode"
    echo "=== native owner $mode ==="
    ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ".build/owner-$mode"
done

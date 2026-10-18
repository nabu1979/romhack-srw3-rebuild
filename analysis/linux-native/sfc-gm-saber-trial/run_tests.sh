#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
cxx=${CXX:-c++}
sources="saber_source.cpp trial_model.cpp cleanup_guard.cpp runtime_owner.cpp saber_packet_contract.cpp ../sfc-owned-packet/sfc_owned_packet.cpp ../sfc-rng-wire/sfc_rng_wire.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp ../sfc-fixed-exchange/fixed_exchange.cpp ../sfc-growth-input/sfc_growth_input.cpp ../sfc-mech-input/sfc_mech_input.cpp ../sfc-prepared-input/sfc_prepared_input.cpp ../sfc-core/sfc_core.cpp"
includes="-I../../psxrecomp/runtime/include -I../sfc-core -I../sfc-prepared-input -I../sfc-growth-input -I../sfc-mech-input"
for opt in 0 2; do
    for test in saber_packet_contract saber_source trial_model cleanup_guard runtime_owner runtime_bridge; do
        "$cxx" -std=c++17 -O"$opt" -Wall -Wextra -Werror -pedantic $includes $sources "test_$test.cpp" -o ".build/$test-O$opt"
        ".build/$test-O$opt"
    done
done
if [ "${SANITIZE:-0}" = 1 ]; then
    for test in saber_packet_contract saber_source trial_model cleanup_guard runtime_owner runtime_bridge; do
        "$cxx" -std=c++17 -O1 -g -Wall -Wextra -Werror -pedantic \
            -fsanitize=address,undefined -fno-omit-frame-pointer $includes $sources "test_$test.cpp" -o ".build/$test-sanitize"
        ".build/$test-sanitize"
    done
fi
python3 test_prepare_saber_source.py

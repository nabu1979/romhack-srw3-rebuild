#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
python3 verify_components.py
common='-std=c++17 -Wall -Wextra -Wpedantic -Werror -I../sfc-core -I../sfc-prepared-input -I../sfc-growth-input -I../sfc-mech-input'
sources='saber_endpoint.cpp ../sfc-profile-gm-saber-adapter/saber_session_adapter.cpp ../sfc-profile-session-v2/profile_session.cpp ../sfc-gm-saber-trial/runtime_owner.cpp ../sfc-gm-saber-trial/trial_model.cpp ../sfc-gm-saber-trial/cleanup_guard.cpp ../sfc-gm-saber-trial/saber_packet_contract.cpp ../sfc-owned-packet/sfc_owned_packet.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp ../sfc-fixed-exchange/fixed_exchange.cpp ../sfc-growth-input/sfc_growth_input.cpp ../sfc-mech-input/sfc_mech_input.cpp ../sfc-prepared-input/sfc_prepared_input.cpp ../sfc-core/sfc_core.cpp'
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';; optimized) flags='-O2 -DNDEBUG';; sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';; esac
 ${CXX:-g++} $common $flags -DSRW_SABER_ENDPOINT_STUB_TEST $sources test_endpoint_stub.cpp -o .build/endpoint-stub-$mode
 echo "=== saber neutral synthetic stub $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/endpoint-stub-$mode
 ${CXX:-g++} $common $flags $sources ../sfc-gm-saber-trial/saber_source.cpp test_source_rejection.cpp -o .build/source-rejection-$mode
 echo "=== saber neutral frozen verifier rejection $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/source-rejection-$mode
done
python3 verify_components.py

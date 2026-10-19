#!/bin/sh
# Private authored regression; no new license grant.
set -eu
cd "$(dirname "$0")"
python3 -B derive_owner.py
out=$(mktemp -d /tmp/srw-ordinary-saber-owner.XXXXXX)
trap 'rm -rf "$out"' EXIT HUP INT TERM
rom=$(realpath "${1:-../../private/sfc-source/srw3-original.sfc}")
boot=$(realpath "${2:-../../private/project/disc/SLPS_025.30}")
common='-std=c++17 -Wall -Wextra -Wpedantic -Werror -I../sfc-core -I../sfc-prepared-input -I../sfc-growth-input -I../sfc-mech-input'
sources='saber_endpoint.cpp saber_session_adapter.cpp runtime_owner.cpp trial_model.cpp cleanup_guard.cpp ../sfc-ordinary-saber-producer-receipt-v2/producer_receipt.cpp ../sfc-profile-boot-posix/boot_runtime.cpp ../sfc-profile-session-production/profile_session.cpp ../sfc-card-rng-lifecycle/card_rng_lifecycle.cpp ../sfc-seed-contract/reset_seed.cpp ../sfc-gm-saber-trial/saber_source.cpp ../sfc-gm-saber-trial/saber_packet_contract.cpp ../sfc-owned-packet/sfc_owned_packet.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp ../sfc-fixed-exchange/fixed_exchange.cpp ../sfc-growth-input/sfc_growth_input.cpp ../sfc-mech-input/sfc_mech_input.cpp ../sfc-prepared-input/sfc_prepared_input.cpp ../sfc-core/sfc_core.cpp'
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';;optimized) flags='-O2 -DNDEBUG';;sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;esac
 ${CXX:-c++} $common $flags $sources test_owner.cpp -o "$out/test-$mode"
 echo "=== ordinary owned saber $mode ==="
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 python3 -B ../sfc-ordinary-saber-producer-receipt-v2/test_source.py --feed "$out/test-$mode" "$rom" "$boot"
done
python3 -B derive_owner.py

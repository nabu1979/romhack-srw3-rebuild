#!/bin/sh
# Pure authored design test only; no game/runtime/ROM input.
set -eu
cd "$(dirname "$0")"
mkdir -p .build
${CXX:-c++} -std=c++17 -O2 -Wall -Wextra -Werror test_contract.cpp \
 ../sfc-owned-packet/sfc_owned_packet.cpp \
 ../sfc-resolution-kernel/sfc_resolution_kernel.cpp \
 ../sfc-core/sfc_core.cpp -o .build/test-contract
.build/test-contract

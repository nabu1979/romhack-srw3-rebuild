#!/bin/sh
# Pure authored tests only. No ROM, generated game source or runtime inputs.
set -eu
cd "$(dirname "$0")"
mkdir -p .build
cxx=${CXX:-c++}
sources="sfc_lethal_contract.cpp test_sfc_lethal_contract.cpp ../sfc-owned-packet/sfc_owned_packet.cpp ../sfc-resolution-kernel/sfc_resolution_kernel.cpp ../sfc-core/sfc_core.cpp"
for optimization in 0 2; do
    "$cxx" -std=c++17 -O"$optimization" -Wall -Wextra -Werror -pedantic $sources -o ".build/test-O$optimization"
    ".build/test-O$optimization"
done
if [ "${SANITIZE:-0}" = 1 ]; then
    "$cxx" -std=c++17 -O1 -g -Wall -Wextra -Werror -pedantic \
        -fsanitize=address,undefined -fno-omit-frame-pointer $sources -o .build/test-sanitize
    .build/test-sanitize
fi

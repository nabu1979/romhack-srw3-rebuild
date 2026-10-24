#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source private/arm64-v4-tooling/env-current.sh
out=private/arm64-v17-focused-tests
[[ ! -e "$out" ]] || exit 2
mkdir -p "$out"
CXX="$ARM_ROOT/toolchain/usr/bin/aarch64-linux-gnu-g++-10"
TC="$ARM_ROOT/toolchain"; T="$ARM_ROOT/target"
flags=(--sysroot="$T" -B"$T/usr/lib/aarch64-linux-gnu/" -nostdinc++ -isystem "$TC/usr/aarch64-linux-gnu/include/c++/10" -isystem "$TC/usr/aarch64-linux-gnu/include/c++/10/aarch64-linux-gnu" -isystem "$TC/usr/aarch64-linux-gnu/include/c++/10/backward" -nostdinc -isystem "$TC/usr/lib/gcc-cross/aarch64-linux-gnu/10/include" -isystem "$T/usr/include/aarch64-linux-gnu" -isystem "$T/usr/include"  -L"$T/usr/lib/aarch64-linux-gnu" -L"$T/lib/aarch64-linux-gnu" -Wl,-rpath-link,"$T/usr/lib/aarch64-linux-gnu" -Wl,-rpath-link,"$T/lib/aarch64-linux-gnu")
d=analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint
p=$d/primary-lethal-impact-v17
b=$d/generic-continuation-v15
incs=(-I"$p" -I"$b" -I"$d/numeric-zero-v14" -I"$d/ordinary-pair-v10" -I"$d/lethal-defense-v8" -I"$d/b9-continuation-v5" -I"$d" -Ipublic/ps1-map-presentation-v1 -Ianalysis/linux-native/ps1-native-input-v2 -Ipublic/ps1-native-route-recipe-v1 -Iprivate/psxrecomp-software/runtime/include)
"$CXX" "${flags[@]}" -std=c++17 -O2 -Wall -Wextra -Werror "${incs[@]}" "$p/test_primary_lethal.cpp" -o "$out/context"
"$CXX" "${flags[@]}" -std=c++17 -O2 -Wall -Wextra -Werror -ffunction-sections -fdata-sections -Wl,--gc-sections "${incs[@]}" "$b/native_binding.cpp" "$b/native_source.cpp" "$b/test_generic_continuation.cpp" analysis/linux-native/ps1-native-input-v2/native_input.cpp "$d/ordinary-pair-v10/no_animation.cpp" -o "$out/binding"
for n in context binding; do readelf -h "$out/$n" | grep 'Machine:.*AArch64'; done
"$ARM_ROOT/qemu/usr/bin/qemu-aarch64" -U LD_LIBRARY_PATH -L "$T" "$out/context" private/positive-pair-v9-calculated-ram.bin | tee "$out/context.log"
"$ARM_ROOT/qemu/usr/bin/qemu-aarch64" -U LD_LIBRARY_PATH -L "$T" "$out/binding" private/recovered-v8-input/source-ram.bin | tee "$out/binding.log"
sha256sum "$out/context" "$out/binding" > "$out/binaries.sha256"

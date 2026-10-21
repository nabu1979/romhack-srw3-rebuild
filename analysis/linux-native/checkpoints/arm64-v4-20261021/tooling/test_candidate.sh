#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source private/arm64-v4-tooling/env.sh
p=private/hp-pair-candidate/b9-continuation-v4
out=private/arm64-v4-tooling/candidate-tests
mkdir -p "$out"
CXX="$ARM_ROOT/toolchain/usr/bin/aarch64-linux-gnu-g++-10"
TC="$ARM_ROOT/toolchain";T="$ARM_ROOT/target"
flags=(--sysroot="$T" -B"$T/usr/lib/aarch64-linux-gnu/" -nostdinc++ -isystem "$TC/usr/aarch64-linux-gnu/include/c++/10" -isystem "$TC/usr/aarch64-linux-gnu/include/c++/10/aarch64-linux-gnu" -isystem "$TC/usr/aarch64-linux-gnu/include/c++/10/backward" -nostdinc -isystem "$TC/usr/lib/gcc-cross/aarch64-linux-gnu/10/include" -isystem "$T/usr/include/aarch64-linux-gnu" -isystem "$T/usr/include"  -L"$T/usr/lib/aarch64-linux-gnu" -L"$T/lib/aarch64-linux-gnu" -Wl,-rpath-link,"$T/usr/lib/aarch64-linux-gnu" -Wl,-rpath-link,"$T/lib/aarch64-linux-gnu")
"$CXX" "${flags[@]}" -std=c++17 -O2 -Wall -Wextra -Werror -pedantic -I$p -Iprivate/hp-pair-candidate -Ipublic/ps1-map-presentation-v1 -Ipublic/ps1-native-input-v2 -Ipublic/ps1-native-no-animation-v1 -Ipublic/ps1-native-route-recipe-v1 -Iprivate/psxrecomp-software/runtime/include $p/{native_binding,native_bridge,test_binding}.cpp $p/native_source.cpp private/hp-pair-candidate/presentation.cpp public/ps1-native-input-v2/native_input.cpp $p/no_animation.cpp -o "$out/binding-o2"
"$ARM_ROOT/qemu/usr/bin/qemu-aarch64" -U LD_LIBRARY_PATH -L "$T" "$out/binding-o2" private/project/disc/SLPS_025.30 "$p/source-ram.bin"
"$CXX" "${flags[@]}" -std=c++17 -O2 -Wall -Wextra -Werror "$p/no_animation.cpp" "$p/test_no_animation.cpp" -o "$out/machine-o2"
"$ARM_ROOT/qemu/usr/bin/qemu-aarch64" -U LD_LIBRARY_PATH -L "$T" "$out/machine-o2"
readelf -h "$out/binding-o2" | grep -E 'Class:|Machine:'
sha256sum "$out/binding-o2" "$out/machine-o2"

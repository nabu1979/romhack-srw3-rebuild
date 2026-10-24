#!/bin/bash
set -euo pipefail
cd "${SRW_ROOT:?verified workspace root}"
source private/arm64-v4-tooling/env-current.sh
out=${1:?fresh private result directory}
[[ "$out" == private/* && "$out" != *..* ]] || exit 2
[[ ! -e "$out" ]] || exit 2
mkdir -p "$out"
CXX="$ARM_ROOT/toolchain/usr/bin/aarch64-linux-gnu-gcc-10"
TC="$ARM_ROOT/toolchain"; T="$ARM_ROOT/target"
flags=(--sysroot="$T" -B"$T/usr/lib/aarch64-linux-gnu/" -nostdinc -isystem "$TC/usr/lib/gcc-cross/aarch64-linux-gnu/10/include" -isystem "$T/usr/include/aarch64-linux-gnu" -isystem "$T/usr/include"  -L"$T/usr/lib/aarch64-linux-gnu" -L"$T/lib/aarch64-linux-gnu" -Wl,-rpath-link,"$T/usr/lib/aarch64-linux-gnu" -Wl,-rpath-link,"$T/lib/aarch64-linux-gnu")
p=public/android-baseline/native
"$CXX" "${flags[@]}" -x c -std=c11 -O2 -Wall -Wextra -Werror -DSRW_FIBER_LINUX_TEST=1 -Iprivate/psxrecomp-software/runtime/include "$p/android_fiber.c" "$p/test_android_fiber.c" -x none "$p/android_fiber_arm64.S" "$p/test_android_fiber_arm64.S" -pthread -o "$out/test"
"$ARM_ROOT/qemu/usr/bin/qemu-aarch64" -U LD_LIBRARY_PATH -L "$T" "$out/test" | tee "$out/result.log"

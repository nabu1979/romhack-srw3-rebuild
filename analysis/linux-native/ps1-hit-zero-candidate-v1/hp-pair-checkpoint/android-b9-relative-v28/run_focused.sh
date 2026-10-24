#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
d=$(dirname -- "$here")
linux=$(cd -- "$d/../.." && pwd)
out=${1:?fresh output directory required}
pins=${2:?private 2MiB source RAM for existing code-pin validation required}
[[ ! -e "$out" ]] || exit 2
mkdir -p -- "$out"
incs=(-I"$here" -I"$d/android-rearm-fix-v26" -I"$d/lethal-defense-v8" -I"$d" -I"$linux/ps1-native-route-recipe-v1")
flags=(-std=c++17 -O2 -Wall -Wextra -Werror -ffunction-sections -fdata-sections -Wl,--gc-sections)
"${CXX:-c++}" "${flags[@]}" "${incs[@]}" "$here/native_binding.cpp" "$here/test_relative_continuation.cpp" "$d/android-rearm-fix-v26/native_input.cpp" "$here/no_animation.cpp" -o "$out/binding"
"$out/binding" "$pins" > "$out/binding.log" 2>&1
"${CXX:-c++}" "${flags[@]}" "${incs[@]}" "$here/test_relative_machine.cpp" "$here/no_animation.cpp" -o "$out/machine"
"$out/machine" > "$out/machine.log" 2>&1
cat "$out/binding.log" "$out/machine.log"

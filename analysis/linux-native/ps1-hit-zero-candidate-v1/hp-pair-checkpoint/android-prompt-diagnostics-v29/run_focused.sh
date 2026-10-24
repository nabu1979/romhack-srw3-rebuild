#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
d=$(dirname -- "$here")
linux=$(cd -- "$d/../.." && pwd)
out=${1:?fresh output directory required}
[[ ! -e "$out" ]] || exit 2
mkdir -p -- "$out"
incs=(-I"$here" -I"$d/android-b9-relative-v28" -I"$d/android-rearm-fix-v26" -I"$d/lethal-defense-v8" -I"$d" -I"$linux/ps1-native-route-recipe-v1")
"${CXX:-c++}" -std=c++17 -O2 -Wall -Wextra -Werror -ffunction-sections -fdata-sections -Wl,--gc-sections "${incs[@]}" "$here/native_binding.cpp" "$here/test_prompt_diagnostics.cpp" "$d/android-rearm-fix-v26/native_input.cpp" "$d/android-b9-relative-v28/no_animation.cpp" -o "$out/test"
"$out/test" > "$out/result.log" 2>&1
cat "$out/result.log"

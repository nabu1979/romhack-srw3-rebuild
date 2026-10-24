#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
checkpoint=$(dirname -- "$here")
linux=$(cd -- "$checkpoint/../.." && pwd)
out=${1:?Usage: run_focused.sh NEW_OUTPUT_DIRECTORY}
if [[ -e "$out" ]]; then echo 'Refusing existing output directory' >&2; exit 2; fi
mkdir -p -- "$out"
# Repository copies below are byte-identical to the prepared snapshot dependencies
# used in the original focused run; no BOOT, RAM, ROM, or input fixture is needed.
"${CXX:-c++}" -std=c++17 -O2 -Wall -Wextra -Werror \
  -I "$here" -I "$checkpoint/android-rearm-fix-v26" \
  -I "$checkpoint/ordinary-pair-v10" -I "$checkpoint/lethal-defense-v8" \
  -I "$checkpoint" -I "$linux/ps1-native-route-recipe-v1" \
  "$here/test_shared_diagnostics.cpp" "$here/native_binding.cpp" \
  "$checkpoint/android-rearm-fix-v26/native_input.cpp" \
  "$checkpoint/ordinary-pair-v10/no_animation.cpp" \
  -o "$out/test"
"$out/test" > "$out/result.log" 2>&1
cat "$out/result.log"

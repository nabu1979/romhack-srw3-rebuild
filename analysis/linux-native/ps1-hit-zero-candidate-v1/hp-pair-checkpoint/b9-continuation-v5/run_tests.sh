#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../../../.."
p=analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/b9-continuation-v5
parent=analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint
out=${1:?Supply a fresh private output directory}
[[ "$out" == private/* && "$out" != *..* && ! -e "$out" ]] || { echo "fresh private output directory required" >&2; exit 2; }
mkdir -p "$out"
for mode in ${MODES:-o2 ubsan asan}; do
 case "$mode" in o2) flags=(-O2);; ubsan) flags=(-O1 -fsanitize=undefined -fno-sanitize-recover=all);; asan) flags=(-O1 -fsanitize=address,undefined -fno-sanitize-recover=all);; esac
 c++ -std=c++17 "${flags[@]}" -Wall -Wextra -Werror -pedantic -I$p -I$parent -Ipublic/ps1-map-presentation-v1 -Ianalysis/linux-native/ps1-native-input-v2 -Ipublic/ps1-native-route-recipe-v1 -Iprivate/psxrecomp-software/runtime/include $p/{native_binding,native_bridge,test_binding,native_source}.cpp $parent/presentation.cpp analysis/linux-native/ps1-native-input-v2/native_input.cpp $p/no_animation.cpp -o "$out/binding-$mode"
 ASAN_OPTIONS=detect_leaks=0 "$out/binding-$mode" private/project/disc/SLPS_025.30 private/recovered-v8-input/source-ram.bin > "$out/binding-$mode.log" 2>&1
 tail -1 "$out/binding-$mode.log"
 c++ -std=c++17 "${flags[@]}" -Wall -Wextra -Werror "$p/no_animation.cpp" "$p/test_no_animation.cpp" -o "$out/machine-$mode"
 ASAN_OPTIONS=detect_leaks=0 "$out/machine-$mode" > "$out/machine-$mode.log" 2>&1
 tail -1 "$out/machine-$mode.log"
done

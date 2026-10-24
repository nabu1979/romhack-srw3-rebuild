#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../../../.."
p=analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/positive-pair-v9
u=analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/lethal-defense-v8
v=analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/b9-continuation-v5
parent=analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint
out=${1:?fresh private output required}
[[ "$out" == private/* && "$out" != *..* && ! -e "$out" ]] || exit 2
mkdir -p "$out"
for mode in ${MODES:-o2 ubsan asan}; do
 case "$mode" in o2) flags=(-O2);; ubsan) flags=(-O1 -fsanitize=undefined -fno-sanitize-recover=all);; asan) flags=(-O1 -fsanitize=address,undefined -fno-sanitize-recover=all);; *) exit 2;; esac
 c++ -std=c++17 "${flags[@]}" -Wall -Wextra -Werror -pedantic -I$p -I$u -I$v -I$parent $p/test_positive_pair_context.cpp -o "$out/context-$mode"
 ASAN_OPTIONS=detect_leaks=0 "$out/context-$mode" private/positive-pair-v9-calculated-ram.bin > "$out/context-$mode.log" 2>&1
 tail -1 "$out/context-$mode.log"
 c++ -std=c++17 "${flags[@]}" -Wall -Wextra -Werror -pedantic -I$p -I$u -I$v -I$parent -Ipublic/ps1-map-presentation-v1 -Ianalysis/linux-native/ps1-native-input-v2 -Ipublic/ps1-native-route-recipe-v1 -Iprivate/psxrecomp-software/runtime/include $u/native_binding.cpp $p/native_bridge.cpp $u/test_binding.cpp $u/native_source.cpp $parent/presentation.cpp analysis/linux-native/ps1-native-input-v2/native_input.cpp $v/no_animation.cpp -o "$out/binding-$mode"
 ASAN_OPTIONS=detect_leaks=0 "$out/binding-$mode" private/project/disc/SLPS_025.30 private/recovered-v8-input/source-ram.bin > "$out/binding-$mode.log" 2>&1
 tail -1 "$out/binding-$mode.log"
 c++ -std=c++17 "${flags[@]}" -Wall -Wextra -Werror "$v/no_animation.cpp" "$v/test_no_animation.cpp" -o "$out/machine-$mode"
 ASAN_OPTIONS=detect_leaks=0 "$out/machine-$mode" > "$out/machine-$mode.log" 2>&1
 tail -1 "$out/machine-$mode.log"
done

python "$p/test_bridge_order.py"

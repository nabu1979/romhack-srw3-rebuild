#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../../../.."
p=analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint
v=$p/ordinary-pair-v10
out=${1:?fresh private output required}
[[ "$out" == private/* && "$out" != *..* && ! -e "$out" ]] || exit 2
mkdir -p "$out"
inc=(-I$v -I$p/lethal-defense-v8 -I$p -Ipublic/ps1-map-presentation-v1 -Ianalysis/linux-native/ps1-native-input-v2 -Ipublic/ps1-native-route-recipe-v1 -Iprivate/psxrecomp-software/runtime/include)
c++ -std=c++17 -O2 -Wall -Wextra -Werror "${inc[@]}" "$v/test_ordinary_pair.cpp" -o "$out/context"
"$out/context" private/positive-pair-v9-calculated-ram.bin
c++ -std=c++17 -O2 -Wall -Wextra -Werror "${inc[@]}" "$v/native_binding.cpp" "$v/native_bridge.cpp" "$v/native_source.cpp" "$v/no_animation.cpp" "$p/presentation.cpp" analysis/linux-native/ps1-native-input-v2/native_input.cpp "$v/test_published_calculation.cpp" -o "$out/receipt"
"$out/receipt"
python "$v/test_bridge_owner.py"

#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../../../.."
p=analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint
v=$p/numeric-outcome-v13
out=${1:?fresh private output required}
[[ "$out" == private/* && "$out" != *..* && ! -e "$out" ]] || exit 2
mkdir -p "$out"
c++ -std=c++17 -O2 -Wall -Wextra -Werror -I$v -I$p/ordinary-pair-v10 -I$p/lethal-defense-v8 -I$p -Ipublic/ps1-map-presentation-v1 -Ianalysis/linux-native/ps1-native-input-v2 -Ipublic/ps1-native-route-recipe-v1 -Iprivate/psxrecomp-software/runtime/include "$v/test_numeric_outcome.cpp" -o "$out/context"
"$out/context" private/positive-pair-v9-calculated-ram.bin
c++ -std=c++17 -O2 -Wall -Wextra -Werror -I$v -I$p/ordinary-pair-v10 -I$p -Ipublic/ps1-map-presentation-v1 "$v/test_display_mask.cpp" "$v/presentation.cpp" -o "$out/display"
"$out/display" private/recovered-v8-input/source-ram.bin
python "$v/test_bridge_mask.py"

#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../../../.."
d=analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint
p=$d/generic-continuation-v15
out=${1:?fresh private output required}
[[ "$out" == private/* && "$out" != *..* && ! -e "$out" ]] || exit 2
mkdir -p "$out"
incs=(-I"$p" -I"$d/ordinary-pair-v10" -I"$d/lethal-defense-v8" -I"$d/b9-continuation-v5" -I"$d" -Ipublic/ps1-map-presentation-v1 -Ianalysis/linux-native/ps1-native-input-v2 -Ipublic/ps1-native-route-recipe-v1 -Iprivate/psxrecomp-software/runtime/include)
# Reuse the historical Fixture only. Discard its unused full-suite entry and bridge dependencies.
c++ -std=c++17 -O2 -Wall -Wextra -Werror -ffunction-sections -fdata-sections -Wl,--gc-sections "${incs[@]}" "$p/native_binding.cpp" "$p/native_source.cpp" "$p/test_generic_continuation.cpp" analysis/linux-native/ps1-native-input-v2/native_input.cpp "$d/ordinary-pair-v10/no_animation.cpp" -o "$out/binding"
"$out/binding" private/recovered-v8-input/source-ram.bin | tee "$out/binding.log"
c++ -std=c++17 -O2 -Wall -Wextra -Werror "${incs[@]}" "$p/test_numeric_lethal.cpp" -o "$out/numeric"
"$out/numeric" private/positive-pair-v9-calculated-ram.bin | tee "$out/numeric.log"

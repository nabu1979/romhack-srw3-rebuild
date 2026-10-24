#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../../../.."
d=analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint
p=$d/numeric-recipient-v20
out=${1:?fresh private output required}
[[ "$out" == private/* && "$out" != *..* && ! -e "$out" ]] || exit 2
mkdir -p "$out"
incs=(-I"$p" -I"$d/generic-continuation-v15" -I"$d/numeric-zero-v14" -I"$d/ordinary-pair-v10" -I"$d/lethal-defense-v8" -I"$d/b9-continuation-v5" -I"$d" -Ipublic/ps1-map-presentation-v1 -Ianalysis/linux-native/ps1-native-input-v2 -Ipublic/ps1-native-route-recipe-v1 -Iprivate/psxrecomp-software/runtime/include)
c++ -std=c++17 -O2 -Wall -Wextra -Werror "${incs[@]}" "$p/test_recipient.cpp" -o "$out/context"
"$out/context" private/positive-pair-v9-calculated-ram.bin | tee "$out/context.log"
c++ -std=c++17 -O2 -Wall -Wextra -Werror "${incs[@]}" -x c++ - -o "$out/previous_boundary" < "$d/primary-lethal-impact-v17/test_primary_lethal.cpp"
"$out/previous_boundary" private/positive-pair-v9-calculated-ram.bin | tee "$out/previous_boundary.log"
c++ -std=c++17 -O2 -Wall -Wextra -Werror "${incs[@]}" -x c++ - -o "$out/previous_mitigation" < "$d/numeric-mitigation-v19/test_mitigation.cpp"
"$out/previous_mitigation" private/positive-pair-v9-calculated-ram.bin | tee "$out/previous_mitigation.log"

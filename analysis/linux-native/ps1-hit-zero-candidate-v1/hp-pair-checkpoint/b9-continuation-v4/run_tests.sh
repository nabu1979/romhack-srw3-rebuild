#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
p=private/hp-pair-candidate/b9-continuation-v4
for mode in ${MODES:-o2 ubsan asan}; do
 case "$mode" in o2) flags=(-O2);; ubsan) flags=(-O1 -fsanitize=undefined -fno-sanitize-recover=all);; asan) flags=(-O1 -fsanitize=address,undefined -fno-sanitize-recover=all);; esac
 c++ -std=c++17 "${flags[@]}" -Wall -Wextra -Werror -pedantic -I$p -Iprivate/hp-pair-candidate -Ipublic/ps1-map-presentation-v1 -Ipublic/ps1-native-input-v2 -Ipublic/ps1-native-no-animation-v1 -Ipublic/ps1-native-route-recipe-v1 -Iprivate/psxrecomp-software/runtime/include $p/{native_binding,native_bridge,test_binding}.cpp $p/native_source.cpp private/hp-pair-candidate/presentation.cpp public/ps1-native-input-v2/native_input.cpp $p/no_animation.cpp -o $p/test-$mode
 ASAN_OPTIONS=detect_leaks=0 $p/test-$mode private/project/disc/SLPS_025.30 $p/source-ram.bin
 c++ -std=c++17 "${flags[@]}" -Wall -Wextra -Werror "$p/no_animation.cpp" "$p/test_no_animation.cpp" -o "$p/machine-$mode"
 ASAN_OPTIONS=detect_leaks=0 "$p/machine-$mode"
done

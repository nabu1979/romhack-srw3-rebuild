#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
fixture=private/map-presentation-20261020/unit-source-ram.bin
out=private/map-presentation-20261020/unit
mkdir -p "$out"
for mode in o2 ubsan asan; do
 case "$mode" in
 o2) flags=(-O2);;
 ubsan) flags=(-O1 -fsanitize=undefined -fno-sanitize-recover=all);;
 asan) flags=(-O1 -fsanitize=address,undefined -fno-sanitize-recover=all);;
 esac
 c++ -std=c++17 -Wall -Wextra -Werror "${flags[@]}" public/ps1-map-presentation-v1/{presentation,test_presentation}.cpp -o "$out/$mode"
 ASAN_OPTIONS=detect_leaks=0 "$out/$mode" "$fixture"
 c++ -std=c++17 -Wall -Wextra -Werror "${flags[@]}" public/ps1-map-presentation-v1/test_metadata.cpp -o "$out/metadata-$mode"
 ASAN_OPTIONS=detect_leaks=0 "$out/metadata-$mode" "$out/metadata-ram.bin" "$out/metadata-cache.bin" "$out/metadata-pixels.bin"
done
c++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic \
 -Ipublic/ps1-map-presentation-v1 -Ipublic/ps1-native-input-v2 \
 -Ipublic/ps1-native-no-animation-v1 -Ipublic/ps1-native-route-recipe-v1 \
 -Iprivate/psxrecomp-software/runtime/include \
 public/ps1-map-presentation-v1/{native_binding,native_source,native_bridge,presentation,test_binding}.cpp \
 public/ps1-native-input-v2/native_input.cpp public/ps1-native-no-animation-v1/no_animation.cpp \
 -o "$out/binding"
"$out/binding" private/project/disc/SLPS_025.30

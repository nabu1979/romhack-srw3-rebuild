#!/usr/bin/env bash
# Pure authored host state-machine tests: no BOOT/RAM/game fixture required.
set -euo pipefail
cd "$(dirname "$0")"
label=${1:-current}
if [[ ! "$label" =~ ^[A-Za-z0-9_-]+$ ]]; then echo 'unsafe evidence label' >&2; exit 2; fi
out="machine-regression-$label"
if [[ -e "$out" ]]; then
 echo "Refusing to overwrite existing evidence: $out" >&2
 exit 2
fi
# label selects an evidence directory, NOT a different source revision.
# To reproduce a historical baseline, first restore its exact pinned sources.
mkdir "$out"
for mode in o2 ubsan asan; do
 case "$mode" in o2) flags=(-O2);; ubsan) flags=(-O1 -fsanitize=undefined -fno-sanitize-recover=all);; asan) flags=(-O1 -fsanitize=address,undefined -fno-sanitize-recover=all);; esac
 c++ -std=c++17 "${flags[@]}" -Wall -Wextra -Werror -pedantic no_animation.cpp test_no_animation.cpp -o "$out/test-$mode"
 ASAN_OPTIONS=detect_leaks=0 "$out/test-$mode" > "$out/$mode.log" 2>&1
 cat "$out/$mode.log"
done
sha256sum no_animation.cpp no_animation.h test_no_animation.cpp > "$out/source-sha256.txt"

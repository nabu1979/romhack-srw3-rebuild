#!/bin/bash
set -euo pipefail
C="$(cd "$(dirname "$0")" && pwd)"
R="$(cd "$C/../.." && pwd)"
source "$R/dependencies/env.sh"
F="$R/private/map-presentation-20261020/unit"
for mode in o2 ubsan asan; do
 case "$mode" in o2) flags=(-O2);; ubsan) flags=(-O1 -fsanitize=undefined -fno-sanitize-recover=all);; asan) flags=(-O1 -fsanitize=address,undefined -fno-sanitize-recover=all);; esac
 for name in task_pool_lease profile_admission pair_source_context sound_path_proof hit_sound_gate combined_metadata hit_metadata; do
  c++ -std=c++17 -Wall -Wextra -Werror "${flags[@]}" "$C/test_$name.cpp" -o "$C/$name-$mode"
  case "$name" in
   pair_source_context|sound_path_proof) args=("$C/original-zero-precommit-ram.bin");;
   combined_metadata) args=("$F/metadata-ram.bin" "$F/metadata-cache.bin" "$F/metadata-pixels.bin" "$C/hit-pixels.bin");;
   hit_metadata) args=("$F/metadata-ram.bin" "$F/metadata-cache.bin" "$C/hit-pixels.bin");;
   *) args=();;
  esac
  ASAN_OPTIONS=detect_leaks=0 "$C/$name-$mode" "${args[@]}"
 done
 c++ -std=c++17 -Wall -Wextra -Werror "${flags[@]}" "$C/presentation.cpp" "$C/test_presentation.cpp" -o "$C/display-final-$mode"
 ASAN_OPTIONS=detect_leaks=0 "$C/display-final-$mode" "$R/private/map-presentation-20261020/unit-source-ram.bin"
done

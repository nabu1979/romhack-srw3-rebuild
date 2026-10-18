#!/bin/sh
set -eu
cd "$(dirname "$0")"
python test_prepare.py
python -O test_prepare.py
python extract_recurrence.py
for mode in o0 o2 ndebug ubsan asan;do
 case "$mode" in
  o0) flags='-O0';;o2) flags='-O2';;ndebug) flags='-O2 -DNDEBUG';;
  ubsan) flags='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all';;
  asan) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -no-pie';;
 esac
 ${CXX:-g++} -std=c++17 $flags -DPSX_ENABLE_BLOCK_CYCLES -I.build/runtime/src -I.build/runtime/include -I../../private/psxrecomp-visual-wait-v3/runtime/include -I../../private/psxrecomp-visual-wait-v3/runtime/src test_runtime.cpp ../visual-skip-cd-wait-v1/cd_wait_plan.cpp -o .build/runtime-$mode
 env ASAN_OPTIONS=detect_leaks=0 .build/runtime-$mode
 ${CC:-gcc} -std=c11 $flags -Wall -Wextra -Werror test_debug_observer_guard.c -o .build/debug-$mode
 env ASAN_OPTIONS=detect_leaks=0 .build/debug-$mode
 ${CC:-gcc} -std=c11 $flags -Wall -Wextra -Werror -DPSX_NO_DEBUG_TOOLS test_debug_observer_guard.c -o .build/debug-nodebug-$mode
 env ASAN_OPTIONS=detect_leaks=0 .build/debug-nodebug-$mode
 # Original generated C intentionally uses signed high-half shifts. Do not
 # rewrite it; exclude only shift-UB instrumentation on this original-code test.
 ${CC:-gcc} -std=c11 $flags -fno-sanitize=shift -DPSX_ENABLE_BLOCK_CYCLES -I.build -I../../private/psxrecomp-visual-wait-v3/runtime/include test_recurrence.c -o .build/recurrence-$mode
 env ASAN_OPTIONS=detect_leaks=0 .build/recurrence-$mode
 printf 'PASS %s\n' "$mode"
done

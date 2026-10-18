#!/bin/sh
set -eu
cd "$(dirname "$0")"
python test_prepare.py
python -O test_prepare.py
for mode in o0 o2 ndebug ubsan asan;do
 case "$mode" in
 o0) flags='-O0';;o2) flags='-O2';;ndebug) flags='-O2 -DNDEBUG';;
 ubsan) flags='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all';;
 asan) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -no-pie';;
 esac
 for which in old new;do
  opt=0;if [ "$which" = new ];then opt=1;fi
  ${CXX:-g++} -std=c++17 -Wall -Wextra -Werror -Wpedantic $flags -DSRW_TEST_OPTIMIZED=$opt -DPSX_ENABLE_BLOCK_CYCLES -I.build/$which -I../visual-skip-runtime-v4 -I../../private/psxrecomp-bullseye/runtime/include .build/$which/wait_plan.cpp .build/$which/test_wait_runtime.cpp -o .build/$which/runtime-$mode
  printf '%s %s: ' "$which" "$mode"
  env -u PSX_SRW_VISUAL_SCOPE_AUDIT ASAN_OPTIONS=detect_leaks=0 .build/$which/runtime-$mode
 done
done
for which in old new;do
 env PSX_SRW_VISUAL_SCOPE_AUDIT=1 .build/$which/runtime-o2 >.build/$which/audit.out 2>.build/$which/audit.log
done
cmp .build/old/audit.log .build/new/audit.log
printf 'PASS exact old/new fixed decision summaries and applications\n'

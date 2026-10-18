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
 ${CXX:-g++} -std=c++17 -Wall -Wextra -Werror -Wpedantic $flags cd_wait_plan.cpp test_plan.cpp -o .build/plan-$mode
 env ASAN_OPTIONS=detect_leaks=0 .build/plan-$mode
 ${CC:-gcc} -std=c11 -D_POSIX_C_SOURCE=200809L $flags -ffunction-sections -fdata-sections -DPSX_ENABLE_BLOCK_CYCLES -I. -I.build -I../../private/psxrecomp-visual-wait-v3/runtime/include test_api.c -Wl,--gc-sections -o .build/api-$mode
 env PSX_POLLHACK_VBLANK=0 ASAN_OPTIONS=detect_leaks=0 .build/api-$mode
 env PSX_POLLHACK_VBLANK=1 ASAN_OPTIONS=detect_leaks=0 .build/api-$mode
 ${CC:-gcc} -std=c11 -D_POSIX_C_SOURCE=200809L $flags -ffunction-sections -fdata-sections -DPSX_ENABLE_BLOCK_CYCLES -I. -I.build -I../../private/psxrecomp-visual-wait-v3/runtime/include -I../../private/psxrecomp-visual-wait-v3/runtime/src test_cd_guard.c -Wl,--gc-sections -o .build/cd-$mode
 env ASAN_OPTIONS=detect_leaks=0 .build/cd-$mode
 ${CC:-gcc} -std=c11 -D_POSIX_C_SOURCE=200809L $flags -ffunction-sections -fdata-sections -DPSX_ENABLE_BLOCK_CYCLES -I. -I.build -I../../private/psxrecomp-visual-wait-v3/runtime/include -I../../private/psxrecomp-visual-wait-v3/runtime/src test_sio_guard.c -Wl,--gc-sections -o .build/sio-$mode
 env ASAN_OPTIONS=detect_leaks=0 .build/sio-$mode
 printf 'PASS %s\n' "$mode"
done

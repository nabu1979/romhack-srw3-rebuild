#!/bin/sh
set -eu
cd "$(dirname "$0")"
python test_prepare.py
python -O test_prepare.py
for flags in '-O0' '-O2' '-O2 -DNDEBUG' '-O1 -fsanitize=undefined -fno-sanitize-recover=all' '-O1 -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie';do
 gcc -std=c11 -D_POSIX_C_SOURCE=200809L $flags -ffunction-sections -fdata-sections -DPSX_ENABLE_BLOCK_CYCLES -I.build -I../visual-skip-cd-wait-v1 -I../visual-skip-cd-wait-v1/.build -I../../private/psxrecomp-visual-wait-v3/runtime/include .build/test_api.c -Wl,--gc-sections -o .build/api
 env PSX_POLLHACK_VBLANK=0 ASAN_OPTIONS=detect_leaks=0 .build/api
done

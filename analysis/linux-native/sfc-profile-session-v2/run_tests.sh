#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 verify_frozen_inputs.py
mkdir -p .build
for mode in debug optimized sanitized; do
 case "$mode" in debug) flags='-O0 -g';;optimized) flags='-O2 -DNDEBUG';;sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer';;esac
 for suite in session profiles; do
  # Each executable contains v2 alone. Never link or include v1 alongside v2.
  ${CXX:-g++} -std=c++17 -Wall -Wextra -Wpedantic -Werror $flags profile_session.cpp test_$suite.cpp -o .build/$suite-$mode
  echo "=== $mode $suite ==="
  ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 .build/$suite-$mode
 done
done
python3 verify_frozen_inputs.py

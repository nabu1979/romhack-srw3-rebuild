#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .host-build
python3 -m unittest -v test_tape.py
for mode in debug optimized ndebug ubsan asan; do
  case "$mode" in
    debug) flags='-O0 -g' ;;
    optimized) flags='-O2' ;;
    ndebug) flags='-O2 -DNDEBUG' ;;
    ubsan) flags='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all' ;;
    asan) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -no-pie' ;;
  esac
  ${CXX:-g++} -std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror \
    -fno-exceptions -fno-rtti $flags script_owner.cpp test_script_owner.cpp -o ".host-build/test-$mode"
  printf '%s: ' "$mode"
  ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ".host-build/test-$mode"
done

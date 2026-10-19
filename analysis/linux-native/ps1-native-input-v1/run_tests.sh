#!/bin/sh
set -eu
cd "$(dirname "$0")"
CXX=${CXX:-c++}
mkdir -p .host-tests
for mode in o0 o2 ndebug ubsan asan; do
    case "$mode" in
        o0) flags='-O0' ;;
        o2) flags='-O2' ;;
        ndebug) flags='-O2 -DNDEBUG' ;;
        ubsan) flags='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all' ;;
        asan) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all' ;;
    esac
    "$CXX" -std=c++17 -Wall -Wextra -Werror -pedantic $flags native_input.cpp test_native_input.cpp -o ".host-tests/$mode"
    # The executor uses ptrace; LeakSanitizer cannot run here. Address and UB
    # instrumentation stay enabled. This module has no dynamic allocation.
    ASAN_OPTIONS=detect_leaks=0 ".host-tests/$mode"
done

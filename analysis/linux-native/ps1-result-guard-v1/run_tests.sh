#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python test_sources.py
python -O test_sources.py
mkdir -p .host-tests
for mode in o0 o2 ndebug ubsan asan; do
    case "$mode" in
        o0) flags='-O0' ;;
        o2) flags='-O2' ;;
        ndebug) flags='-O2 -DNDEBUG' ;;
        ubsan) flags='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all' ;;
        asan) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -no-pie' ;;
    esac
    # Only this synthetic host fixture and the new pure module are compiled.
    ${CXX:-g++} -std=c++17 -Wall -Wextra -Werror -Wpedantic $flags \
        result_guard.cpp test_result_guard.cpp -o ".host-tests/$mode"
    printf '%s: ' "$mode"
    ASAN_OPTIONS=detect_leaks=0 ".host-tests/$mode"
done

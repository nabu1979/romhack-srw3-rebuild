#!/bin/sh
# Synthetic host tests only. No original assets, runtime, or guest execution.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cxx=${CXX:-g++}
if ! command -v "$cxx" >/dev/null 2>&1; then
    printf 'builds=0 passed=0 failed=0 unavailable=1\n'
    exit 1
fi
work=$(mktemp -d "${TMPDIR:-/tmp}/srw-voice-tests.XXXXXX")
trap 'rm -rf "$work"' EXIT HUP INT TERM
passed=0
failed=0
builds=0
for mode in debug optimized ndebug sanitizers; do
    builds=$((builds+1))
    case "$mode" in
        debug) flags='-O0 -g' ;;
        optimized) flags='-O2' ;;
        ndebug) flags='-O2 -DNDEBUG' ;;
        sanitizers) flags='-O1 -g -fno-omit-frame-pointer -fsanitize=address,undefined' ;;
    esac
    # LeakSanitizer is unavailable under the execution host's ptrace isolation.
    # AddressSanitizer and UndefinedBehaviorSanitizer checks remain enabled.
    # Intentional splitting of this script's fixed compiler options.
    if "$cxx" -std=c++17 -Wall -Wextra -Werror -pedantic $flags \
        "$here/voice_guard.cpp" "$here/test_voice_guard.cpp" -o "$work/$mode" >"$work/build.log" 2>&1 && \
        ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 "$work/$mode" >"$work/result.log" 2>"$work/run.log"; then
        cat "$work/result.log"
        passed=$((passed+1))
    else
        failed=$((failed+1))
    fi
done
printf 'builds=%s passed=%s failed=%s unavailable=0\n' "$builds" "$passed" "$failed"
[ "$failed" -eq 0 ]

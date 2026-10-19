#!/bin/sh
# Private authored offline test runner; no new license grant.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
out=$(mktemp -d /tmp/srw-move-effects.XXXXXX)
trap 'rm -rf "$out"' EXIT HUP INT TERM
python3 -B "$here/verify_sources.py"
python3 -B "$here/test_machine.py"
python3 -B -O "$here/test_machine.py"
python3 -B "$here/test_effects.py"
python3 -B -O "$here/test_effects.py"
python3 -B "$here/feed_lease.py" > "$out/synthetic-input"
for mode in debug optimized sanitized; do
 case "$mode" in
 debug) flags='-O0 -g';;
 optimized) flags='-O2 -DNDEBUG';;
 sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie -no-pie';;
 esac
 c++ -std=c++17 -Wall -Wextra -Werror $flags "$here/test_lease.cpp" "$here/../sfc-normal-move-lease/move_lease.cpp" -o "$out/$mode"
 ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 "$out/$mode" < "$out/synthetic-input"
done

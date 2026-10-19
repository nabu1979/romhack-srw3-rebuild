#!/bin/sh
set -eu
cd "$(dirname "$0")"
CXX=${CXX:-c++}
mkdir -p build
for mode in o0 o2 ndebug ubsan asan; do
 case "$mode" in
 o0) flags='-O0';; o2) flags='-O2';; ndebug) flags='-O2 -DNDEBUG';;
 ubsan) flags='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all';;
 asan) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all';;
 esac
 "$CXX" -std=c++17 -Wall -Wextra -Werror -pedantic $flags -I. -I../ps1-native-input-v1 -I../ps1-native-no-animation-v1 -I../ps1-native-route-recipe-v1 -I../../private/psxrecomp-software/runtime/include \
 native_binding.cpp native_source.cpp native_bridge.cpp ../ps1-native-input-v1/native_input.cpp ../ps1-native-no-animation-v1/no_animation.cpp test_binding.cpp -o "build/$mode"
 ASAN_OPTIONS=detect_leaks=0 "build/$mode" ../../private/project/disc/SLPS_025.30
done
python3 make_source_pins.py

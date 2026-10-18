#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
python test_prepare_game.py
python -O test_prepare_game.py
printf '#include "game_notifications.h"\nint main(void){return SRW_VISUAL_COMMIT_TAIL==13?0:1;}\n' | \
  ${CC:-gcc} -std=c11 -Wall -Wextra -Werror -Wpedantic -I. -x c -fsyntax-only -
printf '#include "game_notifications.h"\nint main(){return SRW_VISUAL_COMMIT_TAIL==13?0:1;}\n' | \
  ${CXX:-g++} -std=c++17 -Wall -Wextra -Werror -Wpedantic -I. -x c++ -fsyntax-only -
echo 'PASS C11/C++17 notification header syntax'
for mode in o0 o2 ndebug ubsan asan; do
  case "$mode" in
    o0) flags='-O0' ;;
    o2) flags='-O2' ;;
    ndebug) flags='-O2 -DNDEBUG' ;;
    ubsan) flags='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all' ;;
    asan) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -no-pie' ;;
  esac
  for binding in decoder bridge; do
    extra=''
    if [ "$binding" = bridge ]; then extra='-DSRW_TEST_RUNTIME_BRIDGE runtime_bridge.cpp'; fi
    ${CXX:-g++} -std=c++17 -Wall -Wextra -Werror -Wpedantic $flags $extra \
      -I. -I../visual-skip-scope -I../visual-skip-runtime-v4 \
      -I../../private/psxrecomp-bullseye/runtime/include \
      title_decoder.cpp ../visual-skip-scope/visual_skip_scope.cpp test_title_decoder.cpp \
      -o .build/test-$binding-$mode
    echo "$binding $mode"
    ASAN_OPTIONS=detect_leaks=0 .build/test-$binding-$mode
  done
done

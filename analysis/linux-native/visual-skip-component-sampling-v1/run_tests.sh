#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .build
python3 test_prepare.py
for mode in O0 O2 ndebug ubsan asan; do
  case "$mode" in
   O0) flags=(-O0);;
   O2) flags=(-O2);;
   ndebug) flags=(-O2 -DNDEBUG);;
   ubsan) flags=(-O1 -g -fsanitize=undefined -fno-sanitize-recover=all);;
   asan) flags=(-O1 -g -fsanitize=address -fno-omit-frame-pointer);;
  esac
  c++ -std=c++17 -Wall -Wextra -Werror -pedantic "${flags[@]}" sampling_core.cpp test_sampling_core.cpp -o .build/core-$mode
  ASAN_OPTIONS=detect_leaks=0 .build/core-$mode
  echo "core $mode PASS"
done
cc -std=c11 -Wall -Wextra -Werror -c test_header.c -o .build/test_header.o
c++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic -pthread component_sampling.cpp test_adapter.cpp -Wl,--wrap=clock_gettime -o .build/test_adapter
python3 test_adapter.py .build/test_adapter
c++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic bench_clock.cpp -o .build/bench_clock
.build/bench_clock

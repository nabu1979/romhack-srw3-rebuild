#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
root=$(realpath ../..)
prepared="$root/private/visual-component-sampling-v2"
mkdir -p .build
python3 - <<'PY'
import prepare
prepare.verify_v1()
raw=(prepare.OLD/'sampling_core.hpp').read_bytes();new=prepare.patch(raw)
assert new.decode().replace(prepare.AFTER,prepare.BEFORE).encode()==raw
try:prepare.patch(raw+b'\n')
except ValueError:pass
else:raise AssertionError('corrupt source accepted')
print('exact gap-only reversal and pin rejection PASS')
PY
for f in test_sampling_core.cpp test_adapter.cpp test_adapter.py test_header.c bench_clock.cpp; do cp "../visual-skip-component-sampling-v1/$f" ".build/$f"; done
for mode in O0 O2 ndebug ubsan asan; do
  case "$mode" in
   O0) flags=(-O0);;
   O2) flags=(-O2);;
   ndebug) flags=(-O2 -DNDEBUG);;
   ubsan) flags=(-O1 -g -fsanitize=undefined -fno-sanitize-recover=all);;
   asan) flags=(-O1 -g -fsanitize=address -fno-omit-frame-pointer);;
  esac
  c++ -std=c++17 -Wall -Wextra -Werror -pedantic "${flags[@]}" -I"$prepared/runtime/include" "$prepared/runtime/src/sampling_core.cpp" .build/test_sampling_core.cpp -o .build/core-$mode
  ASAN_OPTIONS=detect_leaks=0 .build/core-$mode
  echo "core $mode PASS"
done
cc -std=c11 -Wall -Wextra -Werror -I"$prepared/runtime/include" -c .build/test_header.c -o .build/test_header.o
c++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic -pthread -I"$prepared/runtime/include" "$prepared/runtime/src/component_sampling.cpp" .build/test_adapter.cpp -Wl,--wrap=clock_gettime -o .build/test_adapter
python3 .build/test_adapter.py .build/test_adapter
c++ -std=c++17 -O2 -Wall -Wextra -Werror -pedantic .build/bench_clock.cpp -o .build/bench_clock
.build/bench_clock

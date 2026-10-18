#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
python test_prepare.py
python -O test_prepare.py
for mode in o0 o2 ndebug ubsan asan;do
 case "$mode" in
 o0) flags='-O0';;o2) flags='-O2';;ndebug) flags='-O2 -DNDEBUG';;
 ubsan) flags='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all';;
 asan) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -no-pie';;
 esac
 ${CXX:-g++} -std=c++17 -Wall -Wextra -Werror -Wpedantic $flags test_core.cpp -o .build/core-$mode
 env ASAN_OPTIONS=detect_leaks=0 .build/core-$mode
 ${CC:-gcc} -std=c11 -Wall -Wextra -Werror -Wpedantic $flags -I. -c test_header.c -o .build/header-$mode.o
 ${CXX:-g++} -std=c++17 -pthread -Wall -Wextra -Werror -Wpedantic $flags -I. visual_cpu_profile.cpp test_runtime.cpp .build/header-$mode.o -Wl,--wrap=clock_gettime -o .build/runtime-$mode
 env -u PSX_SRW_VISUAL_CPU_PROFILE -u PSX_SRW_VISUAL_SCOPE_AUDIT ASAN_OPTIONS=detect_leaks=0 .build/runtime-$mode
 env PSX_SRW_VISUAL_CPU_PROFILE=1 PSX_SRW_VISUAL_SCOPE_AUDIT=1 ASAN_OPTIONS=detect_leaks=0 .build/runtime-$mode 2>.build/runtime-$mode.log
done
for a in 0 1 01;do for b in 0 1 01;do
 env PSX_SRW_VISUAL_SCOPE_AUDIT=$a PSX_SRW_VISUAL_CPU_PROFILE=$b .build/runtime-o2 >.build/env-$a-$b.out 2>.build/env-$a-$b.log
done;done
python - <<'PY'
from pathlib import Path
import re
labels='valid total_ns unclassified_ns gpu_ns gpu_calls spu_ns spu_calls cd_ns cd_calls audio_ns audio_calls gpustat_reads timer_reads clocks incomplete errors'.split()
pattern=r'\[srw-visual-cpu\]'+''.join(' '+x+r'=\d+' for x in labels)
for a in ['0','1','01']:
 for b in ['0','1','01']:
  lines=Path(f'.build/env-{a}-{b}.log').read_text().splitlines()
  if a!=b or a!='1':assert not lines
  else:
   assert len(lines)==4
   for line in lines:assert re.fullmatch(pattern,line),line
   assert 'valid=1 total_ns=5000000000 unclassified_ns=2000000000' in lines[0]
   assert all('valid=0' in line for line in lines[1:])
   assert 'incomplete=1' in lines[2]
print('PASS exact opt-in, fixed host-only output, initial clock error invalidation')
PY

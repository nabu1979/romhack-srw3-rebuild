#!/bin/sh
set -eu
cd "$(dirname "$0")"
python test_prepare.py
python -O test_prepare.py
for mode in o0 o2 ndebug ubsan asan;do
 case "$mode" in
 o0) flags='-O0';;o2) flags='-O2';;ndebug) flags='-O2 -DNDEBUG';;
 ubsan) flags='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all';;
 asan) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -no-pie';;
 esac
 for binding in decoder bridge;do
  extra='';if [ "$binding" = bridge ];then extra='-DSRW_TEST_RUNTIME_BRIDGE .build/srw_visual_runtime_bridge.cpp';fi
  ${CXX:-g++} -std=c++17 -Wall -Wextra -Werror -Wpedantic $flags $extra \
   -I.build -I../visual-skip-scope -I../visual-skip-runtime-v4 -I../../private/psxrecomp-bullseye/runtime/include \
   .build/srw_visual_title_decoder.cpp ../visual-skip-scope/visual_skip_scope.cpp .build/test_title_decoder.cpp -o .build/$binding-$mode
  printf '%s %s: ' "$binding" "$mode"
  env -u PSX_SRW_VISUAL_SCOPE_AUDIT ASAN_OPTIONS=detect_leaks=0 .build/$binding-$mode
 done
done
for value in 1 0 01;do env PSX_SRW_VISUAL_SCOPE_AUDIT=$value .build/bridge-o2 > .build/audit-$value.stdout 2> .build/audit-$value.log;done
python - <<'PY'
from pathlib import Path
import re
assert Path('.build/audit-0.log').read_bytes()==b''
assert Path('.build/audit-01.log').read_bytes()==b''
labels=re.findall(r'"([a-z_]+)"',Path('.build/admission_counts.h').read_text())
lines=Path('.build/audit-1.log').read_text().splitlines();assert lines
for line in lines:
 assert re.fullmatch(r'\[srw-visual-title\]'+''.join(' '+name+r'=\d+' for name in labels),line),line
print('PASS fixed title decision counters, exact opt-in, no guest values')
PY

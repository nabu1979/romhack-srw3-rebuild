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
 ${CXX:-g++} -std=c++17 -Wall -Wextra -Werror -Wpedantic $flags -I.build .build/old_plan.cpp .build/wait_plan.cpp test_equivalence.cpp -o .build/equivalence-$mode
 printf 'planner %s: ' "$mode"; env ASAN_OPTIONS=detect_leaks=0 .build/equivalence-$mode
 ${CXX:-g++} -std=c++17 -Wall -Wextra -Werror -Wpedantic $flags -DPSX_ENABLE_BLOCK_CYCLES -I.build -I../visual-skip-runtime-v4 -I../../private/psxrecomp-bullseye/runtime/include .build/wait_plan.cpp .build/test_wait_runtime.cpp -o .build/runtime-$mode
 printf 'runtime %s: ' "$mode"; env -u PSX_SRW_VISUAL_SCOPE_AUDIT ASAN_OPTIONS=detect_leaks=0 .build/runtime-$mode
done
for value in 1 0 01;do env PSX_SRW_VISUAL_SCOPE_AUDIT=$value .build/runtime-o2 >.build/audit-$value.stdout 2>.build/audit-$value.log;done
python - <<'PY'
from pathlib import Path
import re
assert Path('.build/audit-0.log').read_bytes()==b''
assert Path('.build/audit-01.log').read_bytes()==b''
lines=Path('.build/audit-1.log').read_text().splitlines();assert lines
source=Path('audit.inc').read_text();labels=re.findall(r'"([a-z_]+)"',source.split('constexpr const char* wait_names[]={')[1].split('};')[0])
plans=re.findall(r'"([a-z_]+)"',source.split('constexpr const char* plan_names[]={')[1].split('};')[0])
pattern=r'\[srw-visual-wait-decisions\]'+''.join(' '+n+r'=\d+' for n in labels)+''.join(' plan_'+n+r'=\d+' for n in plans)
for line in lines:assert re.fullmatch(r'\[srw-visual-wait\] applications=\d+|'+pattern,line),line
assert any('plan_ready=1' in line for line in lines)
for key in ['unsafe_boundary','unsafe_dirty_interp','precise','replay','frozen','conservative','global_idle','cycle_scale','unpublished','overlay_callback','ram','isolated_cache','accessors','plain_word','native_code','instruction_cache','plan_deadline_short']:
 assert any(re.search(r'\b'+key+r'=[1-9]\d*',line) for line in lines),key
print('PASS existing guards and fixed decision-only exact-opt-in audit')
PY

#!/bin/sh
set -eu
cd "$(dirname "$0")"
python test_prepare_admission.py
python -O test_prepare_admission.py
CXX=${CXX:-g++}
run() {
 name=$1;shift
 "$CXX" -std=c++17 -Wall -Wextra -Werror -Wpedantic "$@" -I.build -I../visual-skip-runtime-v4 -I../visual-skip-scope -I../../psxrecomp/runtime/src \
   ../visual-skip-scope/visual_skip_scope.cpp .build/test_runtime_host.cpp -o ".build/$name"
 printf '%s: ' "$name"; env -u PSX_SRW_VISUAL_SCOPE_AUDIT ".build/$name"
}
run o0 -O0
run o2 -O2
run ndebug -O2 -DNDEBUG
run ubsan -O1 -g -fsanitize=undefined -fno-sanitize-recover=all
export ASAN_OPTIONS=detect_leaks=0
run asan-ubsan -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -no-pie
for value in 1 0 01;do
 env PSX_SRW_VISUAL_SCOPE_AUDIT=$value .build/o2 > .build/audit-$value.stdout 2> .build/audit-$value.log
done
python - <<'PY'
from pathlib import Path
import re
root=Path('.build')
assert (root/'audit-0.log').read_bytes()==b''
assert (root/'audit-01.log').read_bytes()==b''
lines=(root/'audit-1.log').read_text().splitlines()
labels=set(re.findall(r'SRW_ADMISSION_LABEL\(([a-z_]+)\)',Path('admission.inc').read_text()))-{'x'}
ready=0;attempts=0
for line in lines:
 if line.startswith('[srw-visual-scope] '):
  assert re.fullmatch(r'\[srw-visual-scope\] begin=\d+ normal_end=\d+ cancel=\d+',line);continue
 m=re.fullmatch(r'\[srw-visual-admission\] result=([a-z_]+) attempts=(\d+) accepted=(\d+) refused=(\d+)',line)
 assert m and m[1] in labels,line
 count,yes,no=map(int,m.groups()[1:]);assert count==yes+no
 if m[1]=='ready':ready+=1;assert count==attempts
 else:assert count==attempts+1;attempts=count
assert ready==1 and attempts>0
print('PASS opt-in output vocabulary and one outcome per host begin')
PY

#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
python - <<'PY'
import importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('p',Path('prepare_wait.py'));p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
b=Path('../..');out=p.prepare(b/'private/psxrecomp-bullseye',b/'private/project/disc/SLPS_025.30',b/'private/project/generated')
Path('.build/srw_visual_wait_expected.h').write_bytes(out['runtime/include/srw_visual_wait_expected.h'])
PY
CXX=${CXX:-g++}
COMMON='-std=c++17 -Wall -Wextra -Werror -Wpedantic'
run(){
 name=$1;shift
 "$CXX" $COMMON "$@" wait_plan.cpp test_wait_plan.cpp -o ".build/planner-$name"
 printf 'planner %s: ' "$name"; ".build/planner-$name"
 "$CXX" $COMMON "$@" -DPSX_ENABLE_BLOCK_CYCLES -I.build -I../visual-skip-runtime-v4 -I../../private/psxrecomp-bullseye/runtime/include wait_plan.cpp test_wait_runtime.cpp -o ".build/runtime-$name"
 printf 'runtime %s: ' "$name"; env -u PSX_SRW_VISUAL_SCOPE_AUDIT ".build/runtime-$name"
}
run o0 -O0
run o2 -O2
run ndebug -O2 -DNDEBUG
run ubsan -O1 -g -fsanitize=undefined -fno-sanitize-recover=all
export ASAN_OPTIONS=detect_leaks=0
run asan-ubsan -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -no-pie
${CC:-gcc} -std=c11 -O2 -Wall -Wextra -Werror -Wpedantic test_internal_distance.c -o .build/distance
.build/distance
${CC:-gcc} -std=c11 -O2 -Wall -Wextra -Werror -Wpedantic test_plain_word.c -o .build/plain-word
.build/plain-word
python test_prepare_wait.py
python -O test_prepare_wait.py
env PSX_SRW_VISUAL_SCOPE_AUDIT=1 .build/runtime-o2 >.build/audit.stdout 2>.build/audit.log
python - <<'PY'
import re
from pathlib import Path
lines=Path('.build/audit.log').read_text().splitlines()
assert lines and all(re.fullmatch(r'\[srw-visual-wait\] applications=[0-9]+',line) for line in lines)
assert any(line.endswith('applications=1') for line in lines)
print('host-only audit PASS')
PY

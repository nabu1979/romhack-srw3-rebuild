#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
CXX=${CXX:-g++}
COMMON='-std=c++17 -Wall -Wextra -Werror -Wpedantic'
run() {
 name=$1;shift
 "$CXX" $COMMON "$@" -I. -I../visual-skip-scope -I../../psxrecomp/runtime/src \
    ../visual-skip-scope/visual_skip_scope.cpp test_runtime_host.cpp -o ".build/$name"
 printf '%s: ' "$name"; env -u PSX_SRW_VISUAL_SCOPE_AUDIT ".build/$name"
}
run o0 -O0
run o2 -O2
run ndebug -O2 -DNDEBUG
run ubsan -O1 -g -fsanitize=undefined -fno-sanitize-recover=all
export ASAN_OPTIONS=detect_leaks=0
run asan-ubsan -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -no-pie
${CC:-gcc} -std=c11 -O2 -Wall -Wextra -Werror -Wpedantic test_debug_input_pending.c -o .build/debug-pending
.build/debug-pending
python test_prepare_runtime.py
python -O test_prepare_runtime.py

env PSX_SRW_VISUAL_SCOPE_AUDIT=1 .build/o0 > .build/audit.stdout 2> .build/audit.log
env PSX_SRW_VISUAL_SCOPE_AUDIT=0 .build/o0 > .build/audit-off.stdout 2> .build/audit-off.log
env PSX_SRW_VISUAL_SCOPE_AUDIT=01 .build/o0 > .build/audit-other.stdout 2> .build/audit-other.log
python test_audit_output.py

#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .build
python test_prepare.py
python -O test_prepare.py
for mode in o0 o2 ubsan;do
 case $mode in o0) opt='-O0';;o2) opt='-O2';;ubsan) opt='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all';;esac
 ${CXX:-g++} -std=c++17 -Wall -Wextra -Werror -Wpedantic $opt -I. test_core.cpp -o .build/core-$mode
 .build/core-$mode
 ${CXX:-g++} -std=c++17 -Wall -Wextra -Werror -Wpedantic $opt -I. test_runtime.cpp visual_irq_cost.cpp -pthread -Wl,--wrap=clock_gettime -o .build/runtime-$mode
 env PSX_SRW_VISUAL_SCOPE_AUDIT=1 PSX_SRW_VISUAL_IRQ_COST=1 .build/runtime-$mode >.build/$mode.stdout 2>.build/$mode.stderr
 cat .build/$mode.stdout
 env -u PSX_SRW_VISUAL_IRQ_COST .build/runtime-$mode >.build/off-$mode.stdout 2>.build/off-$mode.stderr
 test ! -s .build/off-$mode.stderr
 cat .build/off-$mode.stdout
done
for a in 0 01;do env PSX_SRW_VISUAL_SCOPE_AUDIT=$a PSX_SRW_VISUAL_IRQ_COST=1 .build/runtime-o2 >.build/a$a.out 2>.build/a$a.err;test ! -s .build/a$a.err;done
for b in 0 01;do env PSX_SRW_VISUAL_SCOPE_AUDIT=1 PSX_SRW_VISUAL_IRQ_COST=$b .build/runtime-o2 >.build/b$b.out 2>.build/b$b.err;test ! -s .build/b$b.err;done
python - <<'PY'
from pathlib import Path
import re
pat=r'\[srw-visual-irq-cost\] valid=(\d) normal_end=(\d) cpu_ns=(\d+) entry=(\d+) fast_sr=(\d+) fast_none=(\d+) bookkeeping=(\d+) eval=(\d+) delivered=(\d+) clocks=(\d+) errors=(\d+)'
for mode in ('o0','o2','ubsan'):
 lines=(Path('.build')/(mode+'.stderr')).read_text().splitlines();assert len(lines)==6
 rows=[re.fullmatch(pat,x) for x in lines];assert all(rows)
 assert [int(x[1]) for x in rows]==[1,0,0,0,0,1]
 assert [int(x[2]) for x in rows]==[1,0,1,1,1,1]
 assert all(int(x[10])==2 for x in rows)
 assert list(map(int,rows[0].groups()[3:9]))==[1,2,3,4,5,6]
print('PASS exact fixed terminal fields, two clocks, normal/cancel/reset/clock/reentry/recovery; exact opt-in')
PY

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .build
python test_prepare.py
for mode in o0 o2 ndebug ubsan; do
 case "$mode" in o0) opts=(-O0);; o2) opts=(-O2);; ndebug) opts=(-O2 -DNDEBUG);; ubsan) opts=(-O1 -fsanitize=undefined);; esac
 c++ -std=c++17 "${opts[@]}" test_core.cpp -o .build/core-$mode
 .build/core-$mode
 c++ -std=c++17 "${opts[@]}" test_runtime.cpp visual_wait_survey.cpp -o .build/runtime-$mode
 .build/runtime-$mode 2>.build/runtime-$mode.log
 python - "$mode" <<'PY'
from pathlib import Path
import sys
expected='[srw-visual-wait-survey2] valid=1 normal_end=1 cd_retry_a=1 cd_retry_b=1 cd_retry_c=1 dma_retry=1 gpu_timeout=1\n[srw-visual-wait-survey2] valid=0 normal_end=0 cd_retry_a=1 cd_retry_b=0 cd_retry_c=0 dma_retry=0 gpu_timeout=0\n'
assert Path('.build/runtime-'+sys.argv[1]+'.log').read_text()==expected
PY
 echo "$mode: lifecycle/overflow/disabled/errno/fixed-output PASS"
done

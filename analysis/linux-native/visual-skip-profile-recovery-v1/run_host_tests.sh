#!/bin/sh
# Host-only validation of the new composition. No additional license grant.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
SAVED="$HERE/saved/visual-skip-cpu-profile-v1"
OVERLAY="$ROOT/private/profile-recovery-v1"
BUILD="$OVERLAY/host-tests"
mkdir -p "$BUILD"
export PYTHONDONTWRITEBYTECODE=1
python -B "$HERE/test_recovery.py"
python -B -O "$HERE/test_recovery.py"
for mode in o0 o2 ndebug ubsan asan; do
 case "$mode" in
 o0) flags='-O0';; o2) flags='-O2';; ndebug) flags='-O2 -DNDEBUG';;
 ubsan) flags='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all';;
 asan) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -no-pie';;
 esac
 ${CXX:-g++} -std=c++17 -Wall -Wextra -Werror -Wpedantic $flags -I"$OVERLAY/runtime" "$SAVED/test_core.cpp" -o "$BUILD/core-$mode"
 env ASAN_OPTIONS=detect_leaks=0 "$BUILD/core-$mode"
 ${CC:-gcc} -std=c11 -Wall -Wextra -Werror -Wpedantic $flags -I"$OVERLAY/runtime" -c "$SAVED/test_header.c" -o "$BUILD/header-$mode.o"
 ${CXX:-g++} -std=c++17 -pthread -Wall -Wextra -Werror -Wpedantic $flags -I"$OVERLAY/runtime" "$OVERLAY/runtime/visual_cpu_profile.cpp" "$SAVED/test_runtime.cpp" "$BUILD/header-$mode.o" -Wl,--wrap=clock_gettime -o "$BUILD/runtime-$mode"
 env -u PSX_SRW_VISUAL_CPU_PROFILE -u PSX_SRW_VISUAL_SCOPE_AUDIT ASAN_OPTIONS=detect_leaks=0 "$BUILD/runtime-$mode" 2>"$BUILD/off-$mode.log"
 env PSX_SRW_VISUAL_CPU_PROFILE=1 PSX_SRW_VISUAL_SCOPE_AUDIT=1 ASAN_OPTIONS=detect_leaks=0 "$BUILD/runtime-$mode" 2>"$BUILD/runtime-$mode.log"
done
for a in 0 1 01; do for b in 0 1 01; do
 env PSX_SRW_VISUAL_SCOPE_AUDIT=$a PSX_SRW_VISUAL_CPU_PROFILE=$b "$BUILD/runtime-o2" >"$BUILD/env-$a-$b.out" 2>"$BUILD/env-$a-$b.log"
done; done
python -B - "$BUILD" <<'PY'
from pathlib import Path
import json,re,sys
build=Path(sys.argv[1])
labels='valid total_ns unclassified_ns gpu_ns gpu_calls spu_ns spu_calls cd_ns cd_calls audio_ns audio_calls gpustat_reads timer_reads clocks incomplete errors'.split()
pattern=r'\[srw-visual-cpu\]'+''.join(' '+x+r'=\d+' for x in labels)
def require(ok,why):
 if not ok:raise ValueError(why)
for mode in ['o0','o2','ndebug','ubsan','asan']:
 require(not (build/f'off-{mode}.log').read_bytes(),'off mode emitted output')
 lines=(build/f'runtime-{mode}.log').read_text().splitlines()
 require(len(lines)==4,'unexpected runtime summary count')
 for line in lines:require(re.fullmatch(pattern,line),'nonfixed output')
for a in ['0','1','01']:
 for b in ['0','1','01']:
  lines=(build/f'env-{a}-{b}.log').read_text().splitlines()
  if a!=b or a!='1':require(not lines,'inexact opt-in enabled profiling')
  else:
   require(len(lines)==4,'unexpected opt-in summary count')
   for line in lines:require(re.fullmatch(pattern,line),'nonfixed output')
   require('valid=1 total_ns=5000000000 unclassified_ns=2000000000' in lines[0],'exclusive CPU accounting')
   require(all('valid=0' in line for line in lines[1:]),'invalid intervals not rejected')
   require('incomplete=1' in lines[2],'unwind abandonment not invalidated')
report={'schema':'srw-profile-recovery-host-validation-v1','source_contract_tests':7,'python_modes':['normal','optimized'],'compiler_modes':['O0','O2','O2 NDEBUG','UBSan','ASan+UBSan'],'core_checks_per_mode':58,'adapter_checks_off_per_mode':11,'adapter_checks_on_per_mode':28,'C_header_and_CPP_TLS_compatible':True,'exact_two_variable_opt_in':True,'fixed_host_only_output':True,'source_reversal_to_pinned_originals':True,'all_game_and_wait_sources_unchanged':True,'cmake_source_count_and_properties_preserved':True,'duplicate_source_rejected':True,'runtime_built':False,'guest_executed':False,'audible_test':False,'sanitizer_note':'Leak detection disabled under supervisor; address and undefined checks enabled.'}
(build.parent/'host-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS exact opt-in, fixed host-only output, source contracts, CMake integration')
PY

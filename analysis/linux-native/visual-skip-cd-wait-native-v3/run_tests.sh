#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 test_prepare.py
python3 - <<'PY'
from pathlib import Path
import prepare as p
b=Path('.build');b.mkdir(exist_ok=True)
frozen=Path('../visual-skip-cd-wait-native-v1')
raw=(p.ROOT/p.SOURCE).read_bytes()
for mode,text in [('old',raw),('new',p.prepare(raw))]:
 d=b/mode;d.mkdir(exist_ok=True);(d/'cd_wait_runtime.cpp').write_bytes(text)
 for name in ['cd_wait_runtime.h','srw_cd_wait_expected.h']:
  (d/name).write_bytes((p.ROOT/'private/visual-cd-wait-native-v1/runtime/include'/name).read_bytes())
 (d/'srw_cd_wait_api.h').write_bytes(Path('../visual-skip-cd-wait-v1/srw_cd_wait_api.h').read_bytes())
 header=Path('../visual-skip-cd-wait-v1/cd_wait_plan.hpp').read_text()
 (d/'cd_wait_plan.hpp').write_text(header.replace('private:','public:')) # test-only semantic field access
 (d/'cd_wait_plan.cpp').write_bytes(Path('../visual-skip-cd-wait-v1/cd_wait_plan.cpp').read_bytes())
 fixture=(frozen/'test_runtime.cpp').read_text()
 (d/'regression.cpp').write_text(fixture)
 prefix=fixture.split('int main(){')[0]
 prefix=prefix.replace('static std::array<unsigned char,0x200000> ram;','static bool reenter_commit=false;\nstatic std::array<unsigned char,0x200000> ram;')
 old='CHECK(t->cycle==psx_cycle_count);psx_cycle_count+=n;'
 new='CHECK(t->cycle==psx_cycle_count);if(reenter_commit){srw_cd_wait_irq_note(owner,0,0);srw_cd_wait_irq_note(nullptr,0,1);}psx_cycle_count+=n;'
 assert prefix.count(old)==1;prefix=prefix.replace(old,new)
 (d/'differential.cpp').write_text(prefix+Path('differential_tail.cpp').read_text())
PY
for mode in o0 o2 ndebug ubsan asan; do
 case "$mode" in
 o0) flags='-O0';;o2) flags='-O2';;ndebug) flags='-O2 -DNDEBUG';;
 ubsan) flags='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all';;
 asan) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -no-pie';;
 esac
 for kind in old new; do
  d=.build/$kind
  for test in regression differential; do
   g++ -std=c++17 $flags -DPSX_ENABLE_BLOCK_CYCLES -I$d -I../../private/psxrecomp-visual-wait-v3/runtime/include -I../../private/psxrecomp-visual-wait-v3/runtime/src $d/$test.cpp $d/cd_wait_plan.cpp -o $d/$test-$mode
   env ASAN_OPTIONS=detect_leaks=0 $d/$test-$mode > $d/$test-$mode.out
  done
 done
 cmp .build/old/regression-$mode.out .build/new/regression-$mode.out
 cmp .build/old/differential-$mode.out .build/new/differential-$mode.out
 printf 'PASS %s old/new semantic state and all original regression outcomes\n' "$mode"
done

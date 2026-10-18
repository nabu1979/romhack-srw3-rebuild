#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p .adapter-build/original .adapter-build/injected
python3 - <<'PY'
from pathlib import Path
import hashlib
source=Path('semantic_runtime.cpp').read_text()
injected=source
for name,end in [('second_audio','bool terminal_audio()noexcept {'),
                 ('terminal_audio','bool certificate()noexcept {'),
                 ('certificate','void synchronize(std::uint64_t e)')]:
    start='bool '+name+'()noexcept {'
    if injected.count(start)!=1 or injected.count(end)!=1:
        raise SystemExit(name+' transform anchors changed; review required')
    a=injected.index(start);b=injected.index(end,a)
    body=injected[a:b]
    if not body.rstrip().endswith('}'):
        raise SystemExit(name+' transform extent changed; review required')
    injected=injected[:a]+start+' return adapter_fixture::'+name+'(); }\n'+injected[b:]
Path('.adapter-build/original/adapter_under_test.cpp').write_text(source)
Path('.adapter-build/injected/adapter_under_test.cpp').write_text(
 '// TEST ONLY: certificate(), second_audio(), terminal_audio() are substituted.\n'
 '// No full admission or audio eligibility is established by this build.\n'+injected)
Path('.adapter-build/source.sha256').write_text(hashlib.sha256(source.encode()).hexdigest()+'\n')
print('Captured source SHA-256:',hashlib.sha256(source.encode()).hexdigest())
PY
for mode in debug optimized ndebug ubsan asan; do
 case "$mode" in
  debug) flags='-O0 -g' ;;
  optimized) flags='-O2' ;;
  ndebug) flags='-O2 -DNDEBUG' ;;
  ubsan) flags='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all' ;;
  asan) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -no-pie' ;;
 esac
 for variant in original injected; do
  define='';if [ "$variant" = injected ];then define='-DADAPTER_CERTIFICATE_INJECTED=1';fi
  ${CXX:-g++} -std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion \
   -Wno-unused-function -Wno-misleading-indentation -fno-exceptions -fno-rtti $flags $define \
   -Iadapter-fixture -I.adapter-build/"$variant" -I. -I../visual-skip-semantic-owner-v1 \
   test_runtime_adapter.cpp ../visual-skip-semantic-owner-v1/script_owner.cpp -o ".adapter-build/$variant/test-$mode"
  printf '%s/%s: ' "$mode" "$variant"
  ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ".adapter-build/$variant/test-$mode"
 done
done
python3 - <<'PY'
from pathlib import Path
import hashlib
before=Path('.adapter-build/source.sha256').read_text().strip()
now=hashlib.sha256(Path('semantic_runtime.cpp').read_bytes()).hexdigest()
if now!=before:raise SystemExit('production source changed during tests; results apply only to captured SHA '+before)
print('PASS production adapter source unchanged by tests')
PY

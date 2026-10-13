#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "$0")" && pwd)
APP_ROOT=${APP_ROOT:-"$ROOT/../redux-396/squashfs-root"}
export PS1_RESOURCE_DRAFT="$ROOT"
for name in positive wrong-code second-commit missing-post stale-pointer missing-mapping event-cap unmanaged bad-mapping empty-chain mapping-read-failure ammo-read-failure; do mkdir -p "$ROOT/synthetic-$name"; done
python3 "$ROOT/run_lua54_tests.py" | tee "$ROOT/lua54-selftest.log"
python3 -m py_compile "$ROOT/run_resources.py"
PROFILE=$(mktemp -d "$ROOT/redux-selftest-profile-XXXXXX")
LD_LIBRARY_PATH="$APP_ROOT/usr/lib" "$APP_ROOT/AppRun" -cli -interpreter -debugger -no-gdb -no-webserver -no-pcdrv -noupdate -softgpu -2mb -portable "$PROFILE" -exec \
 "dofile(os.getenv('PS1_RESOURCE_DRAFT')..'/test_resource_contract.lua');dofile(os.getenv('PS1_RESOURCE_DRAFT')..'/test_observer_adapter.lua');assert(#tostring(PCSX.getMemoryAsFile():readAt(2097152,0x80000000))==2097152);assert(#tostring(PCSX.createSaveState())>0);print('RESOURCE_NATIVE_READ_SAVE_API_PASS no_game=true no_run=true');PCSX.quit(0)" \
 > "$ROOT/redux-selftest.log" 2>&1
grep '_PASS' "$ROOT/redux-selftest.log"

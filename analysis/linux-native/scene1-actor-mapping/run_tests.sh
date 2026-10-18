#!/bin/sh
set -eu
cd "$(dirname "$0")"
CXX=${CXX:-g++}
export CXX
mkdir -p .build
: > tests.log
printf '{"schema_version":1,"status":"running"}\n' > validation.json
on_exit() {
    code=$?
    if [ "$code" -ne 0 ]; then
        python3 - "$code" <<'PY'
import json, sys
from pathlib import Path
Path('validation.json').write_text(json.dumps({
    'schema_version': 1, 'status': 'failed', 'exit_code': int(sys.argv[1]),
    'log': 'tests.log', 'detail_logs': '.build/'}, indent=2) + '\n')
PY
    fi
}
trap on_exit EXIT
common='-std=c++17 -Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Werror'
for mode in debug optimized sanitized; do
    case "$mode" in
        debug) flags='-O0 -g' ;;
        optimized) flags='-O2 -DNDEBUG' ;;
        sanitized) flags='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer' ;;
    esac
    printf '=== %s ===\n' "$mode" | tee -a tests.log
    "$CXX" $common $flags scene1_actor_mapping.cpp test_scene1_actor_mapping.cpp \
        -o ".build/test-$mode" > ".build/build-$mode.log" 2>&1 || {
        cat ".build/build-$mode.log" | tee -a tests.log
        exit 1
    }
    if [ "$mode" = sanitized ]; then
        # This executor uses ptrace; LSan cannot run. ASan and UBSan stay on.
        ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 \
            ".build/test-$mode" > ".build/run-$mode.log" 2>&1 || {
            cat ".build/run-$mode.log" | tee -a tests.log
            exit 1
        }
    else
        ".build/test-$mode" > ".build/run-$mode.log" 2>&1 || {
            cat ".build/run-$mode.log" | tee -a tests.log
            exit 1
        }
    fi
    cat ".build/run-$mode.log" | tee -a tests.log
done

# Actual ill-typed translation units supplement the test's pairwise static_asserts.
expect_compile_rejection() {
    name=$1
    statement=$2
    {
        printf '#include "scene1_actor_mapping.hpp"\n'
        printf 'using namespace srw3::scene1_actor_mapping;\n'
        printf 'int main() { %s; }\n' "$statement"
    } > ".build/reject-$name.cpp"
    if "$CXX" $common -I. -fsyntax-only ".build/reject-$name.cpp" \
        > ".build/reject-$name.log" 2>&1; then
        printf 'FAIL: ill-typed case %s compiled\n' "$name" | tee -a tests.log
        exit 1
    fi
    printf 'PASS compile rejection: %s\n' "$name" | tee -a tests.log
}
expect_compile_rejection wide_integer 'Ps1RobotStatId x{std::uint64_t{65537}}; (void)x'
expect_compile_rejection signed_integer 'Ps1RobotStatId x{-1}; (void)x'
expect_compile_rejection floating 'Ps1RobotStatId x{1.0}; (void)x'
expect_compile_rejection boolean 'Ps1RobotStatId x{true}; (void)x'
expect_compile_rejection implicit_integer 'Ps1RobotStatId x = 1U; (void)x'
expect_compile_rejection cross_version 'Ps1PilotStatId x{SfcPilotStatId{3U}}; (void)x'
expect_compile_rejection cross_role 'Ps1PilotStatId x{Ps1RobotStatId{1U}}; (void)x'
expect_compile_rejection scene_scenario 'Ps1SceneSelector x{SfcScenarioIndex{0U}}; (void)x'
expect_compile_rejection weapon_slot 'Ps1WeaponStatId x{Ps1MountSlot{0U}}; (void)x'
expect_compile_rejection revision 'EvidenceSourcePair x{SfcSourceRevision::original_1edfef0c, SfcSourceRevision::original_1edfef0c}; (void)x'

"$CXX" $common -O2 -c scene1_actor_mapping.cpp -o .build/scene1_actor_mapping.o
nm -u .build/scene1_actor_mapping.o > .build/undefined-symbols.log
if [ -s .build/undefined-symbols.log ]; then
    cat .build/undefined-symbols.log | tee -a tests.log
    printf 'FAIL: lookup object has undefined symbols\n' | tee -a tests.log
    exit 1
fi
nm -C --defined-only .build/scene1_actor_mapping.o > .build/defined-symbols.log
printf 'PASS: optimized lookup object has zero undefined symbols\n' | tee -a tests.log

python3 - <<'PY'
import datetime, hashlib, json, os, platform, subprocess
from pathlib import Path

modes = {}
for mode in ('debug', 'optimized', 'sanitized'):
    lines = Path(f'.build/run-{mode}.log').read_text().splitlines()
    result = [line.removeprefix('PASS ') for line in lines if line.startswith('PASS {')]
    assert len(result) == 1, (mode, lines)
    modes[mode] = {'status': 'passed', **json.loads(result[0])}
assert modes['debug'] == modes['optimized'] == modes['sanitized']
source_files = [
    'scene1_actor_mapping.hpp', 'scene1_actor_mapping.cpp',
    'test_scene1_actor_mapping.cpp', 'run_tests.sh', 'README.md',
    'source_provenance.json',
]
report = {
    'schema_version': 1,
    'status': 'passed',
    'validated_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'compiler': subprocess.check_output([os.environ['CXX'], '--version'], text=True).splitlines()[0],
    'host_architecture': platform.machine(),
    'language': 'C++17',
    'warning_flags': ['-Wall', '-Wextra', '-Wpedantic', '-Wconversion', '-Wsign-conversion', '-Werror'],
    'modes': modes,
    'compile_rejection_cases_passed': 10,
    'source_revision_pairs_supported': 2,
    'actor_weapon_mount_tuples_per_source_pair': 3,
    'full_revision_scene_actor_mount_tuples_supported': 6,
    'undefined_symbols_in_optimized_lookup_object': [],
    'object_undefined_symbol_check': 'passed',
    'asan_enabled': True,
    'ubsan_enabled': True,
    'leak_sanitizer_enabled': False,
    'leak_sanitizer_limit': 'Disabled because this executor runs under ptrace; no LSan result claimed.',
    'input_and_failed_output_preservation': 'Checked on every instrumented lookup, including source tags and all typed fields.',
    'numeric_domain': 'All numeric API fields use uint32 storage; values above 65535 are rejected before exact tuple lookup. This is an API bound, not a native game field-width claim.',
    'exhaustiveness_limit': 'Exhaustive 0..65535 substitutions per coordinate around supported tuples and exhaustive stated candidate cross-products, not the whole multidimensional input space.',
    'source_tags_are_caller_metadata_not_hash_authentication': True,
    'conditional_source_selection_only': True,
    'aarch64_tested': False,
    'new_game_or_cpu_executions': 0,
    'private_game_sources_read_by_this_module_author': 0,
    'legacy_programs_executed_or_imported': 0,
    'runtime_integration_added': False,
    'ps1_identity_writeback_added': False,
    'manual_counter_policy_changed': False,
    'github_writes': 0,
    'sha256': {name: hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in source_files},
    'log': 'tests.log',
}
Path('validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print('PASS: validation.json written')
PY

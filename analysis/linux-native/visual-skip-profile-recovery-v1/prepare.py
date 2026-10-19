#!/usr/bin/env python3
"""New composition of the exact saved fixed-category CPU profiler and recovery wait-v2.

No additional license grant. No runtime build or guest execution.
"""
from pathlib import Path
import argparse
import ast
import hashlib
import importlib.util
import json
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = HERE/'saved/visual-skip-cpu-profile-v1'
BASELINE = ROOT/'private/wait-recovery-v1-host-validation-02'
SOURCE = ROOT/'private/psxrecomp-software'
PINS_SHA = '3ad58c4d7969def4ab33eb37da6205e12d41a79a4ed2b51875f1e39c910a41ba'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def once(text, old, new):
    require(text.count(old) == 1, 'exactly one profile source anchor required')
    return text.replace(old, new, 1)


def inputs():
    raw = (HERE/'source-pins.json').read_bytes()
    require(sha(raw) == PINS_SHA, 'recovery input manifest identity')
    pins = json.loads(raw)
    for row in pins['saved_files']:
        data = (HERE/row['relative_path']).read_bytes()
        require(sha(data) == row['sha256'], 'saved file identity: '+row['path'])
        git = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        require(git == row['git_blob_sha'], 'saved blob identity: '+row['path'])
    for name, digest in pins['recovery_files'].items():
        require(sha((ROOT/name).read_bytes()) == digest, 'recovery identity: '+name)
    return pins


def saved_profile():
    # The old top-level import expects an unavailable historical coordinator.
    # Execute only the exact pinned pure transformations and original pin tables.
    # Do not silently substitute a source or weaken that old preparation function.
    tree = ast.parse((SAVED/'prepare_profile.py').read_text())
    selected = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id in {'PINS', 'AUTHOR_PINS', 'CHANGED'}:
            selected.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name in {'include', 'wrapped', 'patch_files'}:
            selected.append(node)
    require(len(selected) == 6, 'saved transformation selection')
    ns = {'HERE': SAVED, 'v4': SimpleNamespace(once=once)}
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(SAVED/'prepare_profile.py'), 'exec'), ns)
    for name, digest in ns['PINS'].items():
        require(sha((SOURCE/name).read_bytes()) == digest, 'original component identity: '+name)
    for name, digest in ns['AUTHOR_PINS'].items():
        path = ROOT/'public/visual-skip-wait-v2/prepare_wait.py' if name == '../visual-skip-wait-v2/prepare_wait.py' else SAVED/name
        require(sha(path.read_bytes()) == digest, 'original authored identity: '+name)
    return ns


def compose():
    pins = inputs()
    saved = saved_profile()
    spec = importlib.util.spec_from_file_location('_profile_recovery_wait', ROOT/'public/visual-skip-wait-recovery-v1/prepare.py')
    wait = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wait)
    expected, wait_meta, _, _ = wait.compose()
    existing_meta = json.loads((BASELINE/'manifest.json').read_text())
    require(existing_meta == json.loads(json.dumps(wait_meta)), 'baseline recovery manifest differs from verified composition')
    for name, data in expected.items():
        require((BASELINE/name).read_bytes() == data, 'baseline differs from verified composition: '+name)

    prepared = {}
    for name, data in expected.items():
        leaf = Path(name).name
        if name.startswith('game/'):
            prepared['generated/'+leaf] = data
        else:
            prepared['runtime/'+('include' if leaf.endswith('.h') else 'src')+'/'+leaf] = data
    # The old transform needs one build-list anchor. Its patched runtime.cmake is
    # metadata only; this recipe emits no replacement build list.
    prepared['runtime/runtime.cmake'] = b'set(PROFILE_RECOVERY_METADATA_ONLY\n    ${PSXRECOMP_ROOT}/runtime/src/wait_runtime.cpp\n)\n'
    profiled = saved['patch_files'](prepared, SOURCE)
    out = {}
    for name, data in profiled.items():
        if name == 'runtime/runtime.cmake':
            continue
        dest = ('game/' if name.startswith('generated/') else 'runtime/')+Path(name).name
        require(dest not in out, 'output name collision')
        out[dest] = data
    changed = sorted(name for name in expected if out[name] != expected[name])
    require(changed == ['runtime/main.cpp', 'runtime/srw_visual_skip_runtime_host.inc'], 'unexpected baseline change')
    for name in expected:
        if name not in changed:
            require(out[name] == expected[name], 'non-profile source changed: '+name)
    meta = {
        'schema': 'srw-ps1-profile-recovery-v1',
        'composition': 'new-recovery-wait-v2-plus-exact-saved-cpu-profile-v1',
        'historical_coordinator_reproduced': False,
        'new_coordinator_pins': wait_meta['new_coordinator_pins'],
        'input_manifest_sha256': PINS_SHA,
        'saved_commit': pins['saved_commit'],
        'saved_component_pins': saved['PINS'],
        'saved_authored_pins': saved['AUTHOR_PINS'],
        'baseline_manifest_sha256': sha((BASELINE/'manifest.json').read_bytes()),
        'retained_wait_provenance': {k: v for k, v in wait_meta.items() if k != 'outputs'},
        'changed_from_baseline': changed,
        'added_to_baseline': sorted(set(out)-set(expected)),
        'runtime_built': False,
        'guest_executed': False,
        'phase_sampler_or_query_added': False,
        'new_guest_reads': False,
        'diagnostic_default': 'off; both PSX_SRW_VISUAL_SCOPE_AUDIT and PSX_SRW_VISUAL_CPU_PROFILE must equal 1',
        'outputs': {name: sha(data) for name, data in sorted(out.items())},
    }
    inputs()
    return out, meta


def materialize(output):
    output = output.absolute()
    private = (ROOT/'private').resolve()
    require(output == output.resolve() and private in output.parents and not output.exists(), 'new absent private output required')
    for protected in [BASELINE.resolve(), SOURCE.resolve(), (ROOT/'private/project').resolve(), (ROOT/'private/skip-recovery-v1').resolve()]:
        require(protected != output and protected not in output.parents and output not in protected.parents, 'protected input/output overlap')
    out, meta = compose()
    output.mkdir(parents=True)
    for name, data in out.items():
        path = output/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        require(sha(path.read_bytes()) == meta['outputs'][name], 'output readback: '+name)
    (output/'manifest.json').write_text(json.dumps(meta, indent=2)+'\n')
    inputs()
    return meta


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = materialize(args.output)
    print(json.dumps({'schema': result['schema'], 'outputs': len(result['outputs']), 'guest_executed': False}))

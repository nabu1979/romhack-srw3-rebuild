#!/usr/bin/env python3
"""Explicit recovery composition; original recipes and historical pins stay intact."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, sys
from contextlib import contextmanager

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PINS_SHA = '80ece9ebcd0a9b4ee132fd2f2e471f53c020bc9d77c82f5014fefb8c224493ba'
BASELINE = ROOT/'private/skip-recovery-v1'
SOURCE = ROOT/'private/psxrecomp-software'
BOOT = ROOT/'private/project/disc/SLPS_025.30'
GENERATED = ROOT/'private/project/generated'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(value, message):
    if not value:
        raise ValueError(message)

def inputs(baseline=BASELINE):
    raw = (HERE/'source-pins.json').read_bytes()
    require(sha(raw) == PINS_SHA, 'input manifest identity')
    pins = json.loads(raw)
    require(sha((baseline/'manifest.json').read_bytes()) == pins['baseline_manifest_sha256'], 'baseline manifest identity')
    for name, digest in pins['authored'].items():
        require(sha((ROOT/name).read_bytes()) == digest, 'retained source identity: '+name)
    for name, digest in pins['baseline_outputs'].items():
        require(sha((baseline/name).read_bytes()) == digest, 'baseline output identity: '+name)
    return pins

def load(package, filename):
    path = ROOT/'public'/package/filename
    spec = importlib.util.spec_from_file_location('_recovered_'+package.replace('-', '_'), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def adapt_coordinator_diagnostic(text):
    # recovery-v1 reports zero/mismatched/stale generations together. They all
    # remain rejected. Do not pretend this is the old coordinator's stale enum.
    old = 'result==Result::stale_sample?AdmissionDecision::sample_stale:AdmissionDecision::sample_wait'
    new = 'result==Result::invalid_generation?AdmissionDecision::sample_invalid:AdmissionDecision::sample_wait'
    require(text.count(old) == 1, 'coordinator diagnostic anchor')
    return text.replace(old, new, 1)

@contextmanager
def replace_function(module, name, function):
    """Bind verified new bases only in this Python process; never change a file."""
    original = getattr(module, name)
    setattr(module, name, function)
    try:
        yield
    finally:
        setattr(module, name, original)

def compose(baseline=BASELINE):
    pins = inputs(baseline)
    wait2 = load('visual-skip-wait-v2', 'prepare_wait.py')
    game3 = load('visual-skip-game-admission-v3', 'prepare_game_admission.py')
    v4 = wait2.v4
    v6 = game3.v6
    for name, digest in v4.PINS.items():
        require(sha((SOURCE/name).read_bytes()) == digest, 'original runtime identity: '+name)
    require(sha(BOOT.read_bytes()) == v6.BOOT_SHA, 'original BOOT identity')
    require(sha((GENERATED/'SLPS_025.30_dispatch.c').read_bytes()) == v6.DISPATCH_SHA, 'original dispatch identity')
    for shard, digest in v6.PINS.items():
        name = f'SLPS_025.30_full_{shard}.c'
        require(sha((GENERATED/name).read_bytes()) == digest, 'original shard identity: '+name)
        require(v6.strip_insertions((baseline/'game'/name).read_text()) == (GENERATED/name).read_text(), 'baseline original restoration: '+name)

    def runtime_base(source):
        require(source.resolve() == SOURCE.resolve(), 'unexpected runtime base')
        out = {}
        for name in pins['baseline_outputs']:
            if name.startswith('runtime/'):
                leaf = Path(name).name
                sub = 'include' if leaf.endswith('.h') else 'src'
                out['runtime/'+sub+'/'+leaf] = (baseline/name).read_bytes()
        # Saved wait-v1 transforms this build-list anchor. It is metadata only:
        # the resulting runtime.cmake is deliberately not emitted or installed.
        cmake = (SOURCE/'runtime/runtime.cmake').read_text()
        out['runtime/runtime.cmake'] = v4.once(cmake,
            'set(PSXRECOMP_RUNTIME_SOURCES\n    ${PSXRECOMP_ROOT}/runtime/src/main.cpp\n',
            'set(PSXRECOMP_RUNTIME_SOURCES\n    ${PSXRECOMP_ROOT}/runtime/src/main.cpp\n'
            '    ${PSXRECOMP_ROOT}/runtime/src/srw_visual_skip_scope.cpp\n').encode()
        return out

    game_base = {Path(name).name:(baseline/name).read_bytes()
                 for name in pins['baseline_outputs'] if name.startswith('game/')}
    def title_base(generated, boot):
        require(generated.resolve() == GENERATED.resolve() and boot.resolve() == BOOT.resolve(), 'unexpected title base')
        # The verified baseline contains all sixteen original v6 notifications.
        return dict(game_base), {'base_schema':'srw-ps1-visual-skip-recovery-v1', 'sites':v6.SITES}

    # This is an explicit new composition, not a historical coordinator recovery.
    # All transitive original runtime, BOOT, shard and authored checks still run.
    with replace_function(v4, 'prepare', runtime_base):
        runtime = wait2.prepare(SOURCE, BOOT, GENERATED)
    with replace_function(v6, 'prepare', title_base):
        game, game_meta = game3.prepare(GENERATED, BOOT)
    game['srw_visual_title_decoder.cpp'] = adapt_coordinator_diagnostic(game['srw_visual_title_decoder.cpp'].decode()).encode()
    output = {'game/'+name:data for name, data in game.items()}
    for name, data in runtime.items():
        if name == 'runtime/runtime.cmake':
            continue
        dest = 'game/'+Path(name).name if name.startswith('generated/') else 'runtime/'+Path(name).name
        require(dest not in output, 'colliding output')
        output[dest] = data

    patched = output['game/SLPS_025.30_full_172.c'].decode()
    restored = patched.replace('#include "wait_runtime.h" /* SRW scoped native wait origin */\n', '')
    for pc in ['800FD010', '800FD058']:
        restored = restored.replace(f'srw_visual_wait_check_native(cpu, 0x{pc}u); /* SRW native wait origin */', f'psx_check_interrupts_at(cpu, 0x{pc}u);')
    require(restored == (GENERATED/'SLPS_025.30_full_172.c').read_text(), 'shard172 original restoration')
    for shard in v6.PINS:
        n = f'game/SLPS_025.30_full_{shard}.c'
        require(output[n] == (baseline/n).read_bytes(), 'title shard unexpectedly changed')
    for n in ['runtime/srw_visual_skip_scope.cpp', 'runtime/visual_skip_scope.h', 'game/visual_skip_scope.h']:
        require(output[n] == (baseline/n).read_bytes(), 'new coordinator unexpectedly changed')
    changed = sorted(n for n in output if n in pins['baseline_outputs'] and sha(output[n]) != pins['baseline_outputs'][n])
    added = sorted(set(output)-set(pins['baseline_outputs']))
    meta = {'schema':'srw-ps1-wait-recovery-v1', 'historical_coordinator_reproduced':False,
        'new_coordinator_pins':pins['new_coordinator_pins'], 'input_manifest_sha256':PINS_SHA,
        'baseline_manifest_sha256':pins['baseline_manifest_sha256'], 'saved_commit':pins['saved_commit'],
        'runtime_input_pins':dict(v4.PINS, **wait2.base.base.wait.PINS),
        'boot_sha256':v6.BOOT_SHA, 'dispatch_sha256':v6.DISPATCH_SHA,
        'wait_shard_sha256':wait2.base.base.wait.SHARD_SHA,
        'wait_signature_sha256':wait2.base.base.wait.WAIT_SHA,
        'game_input_pins':v6.PINS, 'original_guest_bytes_recoverable':True,
        'primary_result_required':3, 'secondary_result_allowlist':[0,2,6],
        'coordinator_diagnostic_adaptation':{'invalid_generation':'sample_invalid', 'sample_stale':'unused', 'acceptance_or_state_changes':False},
        'sfc_dependencies':[], 'runtime_built':False, 'guest_executed':False,
        'changed_from_baseline':changed, 'added_to_baseline':added,
        'outputs':{n:sha(b) for n,b in sorted(output.items())}}
    inputs(baseline)
    return output, meta, wait2, game3

def materialize(output, baseline=BASELINE):
    output = output.absolute()
    private = (ROOT/'private').resolve()
    require(output == output.resolve() and private in output.parents and not output.exists(), 'new absent private output required')
    for protected in [baseline.resolve(), SOURCE.resolve(), GENERATED.resolve()]:
        require(protected != output and protected not in output.parents and output not in protected.parents, 'protected input/output overlap')
    data, manifest, _, _ = compose(baseline)
    output.mkdir(parents=True)
    for name, content in data.items():
        p = output/name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
        require(sha(p.read_bytes()) == manifest['outputs'][name], 'output readback: '+name)
    (output/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    inputs(baseline)
    return manifest

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = materialize(args.output)
    print(json.dumps({'schema':result['schema'], 'outputs':len(result['outputs']), 'guest_executed':False}))

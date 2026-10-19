#!/usr/bin/env python3
"""Host-only recovery tests; all generated fixtures live below new private output."""
from pathlib import Path
import argparse, importlib.util, json, os, re, subprocess, sys, types
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('recovery', HERE/'prepare.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)

def saved_fixture(package, output, prepare_proxy, filename='test_prepare.py'):
    source = p.ROOT/'public'/package/filename
    code = source.read_text()
    anchor = "build=HERE/'.build'"
    p.require(code.count(anchor) == 1, 'fixture output anchor')
    code = code.replace(anchor, 'build=PRIVATE_FIXTURE_OUTPUT', 1)
    space = {'__name__':'_saved_fixture', '__file__':str(source),
             'PRIVATE_FIXTURE_OUTPUT':output}
    exec(compile(code, str(source), 'exec'), space)
    space['p'] = prepare_proxy
    space['fixtures']()

def main(output):
    p.require(output.is_absolute() and output == output.resolve() and (p.ROOT/'private').resolve() in output.parents, 'private output required')
    manifest = p.materialize(output)
    data, again, wait2, game3 = p.compose()
    p.require(manifest == again, 'deterministic recovery manifest')
    test = output/'host-tests'
    test.mkdir()
    runtime = {('generated/'+Path(n).name if n.startswith('game/') else
                'runtime/'+('include' if n.endswith('.h') else 'src')+'/'+Path(n).name):b
               for n,b in data.items() if n.startswith('runtime/') or n.endswith('full_172.c')}
    title = {Path(n).name:b for n,b in data.items() if n.startswith('game/') and not n.endswith('full_172.c')}
    saved_fixture('visual-skip-wait-v2', test/'wait', types.SimpleNamespace(
        prepare=lambda *args:runtime, base=wait2.base))
    saved_fixture('visual-skip-game-admission-v3', test/'title', types.SimpleNamespace(
        prepare=lambda *args:(title, {})))
    # Retained source-level checks, using the actual prepared recovery outputs.
    original172 = (p.GENERATED/'SLPS_025.30_full_172.c').read_text()
    p.require(data['game/SLPS_025.30_full_172.c'].decode() == wait2.patch_shard(original172), 'native shard transform identity')
    original_title = (p.BASELINE/'game/srw_visual_title_decoder.cpp').read_text()
    p.require(data['game/srw_visual_title_decoder.cpp'].decode() == p.adapt_coordinator_diagnostic(game3.patch_decoder(original_title)), 'title transform identity')
    prior = game3.v2.patch_decoder(original_title)
    restored = data['game/srw_visual_title_decoder.cpp'].decode().replace('#include "ordinary_secondary_result.h"\n', '').replace(
        'ordinary_secondary_result(r.u(0x8013c108u,2))', 'r.u(0x8013c108u,2)==2')
    p.require(restored == p.adapt_coordinator_diagnostic(prior), 'only secondary predicate and disclosed diagnostic adaptation')
    for pattern in [r'r\.u\([^\n;]*?\)', r'r\.range\([^\n;]*?\)', r'g\[[^\]]+\]', r'c\.g\[[^\]]+\]']:
        p.require(re.findall(pattern, original_title) == re.findall(pattern, data['game/srw_visual_title_decoder.cpp'].decode()), 'unchanged title read order')
    wait = wait2.base.base.wait
    old_runtime = (wait.HERE/'wait_runtime.cpp').read_text()
    new_runtime = data['runtime/wait_runtime.cpp'].decode()
    p.require(old_runtime[old_runtime.index('    busy=true;'):] == new_runtime[new_runtime.index('    busy=true;'):], 'unchanged final wait mutations')
    for pattern in [r'word\(ram,[^\n;]*?\)', r'snapshot\(\*cpu\)', r'srw_visual_wait_plain_word\([^\n;]*?\)', r'srw_visual_wait_internal_distance\(\)']:
        p.require(re.findall(pattern,old_runtime) == re.findall(pattern,new_runtime), 'unchanged wait read sites')
    # Fail-closed path checks do not alter any protected input.
    for invalid in [output, p.ROOT/'public/rejected-wait-output', p.BASELINE/'rejected-output', p.SOURCE/'rejected-output', p.GENERATED/'rejected-output']:
        try:
            p.materialize(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid output accepted')
    bad = test/'bad-baseline'
    bad.mkdir()
    (bad/'manifest.json').write_text('{}\n')
    try:
        p.compose(bad)
    except ValueError:
        pass
    else:
        raise AssertionError('unapproved baseline accepted')

    include = p.SOURCE/'runtime/include'
    host = p.ROOT/'public/visual-skip-runtime-v4'
    wd = test/'wait'
    td = test/'title'
    modes = {'o0':['-O0'], 'o2':['-O2'], 'ndebug':['-O2','-DNDEBUG'],
             'ubsan':['-O1','-g','-fsanitize=undefined','-fno-sanitize-recover=all'],
             'asan':['-O1','-g','-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer','-no-pie']}
    env = os.environ.copy()
    env.pop('PSX_SRW_VISUAL_SCOPE_AUDIT', None)
    env['ASAN_OPTIONS'] = 'detect_leaks=0'
    common = ['-Wall','-Wextra','-Werror','-Wpedantic']
    results = []
    for mode, flags in modes.items():
        cases = [
            ('wait', [os.environ.get('CXX','g++'),'-std=c++17',*common,*flags,'-DPSX_ENABLE_BLOCK_CYCLES',
                '-I'+str(wd),'-I'+str(host),'-I'+str(include),str(wd/'wait_plan.cpp'),str(wd/'test_wait_runtime.cpp')]),
            ('irq', [os.environ.get('CC','gcc'),'-std=c11',*common,*flags,'-I'+str(wait2.HERE),str(wait2.HERE/'test_irq_wrapper.c')])]
        for binding in ['decoder','bridge']:
            command = [os.environ.get('CXX','g++'),'-std=c++17',*common,*flags,
                '-I'+str(td),'-I'+str(output/'runtime'),'-I'+str(host),'-I'+str(include),
                str(td/'srw_visual_title_decoder.cpp'),str(output/'runtime/srw_visual_skip_scope.cpp'),str(td/'test_title_decoder.cpp')]
            if binding == 'bridge':
                command += ['-DSRW_TEST_RUNTIME_BRIDGE',str(td/'srw_visual_runtime_bridge.cpp')]
            cases.append((binding,command))
        for name, command in cases:
            binary = test/(name+'-'+mode)
            subprocess.run(command+['-o',str(binary)], check=True, env=env, cwd=test)
            run = subprocess.run([str(binary)], check=True, env=env, cwd=test, capture_output=True, text=True)
            p.require(not run.stderr, 'unexpected host test diagnostics')
            results.append({'suite':name,'mode':mode,'result':run.stdout.strip()})
            print(name, mode, run.stdout.strip(), flush=True)
    # Only fixed counter vocabularies, exact opt-in; fixture output stays private.
    audit_results = {}
    for name in ['wait','bridge']:
        for value in ['1','0','01']:
            audit = subprocess.run([str(test/(name+'-o2'))], check=True, capture_output=True, text=True,
                                   env={**env,'PSX_SRW_VISUAL_SCOPE_AUDIT':value}, cwd=test)
            if value != '1':
                p.require(not audit.stderr, 'audit must require exact opt-in')
            else:
                lines = audit.stderr.splitlines()
                p.require(bool(lines), 'missing enabled host counters')
                if name == 'wait':
                    names = re.findall(r'"([a-z_]+)"', new_runtime.split('constexpr const char* wait_names[]={')[1].split('};')[0])
                    plans = re.findall(r'"([a-z_]+)"', new_runtime.split('constexpr const char* plan_names[]={')[1].split('};')[0])
                    grammar = r'\[srw-visual-wait\] applications=\d+|\[srw-visual-wait-decisions\]'+''.join(' '+n+r'=\d+' for n in names)+''.join(' plan_'+n+r'=\d+' for n in plans)
                else:
                    labels = re.findall(r'"([a-z_]+)"', (td/'admission_counts.h').read_text())
                    grammar = r'\[srw-visual-title\]'+''.join(' '+n+r'=\d+' for n in labels)
                p.require(all(re.fullmatch(grammar,line) for line in lines), 'unexpected audit data')
            audit_results[name+'-'+value] = 'pass'
    p.inputs()
    for n,h in manifest['outputs'].items():
        p.require(p.sha((output/n).read_bytes()) == h, 'prepared input changed during tests')
    report = {'schema':'srw-ps1-wait-recovery-host-validation-v1','guest_executed':False,'runtime_built':False,
              'source_roundtrips':'pass','output_rejections':'pass','preserved_inputs':'pass',
              'prepared_manifest_sha256':p.sha((output/'manifest.json').read_bytes()),
              'tests':results,'audit':audit_results}
    (output/'host-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS source identity, output scope, original restoration, host tests; no game execution', flush=True)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    main(parser.parse_args().output.absolute())

# SPDX-License-Identifier: MIT
"""Verify saved narrow-scope evidence, not a replacement for emulator reruns."""
import hashlib, json, pathlib, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent

def read(path):
    return json.loads((ROOT / path).read_text())

def main():
    sfc = read('sfc/evidence.json')
    ps1 = read('ps1/rule-evidence.json')
    assert sfc['rom_sha256'] == '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
    assert ps1['exe_sha256'] == 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
    assert sfc['header']['mirrored_sum'] == sfc['header']['checksum']
    upgrades = read('sfc/bsnes_results.json')
    assert upgrades['case_count'] == 35 and len(upgrades['cases']) == 35
    assert all(upgrades['routine_spans_unchanged'].values())
    assert all(c['passed'] for c in upgrades['cases'])
    core = read('sfc/core-runtime/bsnes_results.json')
    assert core['case_count'] == core['passed'] == len(core['cases']) == 36
    assert all(c['passed'] for c in core['cases'])
    assert all(v['unchanged'] for v in core['spans'].values())
    for folder, count in [('counter-ai',34),('name-mapping',25),('spirit-hit',46),('level-display',8)]:
        extra = read(f'sfc/{folder}/bsnes_results.json')
        assert extra['case_count'] == extra['passed'] == len(extra['cases']) == count
        assert all(c['passed'] for c in extra['cases'])
        assert all(v['unchanged'] for v in extra['spans'].values())
    flag = read('integration/ps1-flag68-runtime/results/runtime.json')
    assert flag['all_pass'] and len(flag['cases']) == 6 and all(c['pass'] for c in flag['cases'])
    assert read('integration/ps1-flag68-runtime/results/probe-manifest.json')['original_payload_unchanged']
    entry_root = ROOT/'ps1/flag68-entry'
    subprocess.run([sys.executable,str(entry_root/'scripts/verify_runtime.py'),
        str(entry_root/'runtime/results')],check=True,stdout=subprocess.DEVNULL)
    level_root = ROOT/'ps1/level-display'
    subprocess.run([sys.executable,str(level_root/'scripts/verify_runtime.py'),
        str(level_root/'runtime/results')],check=True,stdout=subprocess.DEVNULL)
    policy_root = ROOT/'ps1/counter-policy'
    subprocess.run([sys.executable,str(policy_root/'scripts/verify_runtime.py'),
        str(policy_root/'runtime/results/runtime.json')],check=True,stdout=subprocess.DEVNULL)
    counter_root = ROOT/'ps1/counter-action'
    subprocess.run([sys.executable,str(counter_root/'scripts/verify_runtime.py'),
        str(counter_root/'runtime/results/runtime.json')],check=True,stdout=subprocess.DEVNULL)
    counter_integrity = read('ps1/counter-action/runtime/results/source-integrity.json')
    assert counter_integrity['original_payload_unchanged']
    weapons = read('integration/weapon-hit-encoding/evidence.json')
    assert len(weapons['samples']) == 3 and all(c['selected_weapon_terms_equal'] for c in weapons['samples'])
    assert len(weapons['instruction_gates']) == 21 and all(c['matches'] for c in weapons['instruction_gates'])
    hit = read('sfc/hit-resolution/bsnes_results.json')
    assert hit['case_count'] == hit['passed'] == len(hit['cases']) == 240
    assert all(v['unchanged'] for v in hit['spans'].values())
    assert all(c['passed'] for c in hit['cases'])
    for name, count in [('helper', 54), ('terrain', 100)]:
        base = f'integration/ps1-{name}-runtime/'
        runtime, run = read(base+'results/runtime.json'), read(base+'results/run.json')
        assert runtime['all_pass'] and len(runtime['cases']) == count
        assert all(c['pass'] for c in runtime['cases'])
        assert run['returncode'] == 0 and not run['timed_out'] and not run['retail_bios_used']
        assert not run['original_file_modified']
        assert read(base+'results/probe-manifest.json')['source_sha256'] == ps1['exe_sha256']
    scheduler_base = 'integration/ps1-hit-scheduler-runtime/'
    scheduler = read(scheduler_base+'results/runtime.json')
    assert scheduler['cases'] == scheduler['passed'] == 128 and scheduler['all_pass']
    assert scheduler['random_return_count'] == 562
    assert scheduler['history_range_calls_without_random'] == 61
    integrity = read(scheduler_base+'results/source-integrity.json')
    assert integrity['original_payload_unchanged'] and integrity['all_target_regions_unchanged']
    assert not integrity['rand_function_patched'] and not integrity['retail_game_entry_executed']
    with tempfile.TemporaryDirectory() as temp:
        replay = pathlib.Path(temp)/'scheduler.json'
        subprocess.run([sys.executable,str(ROOT/scheduler_base/'verify_observations.py'),
            str(ROOT/scheduler_base/'results/observed.json'),'--output',str(replay)],
            check=True,stdout=subprocess.DEVNULL)
        assert json.loads(replay.read_text()) == scheduler

        output = pathlib.Path(temp)/'comparison.json'
        subprocess.run([sys.executable,str(ROOT/'integration/compare_upgrades.py'),
            '--sfc-evidence',str(ROOT/'sfc/evidence.json'),
            '--ps1-evidence',str(ROOT/'ps1/rule-evidence.json'),
            '--output',str(output)], check=True, stdout=subprocess.DEVNULL)
        assert json.loads(output.read_text()) == read('integration/upgrade-comparison.json')
        named = pathlib.Path(temp)/'named.json'
        subprocess.run([sys.executable,str(ROOT/'integration/compare_named_units.py'),
            '--sfc-names',str(ROOT/'sfc/name-mapping/evidence.json'),
            '--ps1-names',str(ROOT/'ps1/name-mapping/name-evidence.json'),
            '--ps1-weapons',str(ROOT/'ps1/name-mapping/weapon-path-evidence.json'),
            '--upgrades',str(ROOT/'integration/upgrade-comparison.json'),
            '--output',str(named)],check=True,stdout=subprocess.DEVNULL)
        assert json.loads(named.read_text()) == read('integration/named-unit-comparison.json')
    ownership = read('ps1/result-ownership/runtime-results.json')
    assert ownership['case_count'] == len(ownership['cases']) == 7 and ownership['all_passed']
    assert ownership['numeric_field_checks'] == 175 and ownership['original_input_unchanged']
    assert not ownership['game_save_or_disc_loaded'] and not ownership['original_boot_entry_executed']
    assert read('ps1/result-ownership/reproduction-validation.json')['same_observation_json_bytes']
    lifetime = read('ps1/state-lifetime/validation.json')
    assert lifetime['span_gates'] == 14 and lifetime['independently_checked_intersections'] == 10
    assert lifetime['inputs_and_evidence_unchanged'] and not lifetime['phase_reuse_proven']
    memory = read('ps1/memory-layout/memory-layout-evidence.json')
    assert memory['startup_clear']['bytes'] == 137984
    assert memory['scenario_read']['initial_destination'] == '0x8019141c'
    assert memory['budget_conclusions']['proven_injection_span'] is None
    result = read('ps1/result-boundary/validation.json')
    assert result['semantic_address_audit']['effective_address_proofs'] == 17
    assert result['semantic_address_audit']['helper_unit_tests_passed']
    assert not result['runtime_execution']
    save = read('ps1/save-boundary/evidence.json')
    assert save['static_instruction_gates'] == 80 and len(save['lui_address_audit']) == 6
    assert save['direct_state_copy']['length'] == 0x10c and save['cpu_runtime_cases'] == 0
    assert save['additional_copies'][1]['length'] == 0xd98
    assert save['additional_copies'][1]['loop_length'] == 0xd90
    assert save['additional_copies'][1]['tail_length'] == 8
    loader = read('ps1/flag68-entry/loader-evidence.json')
    assert loader['destination']['initial_data_value'] == '0x8019141c'
    assert loader['correction']['actual_store_target'] == '0x8015bd40'
    common = (ROOT/'ps1/memory-layout/effective_address.py').read_bytes()
    for copy in ['ps1/result-boundary/effective_address.py','ps1/save-boundary/effective_address.py',
                 'ps1/flag68-entry/scripts/effective_address.py','ps1/state-lifetime/effective_address.py', 'ps1/first-scenario/effective_address.py']:
        assert (ROOT/copy).read_bytes() == common, copy
    phase = read('ps1/phase-trace/validation.json')
    assert phase['checks_passed'] and phase['successful_slices'] == 18
    assert len(phase['snapshot_links']) == 17 and phase['boundary_range_hash_equalities'] == 147
    assert phase['gpu_transfer']['gap_overlap_bytes'] == 16768
    assert phase['load_entry_order'] == ['load_read', 'unpack', 'scenario_read']
    assert phase['game_save_card1_changed']
    assert phase['save_after_vs_load_after_matching_fixed_slices'] == ['state_head_0x10c', 'state_rows_0x534']
    with tempfile.TemporaryDirectory() as temp:
        replay = pathlib.Path(temp)/'phase-validation.json'
        subprocess.run([sys.executable, str(ROOT/'ps1/phase-trace/validate_evidence.py'),
            '--output', str(replay)], check=True, stdout=subprocess.DEVNULL)
        assert json.loads(replay.read_text()) == phase
    with tempfile.TemporaryDirectory() as temp:
        replay = pathlib.Path(temp)/'first-scene.json'
        cmd = [sys.executable, '-B', str(ROOT/'integration/first-scenario/compare_scene.py')]
        for role, name in [('sfc','sfc/first-scenario/evidence.json'),
                           ('ps1','ps1/first-scenario/scene-evidence.json'),
                           ('map','ps1/first-scenario/map-header-evidence.json'),
                           ('trace','ps1/first-scenario/trace-correlation.json')]:
            cmd += ['--'+role, str(ROOT/name)]
        subprocess.run(cmd+['--output',str(replay)],check=True,stdout=subprocess.DEVNULL)
        assert json.loads(replay.read_text()) == read('integration/first-scenario/comparison.json')
        subprocess.run([sys.executable, '-B', str(ROOT/'ps1/first-scenario/correlate_trace.py'),
            str(ROOT/'ps1/phase-trace/evidence-runs'), '--output',str(replay)],check=True,stdout=subprocess.DEVNULL)
        assert json.loads(replay.read_text()) == read('ps1/first-scenario/trace-correlation.json')
    with tempfile.TemporaryDirectory() as temp:
        replay = pathlib.Path(temp)/'battle-validation.json'
        subprocess.run([sys.executable, '-B', str(ROOT/'ps1/battle-handoff/verify_public_evidence.py'),
            str(ROOT/'ps1/battle-handoff'), '--output', str(replay)], check=True, stdout=subprocess.DEVNULL)
        assert json.loads(replay.read_text()) == read('ps1/battle-handoff/public-validation.json')
    subprocess.run([sys.executable, '-B', str(ROOT/'integration/combat-port/verify_saved.py')], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, '-B', str(ROOT/'integration/combat-boundary/verify_saved.py')], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, '-B', str(ROOT/'integration/weapon-upgrade/verify_saved.py')], check=True, stdout=subprocess.DEVNULL)
    for line in (ROOT/'SHA256SUMS').read_text().splitlines():
        sha, path = line.split('  ',1)
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest() == sha, path
    print('PASS: saved result integrity, 501 bounded SFC bsnes + 973 bounded PS1 Redux cases (688 prior, 94 native final slices, 183 experimental SFC final arithmetic, 8 weapon purchase/VM contracts); upgrade/name comparisons and scheduler replay regenerated.')
    print('Natural-disc observation: first-map control and one fresh-card save/continue; 18 slices are not extra bounded CPU cases.')
    print('Representative scene: three named declarations and saved writer correlation replay; no new game execution.')
    print('Natural battle: one ordinary action/counteraction; 2 enqueues, 42 display steps and 2 raw HP commits, after presentation.')
    print('Experimental components: prior core/HP flow plus separate SFC final candidate; 77 source-CPU rows / 70 final-input projections match. No natural integration or modified save/load.')
    print('Live read-only input: native336/326 reconstructed; approved weapon-upgrade exclusion yields prepared SFC core325/357, hit99/86. Full final status/RNG integration remains unproved.')
    print('Weapon purchase/VM: 8 artificial cases, 9 return checkpoints and 2 machine-input observations; no natural UI or complete upgrade removal.')
    print('Scope: distinct-scenario transitions, full-game compatibility and special battle paths remain untested.')

if __name__ == '__main__':
    main()

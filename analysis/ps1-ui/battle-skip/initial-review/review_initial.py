# SPDX-License-Identifier: MIT
"""Independent read-only review of the saved, paired square-input observation.

No emulator, installation, patching, or file writes. Use -B; output is JSON on stdout.
Only hashes and bounded numerical facts are emitted, never ROM/snapshot/image bytes.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

EXE_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
PCS = {'prompt_input_entry': 0x8006a72c, 'prompt_input_return': 0x8006ae70,
       'vm_handler_return': 0x80069af4, 'button_filter_entry': 0x8006b64c,
       'button_filter_return': 0x8006b7d0}
ZERO_POINTS = ['system_reset_entry', 'descriptor_initial_hp_copy',
               'descriptor_initial_maxhp_copy', 'calculation_store',
               'commit_damage_read', 'raw_index_read', 'raw_hp_store',
               'normal_enqueue_entry', 'enqueue_result1_decrement',
               'enqueue_result0_decrement', 'normal_queue_add',
               'normal_enqueue_return', 'display_step_entry',
               'display_queue_consume', 'display_hp_store', 'display_hp_floor',
               'kill_hp_zero', 'absorption_enqueue']
PADS = ['pad_raw_edge', 'pad_raw_held', 'pad_mapped_edge', 'pad_mapped_held']


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def read_json(path):
    return json.loads(path.read_text())


def ram_state(ram):
    need(len(ram) == 0x200000, 'RAM extent')
    def u8(a): return ram[a & 0x1fffff]
    def u16(a): return struct.unpack_from('<H', ram, a & 0x1fffff)[0]
    def u32(a): return struct.unpack_from('<I', ram, a & 0x1fffff)[0]
    out = {name: u32(a) for name, a in {
        'raw_pointer': 0x8013bd34, 'state_pointer': 0x8013bd3c,
        'side_flag': 0x80151450, 'script_parameter': 0x8013bf78,
        'opcode': 0x8013bf7c, 'loop_flags': 0x80155800,
        'other_flags': 0x80156cb8}.items()}
    out.update({name: u16(a) for name, a in {
        'queue': 0x80157428, 'pad_raw_edge': 0x801557e2,
        'pad_raw_held': 0x801557e4, 'pad_mapped_edge': 0x801557f2,
        'pad_mapped_held': 0x801557f4, 'synthetic_input': 0x8013c06c,
        'raw_hp0': 0x8019ad4c, 'raw_hp1': 0x8019aed2}.items()})
    out.update({name: u8(a) for name, a in {
        'queue_n': 0x8015742e, 'queue_done': 0x80157431,
        'menu_id': 0x8013c12c}.items()})
    out['menu_row'] = u8(0x80156168 + out['menu_id'])
    out['semantic_choice'] = u8(0x80152660 + out['menu_row'])
    out['selector'] = u8(out['state_pointer'] + 0x12)
    for side, p in [(0, 0x8013c110), (1, 0x8013c108)]:
        out['result' + str(side)] = dict(base=p, flags=u16(p), d2=u16(p+2),
                                       d4=u16(p+4), tail=u16(p+6))
    out['descriptor_hp'] = {f'{p:08x}': dict(hp=u16(p+14), max_hp=u16(p+16))
                            for p in [0x8015a428, 0x801557c0, 0x8015d948, 0x80156278]}
    return out


def audit_events(events, name, initial, final):
    square = name == 'square-once'
    need(name in ['no-input', 'square-once'], 'Unknown run')
    need(bool(events), 'Empty event stream')
    need([e.get('seq') for e in events] == list(range(1, len(events)+1)), 'Sequence coverage')
    frames = [e.get('frame') for e in events]
    need(all(type(x) is int and 0 <= x <= 120 for x in frames), 'Frame domain')
    need(frames == sorted(frames), 'Frame order')
    cycles = [e['cycles'] for e in events]
    need(cycles == sorted(cycles), 'Cycle order')
    expected_kinds = dict(observer_armed=1, snapshot_restored=1, raw_watch_contract=1,
                          point=364 if square else 360, sample=4, slice_complete=1)
    if square: expected_kinds['controller'] = 2
    need(dict(Counter(e['kind'] for e in events)) == expected_kinds, 'Event enum or counts')
    need([e['kind'] for e in events[:3]] == ['observer_armed', 'snapshot_restored', 'raw_watch_contract'], 'Lifecycle start')
    need(frames[:3] == [0, 0, 0] and events[0]['snapshot_required'] is True, 'Restore boundary')
    need(events[1]['state'] == initial['state'] and initial['frame'] == 0, 'Initial capture')
    raw = events[2]
    need([raw[k] for k in ['base', 'rows', 'stride', 'hp_offset']] == [0x8019ac28, 256, 30, 22], 'Raw watch contract')
    terminal = events[-1]
    need(terminal['kind'] == 'slice_complete' and terminal['frame'] == 120, 'Terminal frame')
    need(terminal['writes'] == 0 and terminal['pending_after'] == {}, 'Terminal write coverage')
    need(final['frame'] == 120 and final['state'] == terminal['state'], 'Final capture')
    need(initial['state'] == final['state'], 'Persistent observed state changed')
    points = [e for e in events if e['kind'] == 'point']
    counts = Counter(e['label'] for e in points)
    expected_counts = dict(prompt_input_entry=120, prompt_input_return=120,
                           vm_handler_return=122 if square else 120)
    if square: expected_counts.update(button_filter_entry=1, button_filter_return=1)
    need(dict(counts) == expected_counts and terminal['point_counts'] == expected_counts, 'Point coverage')
    need(all(e['pc'] == PCS.get(e['label']) for e in points), 'Point PC')
    for label in ['prompt_input_entry', 'prompt_input_return']:
        selected = [e for e in points if e['label'] == label]
        need([e['frame'] for e in selected] == list(range(120)), 'Per-frame prompt coverage')
        need(all(e['state']['script_parameter'] == 0x80011d56 for e in selected), 'Prompt pointer')
    need([e['frame'] for e in events if e['kind'] == 'sample'] == [30, 60, 90, 120], 'Sample coverage')
    actions = [(e['frame'], e['button'], e['down']) for e in events if e['kind'] == 'controller']
    need(actions == ([(30, 'SQUARE', True), (32, 'SQUARE', False)] if square else []), 'Controller action')
    for e in points:
        s = e['state']; f = e['frame']
        need((s['menu_id'], s['menu_row'], s['semantic_choice'], s['raw_hp0'], s['raw_hp1']) == (11, 0, 0, 900, 800), 'Context or HP')
        need(s['result0'] == initial['state']['result0'] and s['result1'] == initial['state']['result1'], 'Results changed')
        expected_pad = ([128]*4 if f == 30 else [0, 128, 0, 128] if f == 31 else [0]*4) if square else [0]*4
        need([s[k] for k in PADS] == expected_pad, 'Observed input mask/timing')
        if e['label'] == 'prompt_input_return':
            need(e['gpr']['v0'] == (0x5006 if square and f == 30 else 0), 'Prompt return')
    vm = [e for e in points if e['label'] == 'vm_handler_return']
    expected_vm = []
    for f in range(120):
        expected_vm += ([(f, 0x80011d56, 0x5006), (f, 0x80011da8, 0x5007), (f, 0x80011d53, 0xd002)]
                        if square and f == 30 else [(f, 0x80011d56, 0)])
    need([(e['frame'], e['state']['script_parameter'], e['gpr']['v0']) for e in vm] == expected_vm, 'VM route')
    if square:
        p = next(e for e in points if e['label'] == 'button_filter_return')
        need(p['frame'] == 30 and p['gpr']['v0'] == 7, 'Filter pre-delay-slot return')
    return dict(event_count=len(events), frames=120, point_counts=dict(counts),
                absent_monitored_points={k: 0 for k in ZERO_POINTS}, writes=0,
                completion_frame=120, state_matches_capture_boundaries=True,
                route_and_input_timing_match=True)


def audit_static(exe, ram):
    need(hashlib.sha256(exe).hexdigest() == EXE_SHA, 'Original executable hash')
    load = struct.unpack_from('<I', exe, 0x18)[0]
    def word(a): return struct.unpack_from('<I', exe, a-load+0x800)[0]
    def byte(a): return exe[a-load+0x800]
    def half(a): return struct.unpack_from('<h', exe, a-load+0x800)[0]
    def fields(a):
        w = word(a)
        return dict(op=w>>26, rs=(w>>21)&31, rt=(w>>16)&31, rd=(w>>11)&31, sh=(w>>6)&31, fn=w&63, im=w&65535)
    gates = {
        0x80054a1c: dict(op=36, rs=12, rt=2, im=2),
        0x80054a24: dict(op=0, rs=0, rt=2, rd=2, sh=8, fn=0),
        0x80054a2c: dict(op=36, rs=12, rt=4, im=3),
        0x80054a34: dict(op=0, rs=2, rt=4, rd=2, fn=33),
        0x80054a98: dict(op=15, rt=3, im=0x8016),
        0x80054a9c: dict(op=9, rs=3, rt=3, im=0xd6e0),
        0x80054aa0: dict(op=0, rt=9, rd=2, sh=5, fn=0),
        0x80054b24: dict(op=36, rs=6, rt=3, im=0),
        0x80054b34: dict(op=40, rs=6, rt=2, im=0),
        0x80054b7c: dict(op=40, rs=6, rt=3, im=0),
        0x80054b80: dict(op=9, rs=6, rt=6, im=1),
        0x8006a754: dict(op=4, rs=3, rt=0, im=12),
        0x8006a78c: dict(op=37, rs=2, rt=19, im=0x57f2),
        0x8006a7ac: dict(op=12, rs=16, rt=2, im=0x20),
        0x8006a7c0: dict(op=12, rs=16, rt=2, im=0x40),
        0x8006a7cc: dict(op=12, rs=3, rt=2, im=0x94),
        0x8006a7d4: dict(op=9, rs=0, rt=2, im=0x5006),
        0x80069c00: dict(op=12, rs=3, rt=2, im=0xfff),
        0x80069c08: dict(op=0, rs=4, rt=2, rd=4, fn=33),
        0x80069c10: dict(op=36, rs=4, rt=3, im=1),
        0x80069c14: dict(op=36, rs=4, rt=2, im=0),
        0x80069c20: dict(op=0, rt=2, rd=2, sh=16, fn=0),
        0x80069c24: dict(op=0, rt=2, rd=2, sh=16, fn=3),
        0x80069c28: dict(op=0, rs=4, rt=2, rd=4, fn=33),
        0x8006b6f4: dict(op=12, rs=4, rt=2, im=0x1000),
        0x8006b700: dict(op=12, rs=4, rt=2, im=0x4000),
        0x8006b7d0: dict(op=0, rs=31, fn=8),
        0x8006b7d4: dict(op=13, rs=2, rt=2, im=0x5000),
    }
    for a, expected in gates.items():
        got = fields(a)
        need(all(got[k] == v for k, v in expected.items()), 'Independent instruction gate')
        need(ram[a&0x1fffff:(a&0x1fffff)+4] == exe[a-load+0x800:a-load+0x804], 'RAM instruction differs from original')
    need(all(struct.unpack_from('<H', ram, 0x156010+2*i)[0] == (0xffff ^ (1<<i)) for i in range(16)), 'Remap not identity')
    need([byte(a) for a in [0x80011d55, 0x80011d57, 0x80011da7, 0x80011daa, 0x80011d52]] == [0x51, 0, 0x52, 0x20, 0x0a], 'Prompt script identity')
    need(0x80011d5c + half(0x80011d5c) == 0x80011da7, 'First relative branch')
    need(0x80011daf + half(0x80011daf) == 0x80011d52 and half(0x80011d53) == 1, 'Wait branch')
    need([word(0x80122770), word(0x80122774)] == [0x8009426c, 0x800957a8], 'Calculation/commit dispatch')
    need([byte(a) for a in [0x80011e4f, 0x80011e50, 0x80011eee, 0x80011eef]] == [0x89, 4, 0x89, 5], 'Calculation/commit script')
    need(byte(0x80011e61) == 5 and 0x80011e62 + half(0x80011e62) == 0x8001385e, 'Presentation-containing call')
    return dict(independent_instruction_gates=len(gates), identity_remap_entries=16,
                square_game_mask=128, circle_game_mask=32, signed_VM_branch_verified=True,
                filter_breakpoint_is_before_delay_slot=True,
                repeat_counter_addresses=['8015d6e7', '8015d707'],
                calculation_and_commit_distinct=True, safe_skip_join_not_established=True)


def audit(base, expected_manifest):
    target = base/'battle-skip/initial-inspection'
    manifest_path = target/'publication_manifest.json'
    need(sha(manifest_path) == expected_manifest, 'Frozen manifest mismatch')
    manifest = read_json(manifest_path)
    listed = [x['path'] for x in manifest['files']]
    expected_public = {'REPORT_ja.md', 'inspect_initial.py', 'test_inspect_initial.py',
                       'test_probe_validator.py', 'test_complete_probe_contract.py',
                       'evidence.json', 'run_battle.py', 'observe_battle.lua',
                       'summarize_probe.py', 'input-probe.json', 'sources.json', 'validation.json'}
    need(len(listed) == len(set(listed)) == 12 and set(listed) == expected_public, 'Publication allowlist')
    need(manifest['excludes'] == ['private/**'], 'Private exclusion')
    for x in manifest['files']:
        p = Path(x['path'])
        need(not p.is_absolute() and len(p.parts) == 1 and p.suffix in ['.py', '.lua', '.json', '.md'], 'Unsafe public path/type')
        f = target/p
        need(not f.is_symlink() and f.stat().st_size == x['size'] and sha(f) == x['sha256'], 'Allowlist hash/size')
        need('\x00' not in f.read_text(), 'Binary content in public candidate')
    origin = base/'battle-handoff/private/battle23-first-attack-prompt'
    source_paths = dict(cue=base/'private/inputs/disc/srw3.cue',
                        bin=base/'private/inputs/disc/srw3.bin',
                        bios=base/'private/tools/redux/squashfs-root/usr/share/pcsx-redux/resources/openbios.bin',
                        snapshot=origin/'final.snapshot', card1=origin/'new-card1.mcd', card2=origin/'new-card2.mcd')
    original_hashes = {k: sha(v) for k, v in source_paths.items()}
    app_hash = sha(base/'private/tools/redux/squashfs-root/AppRun')
    observer_hash = sha(target/'observe_battle.lua')
    sources = read_json(target/'sources.json')
    controller = sources['controller']
    need(controller['commit'] == '9272f4405b38affe1cf0a866691f43e628cb4a99'
         and controller['git_blob_sha'] == '948f11f170811a3ab79fdc2c7c349d19aa25e7dc'
         and controller['button_enum_source_verified'] == {'SQUARE': 15, 'CIRCLE': 13}
         and controller['enum_is_runtime_emitted'] is False, 'Tool source provenance')
    for prior in sources['prior_evidence']:
        if 'sha256' in prior:
            need(sha(base/prior['path']) == prior['sha256'], 'Prior evidence path/hash')
    need(sha(target/'run_battle.py') == sha(base/'battle-handoff/public/run_battle.py'), 'Runner changed')
    runs = {}; ram = {}; all_run_hashes = {}
    for name in ['no-input', 'square-once']:
        p = target/'private'/name
        files = list(p.glob('*')) + list((target/'private'/(name+'-inputs')).glob('*'))
        all_run_hashes.update({f: sha(f) for f in files if f.is_file()})
        m = read_json(p/'run.json')
        need(m['input_sha256'] == original_hashes and m['app_sha256'] == app_hash and m['observer_sha256'] == observer_hash, 'Run provenance')
        need(m['returncode'] == 0 and m['timed_out'] is False and m['inputs_unchanged'] is True and m['frames_bound'] == 120 and m['snapshot_restore'] is True, 'Run completion')
        actions = [] if name == 'no-input' else [dict(frame=30, button='SQUARE', down=True), dict(frame=32, button='SQUARE', down=False)]
        need(m['actions'] == actions, 'Manifest actions')
        for k, f in [('snapshot', 'final.snapshot'), ('card1', 'new-card1.mcd'), ('card2', 'new-card2.mcd')]:
            need(sha(target/'private'/(name+'-inputs')/f) == original_hashes[k], 'Input copy')
            if k != 'snapshot': need(sha(p/f) == original_hashes[k], 'Output card')
        initial = read_json(p/'initial.json'); final = read_json(p/'final.json')
        for stage, obj in [('initial', initial), ('final', final)]:
            raw = (p/(stage+'.ram')).read_bytes(); ram[(name, stage)] = raw
            need(ram_state(raw) == obj['state'], 'Observer vs independent RAM decode')
            need((obj['width'], obj['height'], obj['bpp']) == (320, 232, 0), 'Capture dimensions')
            need((p/(stage+'.pixels')).stat().st_size == 320*232*2, 'Capture length')
        events = [json.loads(x) for x in (p/'events.jsonl').read_text().splitlines()]
        runs[name] = audit_events(events, name, initial, final)
        runs[name]['state_matches_both_RAM_boundaries'] = True
        runs[name]['hashes'] = {f: sha(p/f) for f in ['run.json', 'events.jsonl', 'initial.ram', 'final.ram', 'initial.snapshot', 'initial.pixels', 'final.pixels']}
    for f in ['initial.ram', 'initial.snapshot', 'initial.pixels', 'final.pixels']:
        need(runs['no-input']['hashes'][f] == runs['square-once']['hashes'][f], 'Paired comparison')
    need(ram[('no-input', 'initial')] == (origin/'final.ram').read_bytes(), 'Restored original RAM')
    differences = [(i, a, b) for i, (a, b) in enumerate(zip(ram[('no-input', 'final')], ram[('square-once', 'final')])) if a != b]
    need(differences == [(0x15d6e7, 36, 30), (0x15d707, 36, 30)], 'Unexpected RAM difference')
    static = audit_static((base/'private/inputs/ps1-extracted/boot.exe').read_bytes(), ram[('no-input', 'initial')])
    need(original_hashes == {k: sha(v) for k, v in source_paths.items()}, 'Original changed during review')
    need(sha(base/'private/inputs/ps1-extracted/boot.exe') == EXE_SHA, 'Executable changed during review')
    need(sha(base/'private/tools/redux/squashfs-root/AppRun') == app_hash, 'Existing runtime changed during review')
    need(all(sha(p) == h for p, h in all_run_hashes.items()), 'Private observation changed during review')
    need(sha(manifest_path) == expected_manifest and all(sha(target/x['path']) == x['sha256'] for x in manifest['files']), 'Freeze changed during review')
    return dict(verdict='PASS for the one saved prompt and isolated short press; no skip implementation approval',
                producer_manifest_sha256=expected_manifest, public_files_verified=12,
                original_inputs_rehashed=original_hashes, private_observation_files_rehashed=len(all_run_hashes),
                protected_inputs_unchanged=True, new_emulator_runs=0, new_CPU_fixture_cases=0,
                square_and_no_input_from_same_snapshot=True, final_pixel_hashes_equal=True,
                full_RAM_difference_bytes=2,
                RAM_differences=[dict(address=f'{i+0x80000000:08x}', no_input=a, square_once=b) for i, a, b in differences],
                static=static, runs=runs)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('base', type=Path)
    p.add_argument('--producer-manifest-sha256', required=True)
    a = p.parse_args()
    print(json.dumps(audit(a.base.resolve(), a.producer_manifest_sha256), ensure_ascii=False, indent=2))

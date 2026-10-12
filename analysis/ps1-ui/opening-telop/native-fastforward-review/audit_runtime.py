#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Independent read-only audit of native opening fast-forward records.

Adapted from the earlier independent frozen-record audit, with native CPU and
installation obligations. No producer analysis routine is imported.

Reads pre-existing private records. Never starts a game or modifies any input.
Only own numerical/hash reports may be written; no game payload is exported.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import struct
import sys
from unittest.mock import patch

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
P = HERE.parent / 'native-fastforward'
LABELS = ('baseline-r1-held', 'candidate-r1-held', 'candidate-natural',
          'candidate-r1-toggle', 'baseline-start-conflict', 'candidate-start-conflict',
          'baseline-circle-conflict', 'candidate-circle-conflict')
BASE = 0x8018F060
ORIGINAL_VISUAL_SEQUENCE = 'd277e712d9ebf61acf18e99863f588e846c773361f6656ac1400a67bd994a2fb'
INTRO_DIALOG = '65df98376ed8e825ab788ffad1d15b24594a2bdd97ba92d1b899fb4db70449ce'
NATURAL_SIGNALS = [(119, 1), (1559, 2), (2399, 3), (3059, 4), (4319, 5), (5495, 7)]
SOURCE_NAMES = {'observer': 'observe.lua', 'runner': 'run_probe.py', 'contract': 'contract.py', 'builder': 'build_hook.py', 'loader': 'fixture_loader.lua'}


def need(value, description):
    if not value:
        raise ValueError(description)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def native_envelope(run, events, folder):
    from audit_callback import source, GP, START, END
    original, native, labels = source()
    need(run['native_sha256'] == sha(native) and run['native_labels'] == labels, 'Executed native code identity/labels')
    need(run['cpu_register_control'] == 'none', 'No observer CPU control')
    select = lambda kind: [e for e in events if e['kind'] == kind]
    installs = select('patch_applied')
    if run['start_method'] == 'natural_disc_boot':
        need(not installs and not select('snapshot_restored') and run['ram_installation'] == 'none'
             and run['snapshot_loaded'] is False and run['external_exe_loaded'] is False, 'No cold-boot injection')
    else:
        need(run['start_method'] == 'paused_original_snapshot_with_bounded_code_and_scenario_install', 'Snapshot provenance')
        need(len(installs) == 1 and len(select('snapshot_restored')) == 1, 'One snapshot and installation')
        install = installs[0]
        changed = sum(a != b for a, b in zip(original, native))
        need(install['frame'] == 0 and install['installation'] == 'paused_snapshot_copy'
             and install['cpu_register_writes'] == 0 and install['code_changed_bytes'] == changed
             and install['total_changed_bytes'] == changed + 6, 'Bounded native installation')
    entries, returns = select('native_entry'), select('native_return')
    updates, steps, renders = select('native_update_entry'), select('logical_step'), select('renderer_call')
    need(entries and [e['tick'] for e in entries] == list(range(1, len(entries) + 1)), 'Native entry coverage')
    need([e['tick'] for e in returns] == [e['tick'] for e in entries], 'Native return coverage')
    need(len(updates) == len(steps) and len(renders) == len(entries), 'Native observation cardinality')
    keys = {'s0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 'gp', 'sp', 's8', 'ra'}
    by_update, by_step = collections.defaultdict(list), collections.defaultdict(list)
    for e in updates: by_update[e['tick']].append(e)
    for e in steps: by_step[e['tick']].append(e)
    need(set(by_update) == set(by_step) == set(e['tick'] for e in entries), 'Native callback sets')
    for entry, returned, render in zip(entries, returns, renders):
        tick = entry['tick']; saved = entry['preserved']
        need(set(saved) == set(returned['preserved']) == keys, 'All preserved GPR coverage')
        need(saved == returned['preserved'] and saved['gp'] == GP, 'Preserved GPR/SP/RA and fixed engine GP')
        need(entry['cpu_pc'] == START and entry['sp'] == saved['sp'], 'Entry machine boundary')
        need(returned['cpu_pc'] == saved['ra'] and returned['sp'] == saved['sp'], 'Actual native return boundary')
        uu, ss = by_update[tick], by_step[tick]
        need(len(uu) == len(ss) and 1 <= len(ss) <= 2 and returned['update_entries'] == len(uu), 'Native reentry count')
        need([u['entry_index'] for u in uu] == list(range(1, len(uu) + 1)), 'Native inner entry order')
        chain = [entry]
        for i, (u, step) in enumerate(zip(uu, ss)):
            need(u['cpu_pc'] == labels['update_begin'], 'Real native update PC')
            need(u['saved_ra'] == saved['ra'] and u['saved_s2'] == saved['s2'], 'Live frame save slots')
            need(u['sp'] == step['sp'] == saved['sp'] - 32, 'Live native SP')
            need(u['used'] == step['native_used'] == (16 if i == 0 else 0xffffffff), 'Per-callback native iteration state')
            need((step['thread15_pc'] != 0x8016b928) is step['skip_active'], 'Thread15 active skip identity')
            chain += [u, step]
        need(render['cpu_pc'] == labels['render'] + 4 and render['sp'] == saved['sp'] - 32, 'Native renderer callsite')
        chain += [render, returned]
        need(all(a['seq'] < b['seq'] for a, b in zip(chain, chain[1:])), 'Entry/update/endpoint/render/return order')
    ram = (folder / 'final.ram').read_bytes()
    need(ram[START & 0x1fffff:END & 0x1fffff] == native, 'Native code survives execution unchanged')


def mask_cache(record):
    return record[:12] + bytes(10) + record[22:]


def inspect_run(label):
    need(label and all(c.isalnum() or c in '-_' for c in label), 'Run label')
    folder = P / 'private' / label
    run = json.loads((folder / 'run.json').read_text())
    mode, case = run['mode'], run['case']
    need(mode == 'candidate' and case in ('natural', 'r1-held', 'r1-toggle', 'start-conflict', 'circle-conflict'), 'Established native case')
    need(run['label'] == label and run['mode'] == mode and run['case'] == case, 'Run identity')
    need(run['returncode'] == 0 and not run['timed_out'] and run['inputs_unchanged'], 'Completed unchanged inputs')
    for role, name in SOURCE_NAMES.items():
        need(run['input_sha256'][role] == file_sha(P / name), 'Observed source identity')
    needed = {'logical.bin', 'objects.bin', 'draws.bin', 'flow.bin', 'events.jsonl',
              'visual.bin', 'initial.pixels', 'initial.json', 'final.pixels', 'final.json',
              'final.ram', 'card1.mcd', 'card2.mcd'}
    need(needed <= set(run['output_sha256']), 'Private evidence coverage')
    for name, digest in run['output_sha256'].items():
        need(Path(name).name == name and name not in ('.', '..'), 'Output name')
        need(file_sha(folder / name) == digest, 'Evidence integrity')
    for n in (1, 2):
        need(run['output_sha256'][f'card{n}.mcd'] == run['input_sha256'][f'card{n}'], 'Disposable card unchanged')
    events = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()]
    need([e['seq'] for e in events] == list(range(1, len(events) + 1)), 'Event sequence')
    for key in ('frame', 'tick', 'logical'):
        need(all(a[key] <= b[key] for a, b in zip(events, events[1:])), 'Monotone event ' + key)
    need(not any(e['kind'] == 'observer_error' for e in events), 'Observer errors')
    select = lambda k: [e for e in events if e['kind'] == k]
    native_envelope(run, events, folder)

    def one(kind, pred=lambda e: True):
        rows = [e for e in select(kind) if pred(e)]
        need(len(rows) == 1, 'Unique ' + kind)
        return rows[0]

    done = one('complete')
    need(done is events[-1] and done['reason'] == 'task15 cleared and 600 frames of episode introduction', 'Terminal completion')
    clear = one('task15_registration', lambda e: e['callback'] == 0)
    need((clear['ra'], clear['vm_argument'], clear['vm_depth']) == (0x800EF84C, BASE + 0x32B7, 2), 'Cleanup origin/VM stack')
    final_vm = (done['vm_argument'], done['vm_opcode'], done['vm_depth'], done['task15'])
    need(final_vm == (0x80016507, 0xD0, 4, 0x800E6080), 'Episode waiting boundary')
    need(done['frame'] >= clear['frame'] + 600 and done['pad_held'] == done['pad_pressed'] == 0, 'Observation and release')
    patch_event = one('patch_applied')
    need(patch_event['frame'] == 0 and patch_event['changed_bytes'] == 6 and done['patched'], 'Six byte RAM patch')
    steps, draw, frames = select('logical_step'), select('renderer_call'), select('frame_state')
    need([e['logical'] for e in steps] == list(range(1, len(steps) + 1)), 'Logical coverage')
    need([e['tick'] for e in draw] == list(range(1, clear['tick'] + 1)), 'One renderer per callback')
    need(len({e['frame'] for e in draw}) == len(draw), 'At most one renderer per Vsync')
    need([e['frame'] for e in frames] == list(range(1, done['frame'] + 1)), 'Frame coverage')
    groups = collections.defaultdict(list)
    for e in steps:
        need(e['cpu_pc'] == run['native_labels']['update_end'], 'Native endpoint PC')
        expected = (mode == 'candidate' and e['inner'] == 1 and e['pad_held'] & 8 != 0
                    and e['signal'] == 0 and not e['skip_active']
                    and (e['pad_held'] | e['pad_pressed']) & 0x820 == 0)
        need(type(e['skip_active']) is bool and e['extra_update'] is expected, 'Independent decision policy')
        groups[e['tick']].append(e)
    need(list(groups) == list(range(1, clear['tick'] + 1)), 'Logical and renderer callback sets')
    for event in draw:
        group = groups[event['tick']]
        need(1 <= len(group) <= 2 and [x['inner'] for x in group] == list(range(1, len(group) + 1)), 'Two-update bound')
        need(group[0]['extra_update'] == (len(group) == 2) and not group[-1]['extra_update'], 'Reentry count')
        need(event['logical'] == group[-1]['logical'] and group[-1]['seq'] < event['seq'], 'Endpoint then renderer')
        need(len({e['sp'] for e in group + [event]}) == 1, 'Same live stack frame')
        need(all(e['task15'] == 0x800E97AC for e in group + [event]), 'Opening callback identity')
    need(len({e['sp'] for e in steps}) == 1, 'Callback stack drift')
    need(done['draw_calls'] == len(draw) and done['logical_steps'] == len(steps), 'Final counters')
    logical_raw = (folder / 'logical.bin').read_bytes()
    width = 16 + 0xA2C
    need(len(logical_raw) == len(steps) * width, 'Logical byte coverage')
    states = []
    state_bytes = []
    for i, e in enumerate(steps):
        offset = i * width
        need(struct.unpack_from('<4I', logical_raw, offset) == tuple(e[k] for k in ('frame', 'tick', 'logical', 'inner')), 'Logical metadata')
        data = logical_raw[offset + 16:offset + width]
        need(struct.unpack_from('<I', data, 0xA28)[0] == e['signal'], 'Captured signal matches endpoint')
        need(struct.unpack_from('<h', data)[0] == 16, 'Established subVM thread count')
        need(struct.unpack_from('<I', data, 0xF4)[0] == e['thread15_pc'], 'Captured thread15 PC matches endpoint')
        states.append(sha(data)); state_bytes.append(data)
    raw = (folder / 'objects.bin').read_bytes()
    offset = 0; object_rows = []; objects = []; headers = []
    while offset < len(raw):
        need(offset + 8 <= len(raw), 'Partial object header')
        logical, count = struct.unpack_from('<II', raw, offset); offset += 8
        need(logical == len(objects) + 1 and count <= 256, 'Object row identity')
        need(offset + 128 + count * 48 <= len(raw), 'Truncated objects')
        header = raw[offset:offset + 128]; offset += 128
        rows = [raw[offset + i * 48:offset + (i + 1) * 48] for i in range(count)]
        offset += count * 48
        need(count == steps[logical - 1]['object_count'], 'Object event count')
        headers.append(header); object_rows.append(rows)
        objects.append(sha(header + b''.join(mask_cache(x) for x in rows)))
    need(len(objects) == len(steps), 'Object logical coverage')
    flow_raw = (folder / 'flow.bin').read_bytes()
    need(flow_raw and len(flow_raw) % 16 == 0, 'Flow record alignment')
    flow = list(struct.iter_unpack('<4I', flow_raw))
    fg = collections.defaultdict(list)
    for logical, thread, pointer, opcode in flow:
        need(1 <= logical <= len(steps) and 0 <= thread < 16 and opcode <= 0x19, 'Flow field bounds')
        fg[logical].append(thread)
    need(list(fg) == list(range(1, len(steps) + 1)), 'SubVM logical coverage')
    need(all(v == sorted(v) and set(v) == set(range(16)) for v in fg.values()), 'SubVM thread coverage/order')
    raw = (folder / 'draws.bin').read_bytes()
    need(raw and len(raw) % 64 == 0, 'Draw record alignment')
    dg = collections.defaultdict(list); draw_order = []; last_tick = 0
    shape_changes = {}; last_shape = {}
    for off in range(0, len(raw), 64):
        frame, tick, logical, index = struct.unpack_from('<4I', raw, off)
        record = raw[off + 16:off + 64]
        need(tick >= last_tick, 'Draw global order'); last_tick = tick
        dg[tick].append((frame, logical, index, record))
        shape = struct.unpack_from('<H', record, 22)[0]
        if last_shape.get(index) != shape:
            shape_changes.setdefault(index, []).append(shape); last_shape[index] = shape
    need(set(dg) <= set(groups), 'Draw callback bounds')
    for e in draw:
        rows = object_rows[e['logical'] - 1]
        expected = [i for i, record in enumerate(rows) if struct.unpack_from('<I', record)[0] & 0x8000 == 0]
        actual = dg[e['tick']]
        need([r[2] for r in actual] == expected, 'Draw active-object coverage/order')
        for frame, logical, index, record in actual:
            need(logical == e['logical'] and e['frame'] <= frame <= e['frame'] + 1, 'Draw logical/frame bounds')
            need(mask_cache(record) == mask_cache(rows[index]), 'Draw object state')
    raw = (folder / 'visual.bin').read_bytes(); width = 4 + 0xA2C
    need(len(raw) == clear['frame'] * width, 'Vsync visual coverage')
    need([struct.unpack_from('<I', raw, off)[0] for off in range(0, len(raw), width)] == list(range(1, clear['frame'] + 1)), 'Vsync visual order')
    writers, readers = select('signal_write'), select('signal_read')
    signals = [(e['logical'] + 1, e['signal']) for e in writers]
    need(signals == [(e['logical'], e['signal']) for e in readers], 'Signal preservation')
    need(sum(s == 7 for _, s in signals) == 1 and signals[-1] == (len(steps), 7), 'Final signal seven')
    for write, read in zip(writers, readers):
        endpoint = steps[write['logical']]
        need(write['seq'] < endpoint['seq'] < read['seq'] and not endpoint['extra_update'], 'Yield on signal')
    returns = select('case_return')
    need([e['clip'] for e in returns] == [s for _, s in signals if s in range(1, 7)], 'Main VM branch return coverage')
    for e in returns:
        need(e['branch_argument'] == BASE + 0x328A + 8 * (e['clip'] - 1) and e['vm_depth'] == 2, 'Main VM branch origin/depth')
    stop = one('voice_stop_handler'); stop_command = one('sound_enqueue', lambda e: e['command'] == 0x0E000000)
    next_callback = one('post_task15_registration', lambda e: e['callback'] == 0x800E6080)
    chain = (writers[-1], readers[-1], stop, stop_command, clear, next_callback, done)
    need(all(a['seq'] < b['seq'] for a, b in zip(chain, chain[1:])), 'Single ordered cleanup chain')
    need(not select('voice_handler') and done['voice_requests'] == 0, 'No narration handler')
    need(not any(e['command'] >> 24 == 13 for e in select('sound_enqueue') if e['seq'] < clear['seq']), 'No narration commands')
    hits = select('input_match'); controls = select('controller')
    need(len(controls) == len(run['actions']) and run['action_basis'] == 'frame', 'Controller coverage')
    for a, e in zip(run['actions'], controls):
        need((a['frame'], a['button'], a['down']) == (e['frame'], e['button'], e['down']), 'Controller schedule')
    need(done['input_hits'] == len(hits) == int(case.endswith('conflict')), 'Existing skip only')
    if hits:
        hit = hits[0]; expected_button = 0x800 if case.startswith('start') else 0x20
        need(hit['effective_input'] == expected_button and hit['mask'] == 0x820, 'Skip mapping')
        need(signals[-1][0] - (hit['logical'] + 1) == 64, 'Unaccelerated skip completion')
        need(all(e['skip_active'] and not e['extra_update'] for e in steps if e['seq'] > hit['seq']), 'Persistent skip priority')
    else:
        need(signals == NATURAL_SIGNALS and len(steps) == 5495, 'Natural signal sequence')
    extras = sum(e['extra_update'] for e in steps)
    need(extras == (len(steps) - len(draw)), 'Extra update arithmetic')
    if mode == 'candidate' and case != 'natural': need(extras > 0, 'Candidate really accelerated')
    else: need(extras == 0, 'Normal mode remains normal')
    need(set(done['input_consumers']) == {'6:15:2080:pressed'}, 'Established input-consumer scope')
    bgm = {'bank': 51, 'left': 88, 'right': 88, 'sequence': 0, 'soundbank': 1, 'state': 129}
    need(all(e['bgm'] == bgm for e in steps), 'Opening BGM controls')
    pixels = (folder / 'final.pixels').read_bytes()
    meta = json.loads((folder / 'final.json').read_text())
    need(meta == dict(bpp=0, frame=done['frame'], tick=done['tick'], width=320, height=232), 'Final capture metadata')
    need(len(pixels) == 320 * 232 * 2 and sha(pixels[:320 * 72 * 2]) == INTRO_DIALOG, 'Final dialog boundary')
    ram = (folder / 'final.ram').read_bytes()
    need(len(ram) == 0x200000, 'Final RAM size')
    scene = (ROOT / 'private/inputs/ps1-extracted/3_SCE.BIN').read_bytes()
    need(sha(scene) == '7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95', 'Original scenario identity')
    expected_window = bytearray(scene[0x3251:0x32B8])
    for i in range(6): expected_window[0x3276 + 2 * i - 0x3251] += 5
    need(ram[(BASE & 0x1FFFFF) + 0x3251:(BASE & 0x1FFFFF) + 0x32B8] == expected_window, 'Final six-byte window')
    return dict(run=run, events=events, steps=steps, signals=signals, states=states,
                objects=objects, object_rows=object_rows, headers=headers, flow=flow,
                shape_changes=shape_changes, hits=hits, summary=dict(label=label,
                callbacks=len(draw), logical_updates=len(steps), extra_updates=extras,
                cleanup_frame=clear['frame'], final_frame=done['frame'], signal_positions=signals,
                input_hits=len(hits), subvm_invocations=len(flow), visible_object_records=sum(map(len, dg.values())),
                logical_sha256=sha(''.join(states).encode()), object_sha256=sha(''.join(objects).encode()),
                flow_sha256=sha(flow_raw), event_sha256=run['output_sha256']['events.jsonl'],
                final_pixel_sha256=sha(pixels), final_dialog_sha256=INTRO_DIALOG,
                bgm_control_verified=True, original_inputs_unchanged=True))


def collapse(rows):
    out = []
    for row in rows:
        if not out or out[-1] != row:
            out.append(row)
    return out


def active_configurations(record):
    by_logical = [tuple((i, struct.unpack_from('<H', row, 22)[0])
                      for i, row in enumerate(rows) if struct.unpack_from('<I', row)[0] & 0x8000 == 0)
                  for rows in record['object_rows']]
    indices = [e['logical'] - 1 for e in record['events'] if e['kind'] == 'renderer_call']
    return collapse([by_logical[i] for i in indices])


def compare_records(baseline, candidate):
    need(baseline['run']['mode'] == 'baseline' and candidate['run']['mode'] == 'candidate', 'Paired modes')
    need(baseline['run']['label'] != candidate['run']['label'], 'Independent run identities')
    need(all(baseline['run']['input_sha256'][k] == candidate['run']['input_sha256'][k] for k in ('exe', 'sce', 'disc', 'cue', 'bios', 'app', 'card1', 'card2', 'snapshot')), 'Same physical input hashes')
    checks = {}
    for kind in ('sequence_play', 'sequence_volume', 'sound_enqueue'):
        fields = ('kind', 'command', 'a0', 'a1', 'a2', 'a3')
        seq = lambda r: [{k: e[k] for k in fields if k in e} for e in r['events'] if e['kind'] == kind]
        checks[kind + '_order'] = seq(baseline) == seq(candidate)
    checks['final_bgm'] = baseline['events'][-1]['bgm'] == candidate['events'][-1]['bgm']
    if not baseline['hits'] and not candidate['hits']:
        for key in ('states', 'objects', 'flow', 'signals', 'shape_changes'):
            checks[key] = baseline[key] == candidate[key]
        checks['active_object_configuration_order'] = active_configurations(baseline) == active_configurations(candidate)
        need(baseline['summary']['logical_sha256'] == ORIGINAL_VISUAL_SEQUENCE, 'Frozen narration-free reference bridge')
        differences = collections.Counter()
        for arows, brows in zip(baseline['object_rows'], candidate['object_rows']):
            need(len(arows) == len(brows), 'Raw object counts')
            for a, b in zip(arows, brows):
                for offset, (x, y) in enumerate(zip(a, b)):
                    if x != y: differences[offset] += 1
        need(set(differences) <= set(range(12, 22)), 'Differences confined to overwritten shape cache')
        info = dict(raw_cache_byte_difference_counts={str(k): v for k, v in sorted(differences.items())},
                    visible_configuration_changes=len(active_configurations(candidate)))
    else:
        need(len(baseline['hits']) == len(candidate['hits']) == 1, 'Paired skip events')
        prefix = min(baseline['hits'][0]['logical'], candidate['hits'][0]['logical'])
        checks['common_pre_skip_states'] = baseline['states'][:prefix] == candidate['states'][:prefix]
        checks['common_pre_skip_objects'] = baseline['objects'][:prefix] == candidate['objects'][:prefix]
        checks['common_pre_skip_flow'] = ([r for r in baseline['flow'] if r[0] <= prefix] ==
                                          [r for r in candidate['flow'] if r[0] <= prefix])
        info = dict(common_pre_skip_logical_updates=prefix)
    need(all(checks.values()), 'Paired equality failed: ' + ', '.join(k for k, v in checks.items() if not v))
    return dict(baseline=baseline['run']['label'], candidate=candidate['run']['label'], checks=checks, **info)


def negative_suite(label):
    """Read-only in-memory damage, refreshing manifest hashes before testing."""
    read_bytes, read_text = Path.read_bytes, Path.read_text
    folder = P / 'private' / label
    mutations = ('empty_flow', 'missing_flow_thread', 'empty_draws', 'missing_return',
                 'missing_native_entry', 'missing_update_entry', 'wrong_gp_both_ends',
                 'wrong_saved_s2', 'wrong_native_state', 'wrong_thread15_pc', 'changed_native_code',
                 'truncated_final_image')
    outcomes = {}
    for mutation in mutations:
        replacements = {}
        run = json.loads(read_text(folder / 'run.json'))
        events = [json.loads(line) for line in read_text(folder / 'events.jsonl').splitlines()]
        changed_events = False
        if mutation in ('empty_flow', 'missing_flow_thread'):
            raw = read_bytes(folder / 'flow.bin')
            replacements[folder / 'flow.bin'] = b'' if mutation == 'empty_flow' else raw[16:]
        elif mutation == 'empty_draws': replacements[folder / 'draws.bin'] = b''
        elif mutation == 'changed_native_code':
            raw = bytearray(read_bytes(folder / 'final.ram')); raw[0xe97ac] ^= 1
            replacements[folder / 'final.ram'] = bytes(raw)
        elif mutation == 'truncated_final_image':
            replacements[folder / 'final.pixels'] = read_bytes(folder / 'final.pixels')[:320 * 72 * 2]
        else:
            changed_events = True
            kinds = {'missing_return': 'native_return', 'missing_native_entry': 'native_entry',
                     'missing_update_entry': 'native_update_entry'}
            if mutation in kinds:
                index = next(i for i, e in enumerate(events) if e['kind'] == kinds[mutation])
                del events[index]
            elif mutation == 'wrong_gp_both_ends':
                for kind in ('native_entry', 'native_return'):
                    next(e for e in events if e['kind'] == kind)['preserved']['gp'] += 4
            elif mutation == 'wrong_saved_s2':
                next(e for e in events if e['kind'] == 'native_update_entry')['saved_s2'] ^= 1
            elif mutation == 'wrong_native_state':
                next(e for e in events if e['kind'] == 'logical_step')['native_used'] = 0
            elif mutation == 'wrong_thread15_pc':
                next(e for e in events if e['kind'] == 'logical_step')['thread15_pc'] += 4
        if changed_events:
            for i, e in enumerate(events, 1): e['seq'] = i
            replacements[folder / 'events.jsonl'] = ('\n'.join(json.dumps(e) for e in events) + '\n').encode()
        for path, data in replacements.items(): run['output_sha256'][path.name] = sha(data)
        replacements[folder / 'run.json'] = json.dumps(run).encode()
        def fake_bytes(path): return replacements[path] if path in replacements else read_bytes(path)
        def fake_text(path, *a, **kw): return replacements[path].decode() if path in replacements else read_text(path, *a, **kw)
        def fake_sha(path): return sha(fake_bytes(path))
        with patch.object(Path, 'read_bytes', fake_bytes), patch.object(Path, 'read_text', fake_text), patch(__name__ + '.file_sha', fake_sha):
            try: inspect_run(label)
            except (ValueError, KeyError, IndexError, struct.error) as exc: outcomes[mutation] = {'rejected': True, 'reason': str(exc)}
            else: outcomes[mutation] = {'rejected': False}
        need(outcomes[mutation]['rejected'], 'Damaged evidence accepted: ' + mutation)
    return outcomes


def main():
    import importlib.util
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('labels', nargs='+')
    parser.add_argument('--negative', action='store_true')
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location('frozen_independent_audit', HERE.parent / 'fastforward-review/audit_fastforward.py')
    old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
    baselines, results, pairs = {}, [], []
    for label in args.labels:
        candidate = inspect_run(label)
        case = candidate['run']['case']
        baseline_label = 'baseline-' + (case if case.endswith('conflict') else 'r1-held')
        if baseline_label not in baselines: baselines[baseline_label] = old.inspect_run(baseline_label)
        pairs.append(compare_records(baselines[baseline_label], candidate))
        results.append(candidate['summary'])
    result = {'status': 'PASS_WITH_LIMITS', 'new_game_runs_by_reviewer': 0,
              'audit_source_sha256': sha(Path(__file__).read_bytes()),
              'scope': 'native MIPS installed once into existing snapshot; no observer PC or register control; normal disc boot is separate',
              'runs': results, 'comparisons': pairs,
              'native_source_sha256': {name: file_sha(P / name) for name in SOURCE_NAMES.values()}}
    if args.negative: result['damaged_evidence_rejections'] = negative_suite(args.labels[0])
    print(json.dumps(result, indent=2))


if __name__ == '__main__': main()


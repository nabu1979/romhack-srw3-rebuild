#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Validate saved, private observer captures and publish semantic EN aggregates.

Host-only: no emulator launch, original-code analysis, or input modification.
Partial is an explicit whole-observer failure status, never a clean success.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

PINS = {
    'observer': ('observe_resources.lua', '41efcc8b06c10c37e3e037c5b41b4a2ff15691001275cdc0d8f44be7cbb6ce55'),
    'contract': ('resource_contract.lua', 'ee155776531838f9c782ddc0cab0e725bbe959a8344ad240ad9b31e86d86c06b'),
    'runner': ('run_resources.py', 'b177d6e2364143600e5bb90d29b4b63a57657b7e2504fe9bebf78cd40a729fe8'),
}
EN_POINTS = {'primary_en': (0x80095C0C, 0x80095C10), 'secondary_en': (0x80095C4C, 0x80095C50)}
DESCRIPTORS = [0x8015A428, 0x801557C0, 0x8015D948, 0x80156278]
BUTTONS = {'START', 'SELECT', 'UP', 'DOWN', 'LEFT', 'RIGHT', 'CIRCLE', 'CROSS', 'SQUARE', 'TRIANGLE', 'L1', 'L2', 'R1', 'R2'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def uint(value, bits=32):
    require(type(value) is int and 0 <= value < 1 << bits, 'Invalid unsigned integer')
    return value


def boolean(value):
    require(type(value) is bool, 'Invalid boolean')
    return value


def sha(data):
    return hashlib.sha256(data).hexdigest()


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key')
        result[key] = value
    return result


def loads(raw):
    return json.loads(raw, object_pairs_hook=strict_object)


def verify_sources(source_dir):
    for name, (filename, expected) in PINS.items():
        require(sha((source_dir / filename).read_bytes()) == expected, 'Saved self-authored source changed: ' + name)


def validate_run(run):
    require(run['inputs_unchanged'] is True and run['snapshot_restore'] is True, 'Input or restore integrity failure')
    require(type(run['returncode']) is int and type(run['timed_out']) is bool, 'Invalid process status type')
    require(not run['timed_out'], 'Timed-out capture is outside this bounded extractor')
    uint(run['frames_bound']); uint(run['expected_commit_count'])
    hashes = run['input_sha256']
    require(type(hashes) is dict, 'Missing input hashes')
    for value in hashes.values():
        require(type(value) is str and re.fullmatch('[0-9a-f]{64}', value), 'Malformed source hash')
    for name, (_, expected) in PINS.items():
        require(hashes.get(name) == expected, 'Stale observer input hash: ' + name)
    for name in ('app', 'observer'):
        require(run[name + '_sha256'] == hashes[name], 'Inconsistent source hash')
    require(type(run['actions']) is list, 'Invalid action list')
    for action in run['actions']:
        require(set(action) == {'frame', 'button', 'down'}, 'Invalid action fields')
        require(1 <= uint(action['frame']) <= run['frames_bound'], 'Invalid action frame')
        require(action['button'] in BUTTONS, 'Invalid controller button')
        boolean(action['down'])


def validate_events(events, run, initial, final):
    require(type(events) is list and len(events) >= 3, 'Missing event window')
    require(events[0]['kind'] == 'observer_armed' and events[0]['read_only_cpu'] is True, 'Missing read-only observer gate')
    require(events[1]['kind'] == 'snapshot_restored', 'Missing restore event')
    require(events[-1]['kind'] == 'window_complete', 'Missing terminal window event')
    require(sum(e['kind'] == 'window_complete' for e in events) == 1, 'Repeated terminal event')
    require(sum(e['kind'] == 'snapshot_restored' for e in events) == 1, 'Repeated restore event')
    require(events[1]['state'] == initial['state'] and events[-1]['state'] == final['state'], 'Boundary snapshot mismatch')
    require(uint(initial['frame']) == 0 and uint(final['frame']) == run['frames_bound'], 'Boundary frame mismatch')
    require(events[-1]['frame'] == run['frames_bound'], 'Incomplete frame bound')
    previous_frame = previous_tick = 0
    for seq, event in enumerate(events, 1):
        require(uint(event['seq']) == seq, 'Missing, reordered, or duplicate event')
        frame, tick = uint(event['frame']), uint(event['point_tick'])
        require(previous_frame <= frame <= run['frames_bound'] and previous_tick <= tick, 'Stale event order')
        previous_frame, previous_tick = frame, tick
        for key in ('commit_id', 'iteration', 'helper_id'):
            uint(event[key])
        boolean(event['in_commit'])
    actions = [{key: e[key] for key in ('frame', 'button', 'down')} for e in events if e['kind'] == 'controller']
    require(actions == run['actions'], 'Controller trace differs from planned actions')
    rejects = [e for e in events if e['kind'] == 'contract_reject']
    require(uint(events[-1]['rejection_count']) == len(rejects), 'Rejection count mismatch')
    return rejects


def identity(actor, side):
    row = actor['row']
    require(uint(actor['side'], 8) == side and actor['row_error'] is None, 'Actor row resolution failure')
    require(actor['action_kind'] == 'weapon_slot', 'Unbounded non-weapon action')
    actor_byte = uint(actor['actor_byte'], 8)
    require(uint(actor['unit_index_low7'], 8) == actor_byte % 128 == uint(row['unit_index'], 8), 'Actor identity mismatch')
    require(uint(actor['weapon_slot'], 8) == uint(actor['action_byte'], 8) < 18, 'Weapon slot mismatch')
    require(uint(row['raw_index_width'], 8) == 1, 'Unsupported row width')
    return {'side': side, 'actor_byte': actor_byte, 'unit_index': row['unit_index'],
            'raw_index': uint(row['raw_index'], 8), 'robot_id': uint(row['robot_id'], 16),
            'pilot_index': uint(row['pilot_index'], 8), 'weapon_slot': actor['weapon_slot'], 'current_en': uint(row['en'], 16)}


def fingerprint(actor, side):
    return {key: value for key, value in identity(actor, side).items() if key != 'current_en'}


def descriptors(state):
    result = []
    for i, expected in enumerate(DESCRIPTORS):
        d = state['descriptors'][str(i)]
        require(d['pointer_matches'] is True and uint(d['pointer']) == expected == uint(d['expected_pointer']), 'Stale descriptor pointer')
        require(uint(d['side'], 8) == i // 2 and d['role'] == ('primary' if i % 2 == 0 else 'secondary'), 'Descriptor role mismatch')
        result.append({'side': i // 2, 'role': d['role'], 'total_en': uint(d['total_en_u16'], 16), 'extra_en': uint(d['extra_en_u8'], 8)})
    return result


def event_pairs(events):
    """Validate every recorded pre/post pair; malformed EN evidence always fails."""
    pending, pairs, issues = None, [], []
    ids = set()
    for event in events:
        kind = event['kind']
        if pending is not None and kind != 'post_store':
            require(pending['store']['label'] not in EN_POINTS, 'Unpaired EN pre-store')
            issues.append('unpaired_non_en_pre_store')
            pending = None
        if kind == 'pre_store':
            st = event['store']
            sid = uint(st['id'])
            require(sid not in ids, 'Duplicate store identifier')
            ids.add(sid); pending = event
        elif kind == 'post_store':
            st = event['store']
            if pending is None:
                require(st['label'] not in EN_POINTS, 'EN post without pre-store')
                issues.append('unpaired_non_en_post_store')
                continue
            pre, before = pending, pending['store']; pending = None
            for key in ('id', 'label', 'address', 'width', 'before', 'expected', 'context', 'owner', 'post_pc'):
                require(st[key] == before[key] and type(st[key]) is type(before[key]), 'Pre/post field mismatch: ' + key)
            for key in ('frame', 'commit_id', 'iteration', 'helper_id'):
                require(event[key] == pre[key], 'Pre/post ownership mismatch')
            require(event['seq'] == pre['seq'] + 1 and event['point_tick'] == pre['point_tick'] + 1, 'Stale post-store successor')
            require(st['pre_pc'] == pre['pc'] == before['pc'] and st['post_pc'] == event['pc'], 'Pre/post instruction mismatch')
            require(st['width'] in (1, 2), 'Invalid store width')
            for key in ('before', 'after', 'expected'):
                uint(st[key], st['width'] * 8)
            require(uint(before['source_register']) % (1 << (8 * st['width'])) == st['expected'], 'Stored source mismatch')
            require(st['expected_matches'] is True and st['after'] == st['expected'], 'Post-store value mismatch')
            require(boolean(st['changed']) == (st['before'] != st['after']), 'Invalid changed flag')
            require(boolean(st['same_value_write']) == (st['before'] == st['after']), 'Invalid same-value flag')
            require(type(st['delta']) is int and st['delta'] == st['after'] - st['before'], 'Invalid store delta')
            require(st['classification'] == ('changing' if st['changed'] else 'same_value'), 'Invalid store classification')
            pairs.append((pre, event))
    if pending is not None:
        require(pending['store']['label'] not in EN_POINTS, 'Unpaired EN pre-store')
        issues.append('unpaired_non_en_pre_store')
    return pairs, issues


def summarize(run, events, initial, final, final_ram, *, expected_status, ui_current_en, base_weapon_en_cost):
    require(expected_status in ('clean', 'partial'), 'Explicit expected status is required')
    validate_run(run)
    rejects = validate_events(events, run, initial, final)
    require(run['expected_commit_count'] == 1, 'Expected exactly one observed commit')
    actors = [identity(initial['state']['actors'][str(i)], i) for i in (0, 1)]
    fingerprints = [fingerprint(initial['state']['actors'][str(i)], i) for i in (0, 1)]
    require(ui_current_en is None or uint(ui_current_en, 16) == actors[0]['current_en'], 'UI/current EN mismatch')
    uint(base_weapon_en_cost, 16)
    require(base_weapon_en_cost > 0, 'Positive weapon cost required')
    entries = [e for e in events if e['kind'] == 'exec_point' and e['label'] == 'commit_entry']
    require(len(entries) == 1, 'Missing or repeated commit entry')
    prepared = descriptors(entries[0]['state'])
    require([fingerprint(entries[0]['state']['actors'][str(i)], i) for i in (0, 1)] == fingerprints, 'Commit-entry actor fingerprint mismatch')
    require(prepared[0]['total_en'] == base_weapon_en_cost, 'Prepared cost differs from reviewed base cost')
    require(all(d['extra_en'] == 0 for d in prepared), 'Nonzero secondary contribution outside selected sample')
    pairs, issues = event_pairs(events)
    final_event = events[-1]
    counted_stores = {}
    for _, post in pairs:
        st = post['store']
        counts = counted_stores.setdefault(st['label'], {'paired': 0, 'changing': 0, 'same_value': 0, 'unexpected_post_value': 0})
        counts['paired'] += 1
        counts['changing' if st['changed'] else 'same_value'] += 1
    require(final_event['store_counts'] == counted_stores, 'Whole-window paired store counts mismatch')
    require(all(type(v) is int for c in final_event['store_counts'].values() for v in c.values()), 'Invalid whole-window store count type')
    if rejects: issues.append('contract_reject')
    if final_event['open_commit'] is not False: issues.append('open_commit')
    if final_event.get('unconsumed_count_call') is not None: issues.append('unconsumed_count_call')
    points = Counter(e['label'] for e in events if e['kind'] == 'exec_point')
    require(points['commit_entry'] == 1 and points['commit_loop'] == 2 and points['commit_return_instruction'] == 1, 'Missing or repeated commit lifecycle')
    require([e['iteration'] for e in events if e['kind'] == 'exec_point' and e['label'] == 'commit_loop'] == [1, 2], 'Invalid loop iteration order')
    for label, count in points.items():
        require(type(final_event['point_counts'].get(label)) is int and final_event['point_counts'][label] == count, 'Point count mismatch')
    all_point_counts = Counter(points)
    skip_counts = Counter()
    for event in events:
        if event['kind'] in ('pre_store', 'post_store'):
            all_point_counts[event['store']['label'] + ('_pre' if event['kind'] == 'pre_store' else '_post')] += 1
        elif event['kind'] == 'skip_store_join':
            all_point_counts[event['label'] + '_post'] += 1
            skip_counts[event['label']] += 1
        elif event['kind'] == 'contract_reject':
            require(event['where'] == 'commit_hp' and event['error'] == 'post_without_pre', 'Unknown rejection outside bounded partial case')
            all_point_counts['commit_hp_post'] += 1
    require(final_event['point_counts'] == dict(all_point_counts), 'Whole-window point counts mismatch')
    require(final_event['skip_join_counts'] == dict(skip_counts), 'Whole-window skip counts mismatch')
    en_pairs = [(a, b) for a, b in pairs if a['store']['label'] in EN_POINTS]
    require([(b['iteration'], b['store']['label']) for a, b in en_pairs] == [(1, 'primary_en'), (1, 'secondary_en'), (2, 'primary_en'), (2, 'secondary_en')], 'Missing, repeated, or reordered EN writer')
    writes, running = [], [a['current_en'] for a in actors]
    for pre, post in en_pairs:
        st, own = post['store'], post['store']['owner']
        role = 'original' if st['label'] == 'primary_en' else 'resolved'
        side = 2 - post['iteration']
        require(post['commit_id'] == 1 and post['in_commit'] is True, 'Invalid EN commit scope')
        require(st['width'] == 2 and (pre['pc'], post['pc']) == EN_POINTS[st['label']], 'Wrong EN instruction pair')
        require(st['context'] == ':'.join(str(post[k]) for k in ('commit_id', 'iteration', 'helper_id')), 'Stale store context')
        require(type(own['s1_loop']) is int and type(own['s3_other_side']) is int and own['s1_loop'] == 1 - side and own['s3_other_side'] == side, 'Wrong writer loop/side role')
        raw_address = initial['state']['actors'][str(side)]['row']['raw_address']
        require(own['target_raw_address'] == raw_address and st['address'] == raw_address + 24, 'Wrong fixed-row EN destination')
        for ev, value in ((pre, st['before']), (post, st['after'])):
            actor = ev['state']['actors'][str(side)]
            require(fingerprint(actor, side) == fingerprints[side] and actor['row']['raw_address'] == raw_address, 'Stale actor fingerprint')
            require(type(actor['row']['en']) is int and actor['row']['en'] == value, 'Event state EN mismatch')
            require(descriptors(ev['state']) == prepared, 'Descriptor changed inside selected commit')
        cost = prepared[side * 2]['total_en'] if role == 'original' else prepared[side * 2]['extra_en']
        require(st['before'] == running[side] and st['after'] == (st['before'] - cost) % 65536, 'EN arithmetic or alias continuation mismatch')
        running[side] = st['after']
        writes.append({'order': len(writes) + 1, 'iteration': post['iteration'], 'loop_index': 1 - side, 'descriptor_side': side,
                       'row_role': role, 'cost_source': 'primary_descriptor_total_u16' if role == 'original' else 'primary_descriptor_extra_u8',
                       'raw_index': actors[side]['raw_index'], 'before': st['before'], 'cost': cost,
                       'after': st['after'], 'same_value_write': st['same_value_write'], 'pre_seq': pre['seq'], 'post_seq': post['seq']})
    for label in EN_POINTS:
        selected = [w for w in writes if w['row_role'] == ('original' if label == 'primary_en' else 'resolved')]
        expected = {'paired': 2, 'changing': sum(w['before'] != w['after'] for w in selected), 'same_value': sum(w['same_value_write'] for w in selected), 'unexpected_post_value': 0}
        counts = final_event['store_counts'].get(label)
        require(counts == expected and all(type(v) is int for v in counts.values()), 'EN store count mismatch')
    helpers = []
    for event in events:
        if event['kind'] != 'exec_point' or event['label'] != 'helper_mapping': continue
        h = event['state']['current_helper']
        require(h['mapping_seen'] is True and h['flag80'] is True and h['managed'] is False and type(h['mapped_index']) is int and h['mapped_index'] == 255, 'Unexpected helper flags/ammo mapping')
        require(h['count_call_matches'] is True and h['entry_a0'] == h['unit_index'] and h['entry_a1'] == h['weapon_slot'] + 128, 'Helper argument mismatch')
        require(h['id'] == event['helper_id'] and h['commit_id'] == 1, 'Stale helper scope')
        calling_actor = actors[event['iteration'] - 1]
        require(uint(h['unit_index'], 8) == calling_actor['unit_index'] and uint(h['weapon_slot'], 8) == calling_actor['weapon_slot'], 'Helper acting-unit fingerprint mismatch')
        helper_entries = [e for e in events if e['kind'] == 'exec_point' and e['label'] == 'helper_entry' and e['helper_id'] == h['id']]
        require(len(helper_entries) == 1 and helper_entries[0]['seq'] < event['seq'], 'Missing or stale helper entry')
        stable_keys = ('id', 'commit_id', 'unit_index', 'weapon_slot', 'entry_a0', 'entry_a1', 'flag80', 'count_call_matches')
        stable = {key: h[key] for key in stable_keys}
        require({key: helper_entries[0]['state']['current_helper'][key] for key in stable_keys} == stable, 'Helper entry/mapping identity mismatch')
        helper_skips = [e for e in events if e['kind'] == 'skip_store_join' and e['helper_id'] == h['id']]
        require([(e['label'], e['reason']) for e in helper_skips] == [('ammo', 'unmanaged_ff_bypasses_ammo_store'), ('helper_en', 'flag80_bypasses_helper_en_store')], 'Missing helper bypass evidence')
        for skip in helper_skips:
            sh = skip['state']['current_helper']
            require({key: sh[key] for key in stable_keys} == stable and skip['seq'] > event['seq'] and skip['iteration'] == event['iteration'], 'Helper bypass identity/scope mismatch')
            require(sh['mapping_seen'] is True and sh['managed'] is False and uint(sh['mapped_index'], 8) == 255, 'Helper bypass mapping mismatch')
            gate = sh['en_gate_at_ammo_join']
            require(uint(gate['s4']) == 128 and gate['nonzero'] is True and uint(gate['pc']) == 2147983468, 'Helper EN bypass branch gate mismatch')
        helpers.append({'helper_id': h['id'], 'iteration': event['iteration'], 'unit_index': uint(h['unit_index'], 8), 'weapon_slot': uint(h['weapon_slot'], 8), 'flag80': True, 'ammo_mapping': 255, 'ammo_managed': False, 'helper_en_store_executed': False, 'ammo_store_executed': False})
    require(1 <= len(helpers) <= 2, 'Missing or repeated helper mapping')
    terminal_scope = {'commit_id': 1, 'iteration': 2, 'helper_id': len(helpers), 'in_commit': False}
    returned = next(e for e in events if e['kind'] == 'exec_point' and e['label'] == 'commit_return_instruction')
    require(all(final_event[k] == v and returned[k] == v for k, v in terminal_scope.items()), 'Terminal commit/helper scope mismatch')
    require(not any(b['store']['label'] in ('helper_en', 'ammo') for a, b in pairs), 'Unexpected helper resource writer')
    require(type(final_ram) is bytes and len(final_ram) == 2 * 1024 * 1024, 'Invalid final RAM capture size')
    fixed_rows = []
    for side, actor in enumerate(actors):
        addr = initial['state']['actors'][str(side)]['row']['raw_address']
        offset = uint(addr) - 0x80000000 + 24
        require(0 <= offset <= len(final_ram) - 2, 'Fixed row outside captured RAM')
        observed = int.from_bytes(final_ram[offset:offset + 2], 'little')
        require(observed == running[side], 'Final fixed-row EN differs from last paired store')
        row = final['state']['actors'][str(side)]['row']
        require(row['raw_index'] == actor['raw_index'] and row['raw_address'] == addr and type(row['en']) is int and row['en'] == observed, 'Final row identity/value mismatch')
        fixed_rows.append({'side': side, 'raw_index': actor['raw_index'], 'final_en': observed})
    actual_status = 'partial' if issues or run['returncode'] != 0 else 'clean'
    require(actual_status == expected_status, 'Whole-run status does not match explicitly requested status')
    require((actual_status == 'clean' and run['returncode'] == 0) or (actual_status == 'partial' and run['returncode'] == 6 and rejects), 'Unrecognized observer process outcome')
    if actual_status == 'clean':
        require(len(helpers) == 2 and sum(b['store']['label'] == 'commit_hp' for a, b in pairs) == 2, 'Missing clean exchange helper/HP observations')
        require(len(pairs) == 6 and points['normal_enqueue_entry'] == 2, 'Unexpected clean exchange shape')
        require([fingerprint(final['state']['actors'][str(i)], i) for i in (0, 1)] == fingerprints, 'Final actor fingerprint mismatch')
    else:
        require(len(rejects) == 1 and rejects[0]['where'] == 'commit_hp' and rejects[0]['error'] == 'post_without_pre', 'Unknown partial rejection shape')
        require(len(pairs) == 4 and len(helpers) == 1 and points['normal_enqueue_entry'] == 4, 'Unknown partial exchange shape')
        require(issues == ['contract_reject'], 'Additional partial-run integrity failure')
    rejection_summary = []
    for e in rejects:
        require(all(type(e[k]) is str and re.fullmatch('[a-zA-Z0-9_]+', e[k]) for k in ('where', 'error')), 'Unsafe rejection label')
        rejection_summary.append({'where': e['where'], 'error': e['error'], 'seq': e['seq']})
    return {'schema_version': 1, 'whole_observer_status': actual_status, 'whole_observer_valid': actual_status == 'clean',
            'valid_en_pair_count': 4, 'en_pair_validation': 'exact_pre_post_pairs_only', 'rejections': rejection_summary,
            'issues': sorted(set(issues)), 'returncode': run['returncode'], 'actors': actors,
            'reviewed_ui_current_en': ui_current_en, 'reviewed_base_weapon_en_cost': base_weapon_en_cost,
            'prepared_descriptors': prepared, 'writers': writes, 'helpers': helpers, 'commit_count': 1, 'commit_loop_count': 2,
            'final_fixed_rows': fixed_rows, 'paired_hp_store_count': sum(b['store']['label'] == 'commit_hp' for a, b in pairs),
            'producer_count_in_commit_window': points['producer'], 'normal_enqueue_count': points['normal_enqueue_entry'], 'map_return_proved_by_extractor': False,
            'limits': ['Bounded PS1 observation only; not an adopted SFC product rule or a general exactly-once guarantee.',
                       'Skipped counter after enemy death is not classified as a bug.',
                       'UI weapon cost and visual map return require separately reviewed screenshots.',
                       'A partial run remains invalid as whole-observer evidence, even when all four EN pairs validate.']}


def read_capture(path):
    raw = {name: (path / name).read_bytes() for name in ('run.json', 'events.jsonl', 'initial.json', 'final.json', 'final.ram')}
    return {'run': loads(raw['run.json']), 'events': [loads(line) for line in raw['events.jsonl'].splitlines()],
            'initial': loads(raw['initial.json']), 'final': loads(raw['final.json']), 'final_ram': raw['final.ram'],
            'hashes': {name: sha(data) for name, data in raw.items()}}


def controller_chain(root, commit_path):
    """Retain every bounded setup attempt, distinguishing selected snapshot ancestry."""
    limit = int(commit_path.name.split('-', 1)[0])
    rows, by_snapshot, paths = [], {}, {}
    for path in sorted(root.iterdir()):
        if not path.is_dir() or not re.match(r'^\d+-', path.name): continue
        number = int(path.name.split('-', 1)[0])
        if number > limit: continue
        paths[number] = path
        run_raw = (path / 'run.json').read_bytes(); run = loads(run_raw)
        validate_run(run)
        snapshot_hash = sha((path / 'final.snapshot').read_bytes())
        by_snapshot.setdefault(snapshot_hash, []).append(number)
        events_raw = (path / 'events.jsonl').read_bytes(); events = [loads(line) for line in events_raw.splitlines()]
        recorded_actions = [{k: e[k] for k in ('frame', 'button', 'down')} for e in events if e['kind'] == 'controller']
        require(recorded_actions == run['actions'], 'Setup controller trace mismatch')
        rows.append({'run_id': number, 'input_snapshot_sha256': run['input_sha256']['snapshot'], 'final_snapshot_sha256': snapshot_hash,
                     'run_sha256': sha(run_raw), 'events_sha256': sha(events_raw), 'frames_bound': run['frames_bound'],
                     'controller_actions': run['actions'], 'returncode': run['returncode'],
                     'contract_rejection_count': sum(e['kind'] == 'contract_reject' for e in events)})
    index = {row['run_id']: row for row in rows}
    require(len(index) == len(rows) and limit in index, 'Duplicate or missing setup run')
    selected, number = set(), limit
    while number is not None:
        require(number not in selected, 'Cyclic setup ancestry')
        selected.add(number); row = index[number]
        candidates = [n for n in by_snapshot.get(row['input_snapshot_sha256'], []) if n < number]
        require(len(candidates) <= 1, 'Ambiguous setup snapshot ancestry')
        parent = candidates[0] if candidates else None
        row['parent_run_id'] = parent
        number = parent
    selected_rows, links = [index[n] for n in sorted(selected)], 0
    for row in selected_rows:
        path = paths[row['run_id']]
        run = loads((path / 'run.json').read_bytes())
        for card in ('card1', 'card2'):
            require(sha((path / ('new-' + card + '.mcd')).read_bytes()) == run['input_sha256'][card], 'Setup card changed')
        if row['parent_run_id'] is not None:
            parent_path = paths[row['parent_run_id']]
            require(sha((parent_path / 'final.ram').read_bytes()) == sha((path / 'initial.ram').read_bytes()), 'Setup RAM continuity mismatch')
            parent_run = loads((parent_path / 'run.json').read_bytes())
            for card in ('card1', 'card2'):
                require(parent_run['input_sha256'][card] == run['input_sha256'][card], 'Setup card continuity mismatch')
            links += 1
    return {'selected_run_ids': sorted(selected), 'discarded_or_exploratory_run_ids': sorted(set(index) - selected),
            'snapshot_links_verified': links, 'ram_links_verified': links, 'card_files_unchanged': 2 * len(selected),
            'controller_press_count': sum(a['down'] for row in selected_rows for a in row['controller_actions']),
            'selected_chain_manifest_sha256': sha(json.dumps(selected_rows, sort_keys=True, separators=(',', ':')).encode()),
            'external_start_snapshot_sha256': selected_rows[0]['input_snapshot_sha256']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--observation-root', type=Path, required=True)
    parser.add_argument('--producer', help='Earlier producer window, if not contained in the commit window')
    parser.add_argument('--commit', required=True)
    parser.add_argument('--source-dir', type=Path, required=True)
    parser.add_argument('--expected-status', choices=('clean', 'partial'), required=True)
    parser.add_argument('--ui-current-en', type=int)
    parser.add_argument('--base-weapon-en-cost', type=int, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    require(all(re.fullmatch(r'\d+-[a-zA-Z0-9-]+', v) for v in (args.producer, args.commit) if v is not None), 'Use bounded run directory names')
    verify_sources(args.source_dir)
    commit_path = args.observation_root / args.commit
    commit = read_capture(commit_path)
    producer = commit
    if args.producer:
        producer_path = args.observation_root / args.producer
        producer = read_capture(producer_path)
        validate_run(producer['run'])
        validate_events(producer['events'], producer['run'], producer['initial'], producer['final'])
        require(producer['run']['returncode'] == 0 and producer['run']['expected_commit_count'] == 0 and producer['events'][-1]['rejection_count'] == 0, 'Invalid producer window')
        require(producer['final']['state'] == commit['initial']['state'], 'Producer/commit semantic boundary mismatch')
        require(commit['run']['input_sha256']['snapshot'] == sha((producer_path / 'final.snapshot').read_bytes()), 'Producer/commit snapshot continuity failure')
        require(producer['final_ram'] == (commit_path / 'initial.ram').read_bytes(), 'Producer/commit RAM continuity failure')
    require(sum(e.get('label') == 'producer' and e['kind'] == 'exec_point' for e in producer['events']) == 2, 'Missing producer observations')
    shared = {k: v for k, v in producer['run']['input_sha256'].items() if k != 'snapshot'}
    require(shared == {k: v for k, v in commit['run']['input_sha256'].items() if k != 'snapshot'}, 'Source hash changed between windows')
    result = summarize(commit['run'], commit['events'], commit['initial'], commit['final'], commit['final_ram'], expected_status=args.expected_status, ui_current_en=args.ui_current_en, base_weapon_en_cost=args.base_weapon_en_cost)
    result['hashes'] = {'producer_capture': producer['hashes'] if args.producer else 'same_window', 'commit_capture': commit['hashes'], 'runner_recorded_inputs': shared,
                        'extractor_sha256': sha(Path(__file__).read_bytes()), 'source_pins_verified': {k: v[1] for k, v in PINS.items()}}
    result['controller_setup'] = controller_chain(args.observation_root, commit_path)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2); stream.write('\n')


if __name__ == '__main__':
    main()

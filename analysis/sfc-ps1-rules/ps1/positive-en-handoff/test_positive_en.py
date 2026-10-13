# SPDX-License-Identifier: MIT
"""Synthetic host-only tests; no game data or original-code payload required."""
from collections import Counter
import copy
import json
from pathlib import Path
import tempfile
import unittest

import extract_positive_en as m


def fixture():
    addresses = [0x80001000, 0x80002000]
    state = {'actors': {}, 'descriptors': {}}
    for side, en in enumerate((100, 90)):
        state['actors'][str(side)] = {
            'side': side, 'actor_byte': side + 4, 'unit_index_low7': side + 4,
            'action_kind': 'weapon_slot', 'weapon_slot': 0, 'action_byte': 0,
            'row_error': None, 'row': {'unit_index': side + 4, 'raw_index': side + 2,
                'raw_index_width': 1, 'robot_id': side + 30, 'pilot_index': side + 10, 'en': en,
                'raw_address': addresses[side], 'raw_bytes': 'PRIVATE_SENTINEL'}}
    for i, address in enumerate(m.DESCRIPTORS):
        state['descriptors'][str(i)] = {'side': i // 2, 'role': 'secondary' if i % 2 else 'primary',
            'pointer_matches': True, 'pointer': address, 'expected_pointer': address,
            'total_en_u16': 5 if i == 0 else 0, 'extra_en_u8': 0}
    events = []
    def emit(kind, *, iteration=0, helper_id=0, **data):
        event = {'kind': kind, 'seq': len(events) + 1, 'frame': 1, 'point_tick': len(events),
            'commit_id': 1, 'iteration': iteration, 'helper_id': helper_id, 'in_commit': True,
            'state': copy.deepcopy(state), 'gpr': 'PRIVATE_SENTINEL'}
        event.update(data); events.append(event)
        return event
    emit('observer_armed', frame=0, read_only_cpu=True)
    emit('snapshot_restored', frame=0)
    initial = {'frame': 0, 'state': copy.deepcopy(state)}
    for _ in range(2): emit('exec_point', label='normal_enqueue_entry')
    emit('exec_point', label='commit_entry')
    sid = 0
    for iteration in (1, 2):
        side, helper_id = 2 - iteration, iteration
        emit('exec_point', iteration=iteration, label='commit_loop')
        state['current_helper'] = {'id': helper_id, 'commit_id': 1, 'unit_index': iteration + 3,
            'weapon_slot': 0, 'entry_a0': iteration + 3, 'entry_a1': 128, 'mapping_seen': True,
            'flag80': True, 'managed': False, 'mapped_index': 255, 'count_call_matches': True}
        emit('exec_point', label='helper_entry', iteration=iteration, helper_id=helper_id)
        emit('exec_point', label='helper_mapping', iteration=iteration, helper_id=helper_id)
        state['current_helper']['en_gate_at_ammo_join'] = {'s4': 128, 'nonzero': True, 'pc': 2147983468}
        emit('skip_store_join', label='ammo', reason='unmanaged_ff_bypasses_ammo_store', iteration=iteration, helper_id=helper_id)
        emit('skip_store_join', label='helper_en', reason='flag80_bypasses_helper_en_store', iteration=iteration, helper_id=helper_id)
        for label, cost in [('commit_hp', 1), ('primary_en', 5 if side == 0 else 0), ('secondary_en', 0)]:
            sid += 1
            row = state['actors'][str(side)]['row']
            before = row['en'] if label != 'commit_hp' else 500
            after = before - cost
            pre_pc, post_pc = m.EN_POINTS.get(label, (0x80095000, 0x80095004))
            st = {'id': sid, 'label': label, 'width': 2, 'before': before, 'expected': after,
                'context': f'1:{iteration}:{helper_id}', 'address': addresses[side] + (22 if label == 'commit_hp' else 24),
                'owner': {'s1_loop': 1 - side, 's3_other_side': side, 'target_raw_address': addresses[side],
                          'target_raw_bytes': 'PRIVATE_SENTINEL'}, 'post_pc': post_pc}
            pre_st = dict(st, pc=pre_pc, source_register=after)
            emit('pre_store', pc=pre_pc, store=pre_st, iteration=iteration, helper_id=helper_id)
            if label != 'commit_hp': row['en'] = after
            post_st = dict(st, pre_pc=pre_pc, after=after, delta=after - before, expected_matches=True,
                          changed=before != after, same_value_write=before == after,
                          classification='changing' if before != after else 'same_value')
            emit('post_store', pc=post_pc, store=post_st, iteration=iteration, helper_id=helper_id)
    emit('exec_point', label='commit_return_instruction', iteration=2, helper_id=2, in_commit=False)
    point_counts = dict(Counter(e['label'] for e in events if e['kind'] == 'exec_point'))
    store_counts = {}
    for e in events:
        if e['kind'] != 'post_store': continue
        st = e['store']; c = store_counts.setdefault(st['label'], {'paired': 0, 'changing': 0, 'same_value': 0, 'unexpected_post_value': 0})
        c['paired'] += 1; c['changing' if st['changed'] else 'same_value'] += 1
    emit('window_complete', frame=10, iteration=2, helper_id=2, in_commit=False, open_commit=False, unconsumed_count_call=None,
         rejection_count=0, point_counts=point_counts, store_counts=store_counts, skip_join_counts={})
    final = {'frame': 10, 'state': copy.deepcopy(state)}
    ram = bytearray(2 * 1024 * 1024)
    for side, address in enumerate(addresses):
        offset = address - 0x80000000 + 24
        ram[offset:offset + 2] = state['actors'][str(side)]['row']['en'].to_bytes(2, 'little')
    hashes = {k: v[1] for k, v in m.PINS.items()}; hashes.update(app='a' * 64, snapshot='b' * 64)
    run = {'inputs_unchanged': True, 'snapshot_restore': True, 'returncode': 0, 'timed_out': False,
           'frames_bound': 10, 'expected_commit_count': 1, 'input_sha256': hashes,
           'app_sha256': hashes['app'], 'observer_sha256': hashes['observer'], 'actions': []}
    data = dict(run=run, events=events, initial=initial, final=final, final_ram=bytes(ram),
                expected_status='clean', ui_current_en=100, base_weapon_en_cost=5)
    recount(data)
    return data


def renumber(data):
    for seq, event in enumerate(data['events'], 1):
        event['seq'] = seq; event['point_tick'] = seq - 1


def recount(data):
    points, skips = Counter(), Counter()
    for e in data['events']:
        if e['kind'] == 'exec_point': points[e['label']] += 1
        elif e['kind'] in ('pre_store', 'post_store'): points[e['store']['label'] + ('_pre' if e['kind'] == 'pre_store' else '_post')] += 1
        elif e['kind'] == 'skip_store_join':
            points[e['label'] + '_post'] += 1; skips[e['label']] += 1
        elif e['kind'] == 'contract_reject': points[e['where'] + '_post'] += 1
    data['events'][-1]['point_counts'] = dict(points)
    data['events'][-1]['skip_join_counts'] = dict(skips)


class PositiveENTests(unittest.TestCase):
    def reject(self, mutate):
        data = fixture(); mutate(data)
        with self.assertRaises((ValueError, KeyError)):
            m.summarize(**data)

    def test_clean_projection(self):
        result = m.summarize(**fixture())
        self.assertEqual(result['whole_observer_status'], 'clean')
        self.assertEqual([w['after'] for w in result['writers']], [90, 90, 95, 95])
        self.assertEqual(result['paired_hp_store_count'], 2)
        encoded = json.dumps(result)
        for forbidden in ('PRIVATE_SENTINEL', 'raw_bytes', 'gpr', 'raw_address', '/private/', '/workspace/'):
            self.assertNotIn(forbidden, encoded)

    def test_partial_is_explicit_and_rejection_retained(self):
        data = fixture()
        data['events'] = [e for e in data['events'] if not (
            (e['kind'] in ('pre_store', 'post_store') and e['store']['label'] == 'commit_hp') or
            (e['helper_id'] == 2 and (e.get('label') in ('helper_mapping', 'helper_entry') or e['kind'] == 'skip_store_join')))]
        for _ in range(2):
            data['events'].insert(2, dict(data['events'][2]))
        data['events'].insert(-1, dict(data['events'][-2], kind='contract_reject', where='commit_hp', error='post_without_pre'))
        renumber(data); data['events'][-1]['rejection_count'] = 1
        del data['events'][-1]['store_counts']['commit_hp']
        data['events'][-1]['point_counts']['normal_enqueue_entry'] = 4
        data['events'][-1]['point_counts']['helper_mapping'] = 1
        data['events'][-1]['helper_id'] = 1
        next(e for e in data['events'] if e.get('label') == 'commit_return_instruction')['helper_id'] = 1
        recount(data)
        data['run']['returncode'] = 6
        with self.assertRaises(ValueError): m.summarize(**data)
        data['expected_status'] = 'partial'; result = m.summarize(**data)
        self.assertFalse(result['whole_observer_valid'])
        self.assertEqual(result['valid_en_pair_count'], 4)
        self.assertEqual(result['rejections'][0]['error'], 'post_without_pre')

    def test_clean_cannot_be_relabeled_partial(self):
        self.reject(lambda d: d.update(expected_status='partial'))

    def test_post_value_mutation(self):
        self.reject(lambda d: next(e for e in d['events'] if e['kind'] == 'post_store')['store'].update(after=42))

    def test_boolean_integer_mutation(self):
        self.reject(lambda d: d['events'][2].update(seq=True))

    def test_string_integer_mutation(self):
        self.reject(lambda d: d['run'].update(frames_bound='10'))

    def test_boolean_store_value_mutation(self):
        self.reject(lambda d: next(e for e in d['events'] if e['kind'] == 'post_store')['store'].update(before=True))

    def test_stale_hash(self):
        self.reject(lambda d: d['run']['input_sha256'].update(observer='0' * 64))

    def test_missing_en_pre(self):
        def mutate(d):
            d['events'].remove(next(e for e in d['events'] if e['kind'] == 'pre_store' and e['store']['label'] == 'primary_en')); renumber(d)
        self.reject(mutate)

    def test_missing_en_post(self):
        def mutate(d):
            d['events'].remove(next(e for e in d['events'] if e['kind'] == 'post_store' and e['store']['label'] == 'primary_en')); renumber(d)
        self.reject(mutate)

    def test_missing_complete_writer_pair(self):
        def mutate(d):
            d['events'] = [e for e in d['events'] if not (e['kind'] in ('pre_store', 'post_store') and e['store']['id'] == 2)]; renumber(d)
        self.reject(mutate)

    def test_missing_all_hp_pairs_with_counts_reconciled(self):
        def mutate(d):
            d['events'] = [e for e in d['events'] if not (e['kind'] in ('pre_store', 'post_store') and e['store']['label'] == 'commit_hp')]
            renumber(d); del d['events'][-1]['store_counts']['commit_hp']; recount(d)
        self.reject(mutate)

    def test_missing_one_helper_with_counts_reconciled(self):
        def mutate(d):
            d['events'] = [e for e in d['events'] if not (e['helper_id'] == 2 and (e.get('label') == 'helper_mapping' or e['kind'] == 'skip_store_join'))]
            renumber(d); d['events'][-1]['point_counts']['helper_mapping'] = 1; recount(d)
        self.reject(mutate)

    def test_robot_fingerprint_mutation(self):
        self.reject(lambda d: next(e for e in d['events'] if e['kind'] == 'pre_store' and e['store']['label'] == 'primary_en')['state']['actors']['1']['row'].update(robot_id=99))

    def test_pilot_fingerprint_mutation(self):
        self.reject(lambda d: next(e for e in d['events'] if e['kind'] == 'post_store' and e['store']['label'] == 'primary_en')['state']['actors']['1']['row'].update(pilot_index=99))

    def test_slot_fingerprint_mutation(self):
        self.reject(lambda d: next(e for e in d['events'] if e['kind'] == 'post_store' and e['store']['label'] == 'primary_en')['state']['actors']['1'].update(weapon_slot=1, action_byte=1))

    def test_helper_acting_fingerprint_mutation(self):
        self.reject(lambda d: next(e for e in d['events'] if e.get('label') == 'helper_mapping')['state']['current_helper'].update(unit_index=10, entry_a0=10, weapon_slot=7, entry_a1=135))

    def test_helper_entry_fingerprint_mutation(self):
        self.reject(lambda d: next(e for e in d['events'] if e.get('label') == 'helper_entry')['state']['current_helper'].update(entry_a0=12))

    def test_helper_skip_branch_gate_mutation(self):
        self.reject(lambda d: next(e for e in d['events'] if e['kind'] == 'skip_store_join' and e['label'] == 'helper_en')['state']['current_helper']['en_gate_at_ammo_join'].update(s4=0, nonzero=False))

    def test_terminal_scope_mutation(self):
        self.reject(lambda d: d['events'][-1].update(commit_id=2, helper_id=99, iteration=5))

    def test_missing_terminal(self):
        self.reject(lambda d: d['events'].pop())

    def test_stale_post_tick(self):
        self.reject(lambda d: next(e for e in d['events'] if e['kind'] == 'post_store').update(point_tick=0))

    def test_wrong_writer_role(self):
        def mutate(d):
            for e in d['events']:
                if e['kind'] in ('pre_store', 'post_store') and e['store']['label'] == 'primary_en':
                    e['store']['owner']['s3_other_side'] = 9
        self.reject(mutate)

    def test_wrong_final_ram(self):
        self.reject(lambda d: d.update(final_ram=bytes(len(d['final_ram']))))

    def test_short_final_ram(self):
        self.reject(lambda d: d.update(final_ram=d['final_ram'][:-1]))

    def test_helper_flag_mutation(self):
        self.reject(lambda d: next(e for e in d['events'] if e.get('label') == 'helper_mapping')['state']['current_helper'].update(flag80=False))

    def test_managed_ammo_mutation(self):
        self.reject(lambda d: next(e for e in d['events'] if e.get('label') == 'helper_mapping')['state']['current_helper'].update(mapped_index=0))

    def test_ui_cost_mismatch(self):
        self.reject(lambda d: d.update(base_weapon_en_cost=6))

    def test_ui_current_mismatch(self):
        self.reject(lambda d: d.update(ui_current_en=99))

    def test_status_type_mutation(self):
        self.reject(lambda d: d['run'].update(returncode=False))

    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError): m.loads('{"a": 1, "a": 2}')

    def test_source_change(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)
            for filename, _ in m.PINS.values(): (path / filename).write_text('changed self-authored fixture')
            with self.assertRaises(ValueError): m.verify_sources(path)


if __name__ == '__main__':
    unittest.main()

# SPDX-License-Identifier: MIT
"""Host-only negative controls. Synthetic events contain no game assets."""
import copy
from collections import Counter
import unittest
from review_initial import audit_events, ram_state, PCS, PADS


def fixture(square):
    stable = dict(menu_id=11, menu_row=0, semantic_choice=0, raw_hp0=900,
                  raw_hp1=800, result0=dict(d2=0, d4=0), result1=dict(d2=0, d4=0),
                  script_parameter=0x80011d56, **{k: 0 for k in PADS})
    initial = dict(frame=0, state=copy.deepcopy(stable))
    final = dict(frame=120, state=copy.deepcopy(stable))
    events = []
    def emit(kind, frame, **data):
        events.append(dict(kind=kind, frame=frame, seq=len(events)+1,
                           cycles=frame, **data))
    def point(label, frame, state, value):
        emit('point', frame, label=label, pc=PCS[label], state=copy.deepcopy(state),
             gpr=dict(v0=value))
    emit('observer_armed', 0, snapshot_required=True)
    emit('snapshot_restored', 0, state=copy.deepcopy(stable))
    emit('raw_watch_contract', 0, base=0x8019ac28, rows=256, stride=30, hp_offset=22)
    for f in range(120):
        s = copy.deepcopy(stable)
        if square and f in [30, 31]:
            values = [128]*4 if f == 30 else [0, 128, 0, 128]
            s.update(dict(zip(PADS, values)))
        if square and f in [30, 32]:
            emit('controller', f, button='SQUARE', down=f == 30)
        if f and f % 30 == 0: emit('sample', f, state=copy.deepcopy(s))
        value = 0x5006 if square and f == 30 else 0
        point('prompt_input_entry', f, s, 0x8006a72c)
        point('prompt_input_return', f, s, value)
        point('vm_handler_return', f, s, value)
        if square and f == 30:
            s['script_parameter'] = 0x80011da8
            point('button_filter_entry', f, s, 0)
            point('button_filter_return', f, s, 7)
            point('vm_handler_return', f, s, 0x5007)
            s['script_parameter'] = 0x80011d53
            point('vm_handler_return', f, s, 0xd002)
    emit('sample', 120, state=copy.deepcopy(stable))
    counts = dict(Counter(e['label'] for e in events if e['kind'] == 'point'))
    emit('slice_complete', 120, writes=0, pending_after={}, point_counts=counts,
         state=copy.deepcopy(stable))
    return events, initial, final


class IndependentControls(unittest.TestCase):
    def test_both_valid_controls(self):
        for name, square in [('no-input', False), ('square-once', True)]:
            with self.subTest(name=name):
                e, i, f = fixture(square)
                self.assertEqual(audit_events(e, name, i, f)['completion_frame'], 120)

    def test_eight_first_pass_gaps_rejected(self):
        changes = {
            'terminal_frame': lambda e: e[-1].__setitem__('frame', 119),
            'writes': lambda e: e[-1].__setitem__('writes', 1),
            'pending': lambda e: e[-1].__setitem__('pending_after', {'x': [{}]}),
            'terminal_counts': lambda e: e[-1].__setitem__('point_counts', {}),
            'restore_frame': lambda e: e[1].__setitem__('frame', 119),
            'VM_return': lambda e: next(x for x in e if x.get('label') == 'vm_handler_return' and x['frame'] == 30)['gpr'].__setitem__('v0', 0),
            'raw_mask': lambda e: next(x for x in e if x.get('label') == 'vm_handler_return' and x['frame'] == 30)['state'].__setitem__('pad_raw_edge', 0),
            'samples': lambda e: e.__setitem__(slice(None), [x for x in e if x['kind'] != 'sample']),
        }
        for name, mutate in changes.items():
            with self.subTest(name=name):
                e, i, f = fixture(True); mutate(e)
                with self.assertRaises(ValueError): audit_events(e, 'square-once', i, f)

    def test_empty_stream_rejected(self):
        _, i, f = fixture(False)
        with self.assertRaises(ValueError): audit_events([], 'no-input', i, f)

    def test_missing_kind_rejected(self):
        e, i, f = fixture(False); e[0]['kind'] = None
        with self.assertRaises(ValueError): audit_events(e, 'no-input', i, f)

    def test_point_PC_changed(self):
        e, i, f = fixture(False); e[3]['pc'] += 4
        with self.assertRaises(ValueError): audit_events(e, 'no-input', i, f)

    def test_release_timing_changed(self):
        e, i, f = fixture(True)
        next(x for x in e if x['kind'] == 'controller' and x['down'] is False)['frame'] = 33
        with self.assertRaises(ValueError): audit_events(e, 'square-once', i, f)

    def test_final_capture_changed(self):
        e, i, f = fixture(False); f['state']['raw_hp0'] = 899
        with self.assertRaises(ValueError): audit_events(e, 'no-input', i, f)

    def test_VM_return_delay_slot_boundary(self):
        e, i, f = fixture(True)
        next(x for x in e if x.get('label') == 'button_filter_return')['gpr']['v0'] = 0x5007
        with self.assertRaises(ValueError): audit_events(e, 'square-once', i, f)

    def test_RAM_extent_rejected(self):
        for n in [0, 0x1fffff, 0x200001]:
            with self.subTest(n=n), self.assertRaises(ValueError): ram_state(bytes(n))


if __name__ == '__main__': unittest.main()

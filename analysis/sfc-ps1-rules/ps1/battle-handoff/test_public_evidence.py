#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Negative controls operate on deep-copied public JSON in memory, never game data."""
import copy
from pathlib import Path
import sys
import unittest
from verify_public_evidence import load_evidence, verify
from verify_private_capture import predicted_bytes, GPRS

HERE = Path(__file__).resolve().parent
DEFAULT_EVIDENCE = HERE if (HERE / 'runtime-manifest.json').is_file() else HERE.parent / 'evidence'
EVIDENCE = DEFAULT_EVIDENCE
if __name__ == '__main__' and len(sys.argv) > 1 and not sys.argv[1].startswith('-'):
    EVIDENCE = Path(sys.argv.pop(1))


class PublicEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest, cls.observations = load_evidence(EVIDENCE)

    def changed(self):
        return copy.deepcopy(self.manifest), copy.deepcopy(self.observations)

    @staticmethod
    def event(observations, kind, pc):
        return next(e for row in observations.values() for e in row['events'] if e['kind'] == kind and e['pc'] == pc)

    def reject_event_change(self, kind, pc, mutate):
        m, o = self.changed()
        mutate(self.event(o, kind, pc))
        with self.assertRaises(ValueError):
            verify(m, o)

    def test_baseline(self):
        result = verify(self.manifest, self.observations)
        self.assertEqual((result['normal_enqueues'], result['display_hp_steps'], result['raw_hp_changing_commits']), (2, 42, 2))

    def test_snapshot_chain(self):
        m, o = self.changed()
        m['runs'][25]['input_sha256']['snapshot'] = '0' * 64
        with self.assertRaises(ValueError):
            verify(m, o)

    def test_ram_chain(self):
        m, o = self.changed()
        m['runs'][25]['initial_ram_sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            verify(m, o)

    def test_card_changed(self):
        m, o = self.changed()
        m['runs'][30]['card_outputs_sha256']['card1'] = '0' * 64
        with self.assertRaises(ValueError):
            verify(m, o)

    def test_raw_commit_after_value(self):
        self.reject_event_change('post_store', 0x80095a68, lambda e: e['bytes'].__setitem__('0', 0))

    def test_raw_commit_target(self):
        self.reject_event_change('write', 0x80095a64, lambda e: e['gpr'].__setitem__('v1', 0x8019ac28))

    def test_index_resolution(self):
        self.reject_event_change('point', 0x80095a38, lambda e: e.__setitem__('raw_index_byte', 10))

    def test_wrong_signed_delta(self):
        self.reject_event_change('write', 0x80095a64, lambda e: e['gpr'].__setitem__('s0', 336))

    def test_delay_slot_successor(self):
        self.reject_event_change('post_store', 0x800d0ce8, lambda e: e.__setitem__('pc', 0x800d0ce4))

    def test_display_after_value(self):
        self.reject_event_change('post_store', 0x800d0ce8, lambda e: e['bytes'].__setitem__('0', 0))

    def test_queue_after_value(self):
        self.reject_event_change('post_store', 0x800d0c88, lambda e: e['bytes'].__setitem__('0', 0))

    def test_enqueue_after_value(self):
        self.reject_event_change('post_store', 0x8006466c, lambda e: e['bytes'].__setitem__('0', 0))

    def test_result_primary_preservation(self):
        self.reject_event_change('point', 0x8009598c, lambda e: e['state']['result0'].__setitem__('d2', 0))

    def test_absorption_flag(self):
        self.reject_event_change('point', 0x800dbc5c, lambda e: e['state']['result0'].__setitem__('flags', 0x403))

    def test_kill_flag(self):
        self.reject_event_change('write', 0x80095758, lambda e: e['state']['result0'].__setitem__('flags', 11))

    def test_missing_after(self):
        m, o = self.changed()
        row = m['runs'][30]
        events = o[row['label']]['events']
        events.remove(next(e for e in events if e['kind'] == 'post_store' and e['pc'] == 0x80095a68))
        row['selected_event_count'] -= 1
        with self.assertRaises(ValueError):
            verify(m, o)

    def test_duplicate_after(self):
        m, o = self.changed()
        row = m['runs'][30]
        e = next(e for e in o[row['label']]['events'] if e['kind'] == 'post_store')
        o[row['label']]['events'].append(copy.deepcopy(e))
        row['selected_event_count'] += 1
        with self.assertRaises(ValueError):
            verify(m, o)

    def test_raw_before_display(self):
        self.reject_event_change('write', 0x80095a64, lambda e: e.__setitem__('frame', 0))

    def test_earlier_same_value_write(self):
        m, o = self.changed()
        row = m['runs'][11]
        e = next(e for e in o[row['label']]['events'] if e['kind'] == 'post_store')
        e['bytes']['0'] ^= 1
        with self.assertRaises(ValueError):
            verify(m, o)

    def test_boundary_hp_drift(self):
        m, o = self.changed()
        m['runs'][26]['final_target_hp']['0x8019ad4c'] = 564
        with self.assertRaises(ValueError):
            verify(m, o)

    def test_dma_must_not_be_treated_as_cpu(self):
        self.reject_event_change('write', 0x80095a64, lambda e: e.__setitem__('cause', 'DMA channel 3 write'))


class DecodeTests(unittest.TestCase):
    def decode(self, op, ea, source):
        gpr = {r: 0 for r in GPRS}
        gpr['a0'], gpr['v0'] = ea, source
        width = {40:1, 41:2, 43:4, 42:4, 46:4}[op]
        address = (ea & ~3) if op in (42,46) else ea
        return predicted_bytes(dict(instruction=(op<<26)|(4<<21)|(2<<16), width=width, address=address, gpr=gpr))

    def test_sh(self):
        self.assertEqual(self.decode(41, 0x8019ad4c, 564), {0x19ad4c:52, 0x19ad4d:2})

    def test_swl_little_endian(self):
        self.assertEqual(self.decode(42, 0x80100001, 0x12345678), {0x100000:0x34, 0x100001:0x12})

    def test_swr_little_endian(self):
        self.assertEqual(self.decode(46, 0x80100002, 0x12345678), {0x100002:0x78, 0x100003:0x56})

    def test_alias(self):
        self.assertEqual(self.decode(41, 0xa019ad4c, 564), self.decode(41, 0x8019ad4c, 564))


if __name__ == '__main__':
    unittest.main()

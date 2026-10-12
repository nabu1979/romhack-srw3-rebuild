# SPDX-License-Identifier: MIT
import json
from pathlib import Path
import struct
import unittest
from classify_native_differences import (CHECKPOINTS, analyze, checkpoint_conditions,
                                         classify, grouped, ranges, rotations, physical_stack_interval)


class NativeOwnerTests(unittest.TestCase):
    def test_all_differences_and_transition_totals(self):
        coarse = [{'name': 'old', 'ranges': [[1, 4]]}]
        refined = [{'name': 'new', 'ranges': [[1, 3]]}]
        old, new, matrix, changes = classify(bytes(5), bytes([1, 2, 3, 4, 0]), coarse, refined)
        self.assertEqual(old, {'old': 3, 'other_unclassified': 1})
        self.assertEqual(new, {'new': 2, 'other_owner_unclassified': 2})
        self.assertEqual(matrix, {'other_unclassified': {'other_owner_unclassified': 1}, 'old': {'new': 2, 'other_owner_unclassified': 1}})
        self.assertEqual(len(changes), 4)

    def test_priority_preserves_native_region_over_owner(self):
        categories = [{'name': 'native', 'ranges': [[1, 3]]},
                      {'name': 'source', 'ranges': [[0, 4]]}]
        old, new, matrix, changes = classify(bytes(4), bytes([1]*4), categories, categories)
        self.assertEqual(new['native'], 2)
        self.assertEqual(new['source'], 2)

    def test_stack_interval_ordinary(self):
        self.assertEqual(physical_stack_interval(0x1008, 0x1020, 256), [8, 32])

    def test_stack_interval_exact_ram_end(self):
        self.assertEqual(physical_stack_interval(0x10e8, 0x1100, 256), [232, 256])
        coarse = [{'name': 'prior_stack', 'ranges': [[224, 256]]}]
        refined = [{'name': 'native_stack', 'ranges': [physical_stack_interval(0x10e8, 0x1100, 256)]}, *coarse]
        a, b = bytes(256), bytes(255) + b'X'
        old, new, matrix, changed = classify(a, b, coarse, refined)
        self.assertEqual(matrix, {'prior_stack': {'native_stack': 1}})
        self.assertEqual(sum(old.values()), sum(new.values()))
        self.assertEqual(len(changed), 1)

    def test_stack_interval_actual_wrap_rejected(self):
        for first, last in [(0x10e8, 0x1104), (0x10e8, 0x1004), (0x1000, 0x1000)]:
            with self.subTest(first=first, last=last), self.assertRaises(ValueError):
                physical_stack_interval(first, last, 256)

    def test_empty_diff(self):
        old, new, matrix, changed = classify(b'abc', b'abc', [], [])
        self.assertEqual(sum(old.values()), 0)
        self.assertEqual(sum(new.values()), 0)
        self.assertEqual(changed, [])
        self.assertEqual(matrix, {})

    def test_length_rejected(self):
        with self.assertRaises(ValueError):
            classify(b'abc', b'ab', [], [])

    def test_duplicate_category_rejected(self):
        with self.assertRaises(ValueError):
            ranges([{'name': 'a', 'ranges': [[0, 1]]}, {'name': 'a', 'ranges': [[1, 2]]}], 4)

    def test_invalid_ranges_rejected(self):
        for span in [[-1, 2], [1, 5], [2, 2], [True, 2], [1, 1.5]]:
            with self.subTest(span=span), self.assertRaises(ValueError):
                ranges([{'name': 'a', 'ranges': [span]}], 4)

    def test_overlapping_source_owners_rejected(self):
        with self.assertRaises(ValueError):
            ranges([{'name': 'a', 'ranges': [[0, 3]]}, {'name': 'b', 'ranges': [[2, 4]]}], 4, exclusive=True)

    def test_rotation_order_sensitive(self):
        self.assertEqual(rotations([1, 2, 3, 4, 5], [3, 4, 5, 1, 2]), [2])
        self.assertEqual(rotations([1, 2, 3, 4, 5], [3, 5, 4, 1, 2]), [])

    def test_grouping_preserves_both_labels_and_gaps(self):
        changes = [(0, 0, 1, 'x', 'a'), (1, 0, 2, 'x', 'a'), (2, 0, 3, 'x', 'b'), (4, 0, 5, 'x', 'b')]
        self.assertEqual([r['end_exclusive'] - r['start'] for r in grouped(changes)], [2, 1, 1])

    def condition_fixture(self):
        a = bytearray(96)
        for offset, value in [(0, 1), (4, 1), (8, 33), (12, 33), (16, 100), (20, 100), (24, 4096)]:
            struct.pack_into('<I', a, offset, value)
        struct.pack_into('<5H', a, 32, 1, 2, 3, 4, 5)
        spec = {'gpu_queue': {'cursors': [0, 4], 'base': 8, 'stride': 4, 'slots': 2, 'allowed_callbacks': [33]},
                'vblank_counter': 16, 'correlated_kernel_word': 20,
                'interrupt_stack': {'saved_sp_slot': 24, 'top': 4096},
                'palette_groups': [[32, 5]]}
        return a, bytearray(a), {'frame': 100, 'state': {}}, {'frame': 100, 'state': {}}, spec

    def test_conditions_retested(self):
        a, b, ma, mb, spec = self.condition_fixture()
        checks, details = checkpoint_conditions(a, b, ma, mb, spec)
        self.assertTrue(checks['gpu_software_queue_empty_in_both'])
        self.assertTrue(checks['gpu_residue_callbacks_are_source_identified'])
        self.assertTrue(checks['frame_delta_equals_vblank_delta'])
        self.assertTrue(checks['palette_groups_are_exact_cyclic_permutations'])

    def test_conditions_do_not_discard_unexplained_differences(self):
        a, b, ma, mb, spec = self.condition_fixture()
        mb['frame'] = 99
        struct.pack_into('<I', b, 4, 0)
        struct.pack_into('<I', b, 8, 99)
        struct.pack_into('<I', b, 20, 3)
        struct.pack_into('<5H', b, 32, 3, 5, 4, 1, 2)
        checks, details = checkpoint_conditions(a, b, ma, mb, spec)
        self.assertFalse(checks['frame_delta_equals_vblank_delta'])
        self.assertEqual(checks['frame_delta_minus_vblank_delta'], 1)
        self.assertFalse(checks['gpu_software_queue_empty_in_both'])
        self.assertFalse(checks['gpu_residue_callbacks_are_source_identified'])
        self.assertFalse(checks['low_ram_word_equals_vblank_in_both'])
        self.assertFalse(checks['palette_groups_are_exact_cyclic_permutations'])
        self.assertGreater(len(classify(a, b, [], [])[3]), 0)

    def test_frozen_native_pair_if_present(self):
        here = Path(__file__).resolve().parent
        spec_path = here.parent / 'private/classification-spec.json'
        evidence = here / 'evidence.json'
        if not spec_path.exists() or not evidence.exists():
            self.skipTest('Completed private native inputs intentionally optional')
        spec = json.loads(spec_path.read_text())
        files = spec['input_locations']
        got, detail = analyze(files['exe'], files['control'], files['candidate'], spec_path, files['prior'], files['build'])
        self.assertEqual(got, json.loads(evidence.read_text()))
        self.assertEqual([c['checkpoint'] for c in got['checkpoints']], list(CHECKPOINTS))
        for cp in got['checkpoints']:
            self.assertEqual(sum(cp['native_category_counts'].values()), cp['different_bytes'])
            self.assertEqual(sum(cp['owner_category_counts'].values()), cp['different_bytes'])
        with self.assertRaises(ValueError):
            analyze(files['exe'], files['candidate'], files['control'], spec_path, files['prior'], files['build'])


if __name__ == '__main__':
    unittest.main()

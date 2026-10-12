# SPDX-License-Identifier: MIT
import json
from pathlib import Path
import unittest
from classify_differences import classify, check_ranges, rotations, analyze, CHECKPOINTS

class ClassificationTests(unittest.TestCase):
    def test_all_differences_retained(self):
        cats = [{'name': 'identified', 'ranges': [[1, 3]]}]
        counts, changed = classify(bytes(5), bytes([1, 2, 3, 0, 4]), cats)
        self.assertEqual(counts, {'identified': 2, 'unclassified': 2})
        self.assertEqual(len(changed), 4)

    def test_no_difference(self):
        self.assertEqual(classify(b'abc', b'abc', [])[0], {'unclassified': 0})

    def test_overlap_rejected(self):
        with self.assertRaises(ValueError):
            check_ranges([{'name': 'a', 'ranges': [[1, 4]]},
                          {'name': 'b', 'ranges': [[3, 5]]}], 8)

    def test_duplicate_category_rejected(self):
        with self.assertRaises(ValueError):
            check_ranges([{'name': 'a', 'ranges': [[1, 2]]},
                          {'name': 'a', 'ranges': [[3, 4]]}], 8)

    def test_out_of_bounds_rejected(self):
        for spans in [[[-1, 2]], [[1, 9]], [[3, 2]]]:
            with self.assertRaises(ValueError):
                check_ranges([{'name': 'a', 'ranges': spans}], 8)

    def test_length_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            classify(b'123', b'12', [])

    def test_rotation_is_order_sensitive(self):
        self.assertEqual(rotations([1, 2, 3, 4, 5], [3, 4, 5, 1, 2]), [2])
        self.assertEqual(rotations([1, 2, 3, 4, 5], [3, 5, 4, 1, 2]), [])

    def test_frozen_private_pair_if_present(self):
        here = Path(__file__).resolve().parent
        root = here.parents[2]
        exe = root / 'private/inputs/ps1-extracted/boot.exe'
        spec = here.parent / 'private/classification-spec.json'
        if not exe.exists() or not spec.exists():
            self.skipTest('Private frozen inputs are intentionally not published')
        prototype = root / 'episode-title/index-cache-prototype'
        got, private = analyze(exe, prototype / 'private/control-03',
                               prototype / 'private/candidate-03', spec,
                               prototype / 'public/evidence.json')
        self.assertEqual(got, json.loads((here / 'evidence.json').read_text()))
        self.assertEqual([x['checkpoint'] for x in got['checkpoints']], list(CHECKPOINTS))
        self.assertEqual([x['different_bytes'] for x in got['checkpoints']],
                         [675, 724, 760, 1042, 1484, 1524, 1478])
        self.assertTrue(got['classification_is_not_a_safety_mask'])
        for cp in got['checkpoints']:
            self.assertEqual(sum(cp['counts'].values()), cp['different_bytes'])
            self.assertTrue(cp['gpu_software_queue_empty_in_both'])
        with self.assertRaises(ValueError):
            analyze(exe, prototype / 'private/candidate-03',
                    prototype / 'private/control-03', spec, prototype / 'public/evidence.json')

if __name__ == '__main__':
    unittest.main()

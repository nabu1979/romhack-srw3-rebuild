# SPDX-License-Identifier: MIT
"""Public-only unit tests for independent review helpers. No game data required."""
import unittest
from audit_fastforward import collapse, mask_cache, compare_records


class ReviewTests(unittest.TestCase):
    def test_collapse_preserves_reappearance(self):
        self.assertEqual(collapse([(), (), ((1, 2),), ((1, 2),), (), ((1, 2),)]),
                         [(), ((1, 2),), (), ((1, 2),)])

    def test_collapse_preserves_global_order(self):
        self.assertEqual(collapse([((1, 2), (3, 4)), ((3, 4), (1, 2))]),
                         [((1, 2), (3, 4)), ((3, 4), (1, 2))])

    def test_cache_mask_exact(self):
        record = bytes(range(48)); masked = mask_cache(record)
        self.assertEqual(len(masked), 48)
        self.assertEqual(masked[:12], record[:12])
        self.assertEqual(masked[12:22], bytes(10))
        self.assertEqual(masked[22:], record[22:])

    def test_reverse_and_same_modes(self):
        for left, right in [('candidate', 'baseline'), ('baseline', 'baseline'), ('candidate', 'candidate')]:
            with self.assertRaises(ValueError):
                compare_records({'run': {'mode': left}}, {'run': {'mode': right}})

    def test_same_run_rejected(self):
        with self.assertRaises(ValueError):
            compare_records({'run': {'mode': 'baseline', 'label': 'same'}},
                            {'run': {'mode': 'candidate', 'label': 'same'}})


if __name__ == '__main__':
    unittest.main()

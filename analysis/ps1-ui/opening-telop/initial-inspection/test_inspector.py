# SPDX-License-Identifier: MIT
import unittest

from inspect_opening import bounded_prefix, require


class PrefixTests(unittest.TestCase):
    def test_literal_stops_at_bound(self):
        self.assertEqual(bounded_prefix(bytes([0x80, 0x41]), 1), (b'A', 2))

    def test_short_overlapping_reference(self):
        self.assertEqual(bounded_prefix(bytes([0x80, 0x41, 0xff]), 3), (b'AAA', 3))

    def test_bad_reference_rejected(self):
        with self.assertRaises(ValueError):
            bounded_prefix(bytes([0, 0xff]), 1)

    def test_early_terminator_rejected(self):
        with self.assertRaises(ValueError):
            bounded_prefix(bytes([0x40, 0, 0, 0]), 1)

    def test_truncated_control_rejected(self):
        with self.assertRaises(ValueError):
            bounded_prefix(b'', 1)

    def test_negative_length_rejected(self):
        with self.assertRaises(ValueError):
            bounded_prefix(b'', -1)

    def test_require_survives_optimized_python(self):
        with self.assertRaises(ValueError):
            require(False, 'negative control')


if __name__ == '__main__':
    unittest.main()

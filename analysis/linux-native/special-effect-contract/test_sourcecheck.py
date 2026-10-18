# SPDX-License-Identifier: MIT
"""Synthetic validator tests only; no game execution or copyrighted fixtures."""
import unittest
from sourcecheck import View, active_skills, checked_source, ram_from_state


class SourceCheckTests(unittest.TestCase):
    def test_view_width_and_bounds(self):
        v = View(bytes(range(32)), 0x80000000)
        self.assertEqual(v.u(0x80000001, 2), 0x0201)
        self.assertEqual(v.read(0x80000020, 0), b'')
        for address, size in ((0x7fffffff, 1), (0x80000020, 1),
                              (0x8000001f, 2), (0xa0000000, 1), (0x80000000, -1)):
            with self.subTest(address=address, size=size), self.assertRaises(ValueError):
                v.read(address, size)
        with self.assertRaises(ValueError):
            v.u(0x80000000, 3)

    def test_view_executable_offset_does_not_expose_header(self):
        v = View(b'HEADabcd', 100, 4)
        self.assertEqual(v.read(100, 4), b'abcd')
        with self.assertRaises(ValueError):
            v.read(99, 1)

    def test_selected_level_candidates(self):
        b = bytearray(128)
        b[23:33] = bytes((1, 1, 60, 1, 69, 8, 84, 1, 0, 0))
        v = View(b, 0)
        self.assertEqual(active_skills(v, 0, 4), ([60], 33))
        self.assertEqual(active_skills(v, 0, 8), ([60, 69], 33))
        self.assertEqual(b[23:33], bytes((1, 1, 60, 1, 69, 8, 84, 1, 0, 0)))

    def test_scenario_conditions_are_not_assumed_inactive(self):
        for threshold in (100, 101, 255):
            b = bytearray(128)
            b[23:27] = bytes((60, threshold, 0, 0))
            with self.subTest(threshold=threshold), self.assertRaises(ValueError):
                active_skills(View(b, 0), 0, 99)

    def test_unterminated_skill_list_rejected(self):
        b = bytearray(128)
        b[23:87] = bytes((60, 1)) * 32
        with self.assertRaises(ValueError):
            active_skills(View(b, 0), 0, 4)

    def test_level_domain(self):
        for level in (-1, 0, 100, 256):
            with self.subTest(level=level), self.assertRaises(ValueError):
                active_skills(View(bytes(128), 0), 0, level)

    def test_record_index_rejected(self):
        # Root-pointer location is intentionally not available in this fixture.
        with self.assertRaises(ValueError):
            View(bytes(128), 0x80000000).record('pilot', 170)

    def test_exact_identity_required(self):
        for role in ('stock', 'ui', 'state', 'unknown'):
            with self.subTest(role=role), self.assertRaises(ValueError):
                checked_source(b'not the approved source', role)

    def test_state_identity_before_decode(self):
        with self.assertRaises(ValueError):
            ram_from_state(b'\0' * 128)


if __name__ == '__main__':
    unittest.main(verbosity=2)

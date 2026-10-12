# SPDX-License-Identifier: MIT
"""Synthetic merge guard tests. Real pixel/ECC controls run in audit_integrated.
Imports require the two existing independent source files, but these tests do
not open any private game asset or trace and do not launch the emulator.
"""
import unittest
from audit_integrated import merge_gate

class MergeTests(unittest.TestCase):
    def test_disjoint_union(self):
        self.assertEqual(merge_gate(b'0000',b'0100',b'0020',b'0120'),({1},{2}))
    def test_overlap_even_matching_value(self):
        with self.assertRaises(ValueError): merge_gate(b'0000',b'0100',b'0100',b'0100')
    def test_unauthorized_byte(self):
        with self.assertRaises(ValueError): merge_gate(b'0000',b'0100',b'0020',b'0123')
    def test_wrong_component(self):
        with self.assertRaises(ValueError): merge_gate(b'0000',b'0100',b'0020',b'0020')
    def test_length(self):
        with self.assertRaises(ValueError): merge_gate(b'0000',b'0100',b'0020',b'012')
    def test_missing_component(self):
        with self.assertRaises(ValueError): merge_gate(b'0000',b'0000',b'0020',b'0020')

if __name__=='__main__': unittest.main()

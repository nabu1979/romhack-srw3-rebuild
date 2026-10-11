# SPDX-License-Identifier: MIT
"""Synthetic-only parser and input alias checks."""
import os
from pathlib import Path
import struct
import tempfile
import unittest
from inspect_selector1 import archive_block, entry_table, inspect_bytes, safe_output

class StructureTests(unittest.TestCase):
    def test_archive_uses_each_header_word_address(self):
        b = bytearray(96)
        struct.pack_into('<II', b, 8, 24, 68)
        self.assertEqual(archive_block(b, 1), (32, 80))

    def test_reject_invalid_archive_span(self):
        b = bytearray(48)
        struct.pack_into('<II', b, 8, 24, 100)
        with self.assertRaises(ValueError): archive_block(b, 1)

    def test_entry_is_relative_to_its_own_slot(self):
        b = bytearray(80)
        struct.pack_into('<III', b, 32, 12, 16, 20)
        self.assertEqual(entry_table(b, 32, 80), [44, 52, 60])

    def test_reject_entry_beyond_block(self):
        b = bytearray(80)
        struct.pack_into('<III', b, 32, 12, 16, 40)
        with self.assertRaises(ValueError): entry_table(b, 32, 80)

    def test_nonmonotone_pointer_order(self):
        b = bytearray(80)
        struct.pack_into('<III', b, 32, 28, 8, 12)
        self.assertEqual(entry_table(b, 32, 80), [60, 44, 52])

    def test_mismatched_inputs_fail_before_decode(self):
        with self.assertRaises(ValueError): inspect_bytes(b'not exe', b'not archive')

    def test_input_aliases_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); original = root / 'input'; original.write_bytes(b'synthetic')
            symbolic = root / 'sym'; symbolic.symlink_to(original)
            hard = root / 'hard'; os.link(original, hard)
            for p in (original, symbolic, hard):
                with self.subTest(p=p.name), self.assertRaises(ValueError):
                    safe_output(p, [original], {'safe': True})
            self.assertEqual(original.read_bytes(), b'synthetic')

    def test_independent_output(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); original = root / 'input'; original.write_bytes(b'synthetic')
            safe_output(root / 'out', [original], {'safe': True})
            self.assertIn('true', (root / 'out').read_text())
            self.assertEqual(original.read_bytes(), b'synthetic')

if __name__ == '__main__': unittest.main()

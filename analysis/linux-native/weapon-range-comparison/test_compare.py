# SPDX-License-Identifier: MIT
import unittest
import compare


class ReadOnlyParserTests(unittest.TestCase):
    def test_little_endian(self):
        self.assertEqual(compare.read(b'\x34\x12', 0, 2), 0x1234)

    def test_bounds(self):
        for offset, width in [(-1, 1), (0, 0), (0, -1), (1, 2), (2, 1), (True, 1), (0, True)]:
            with self.subTest(offset=offset, width=width), self.assertRaises(ValueError):
                compare.read(b'ab', offset, width)

    def test_ps1_address(self):
        self.assertEqual(compare.cpu(0x80010000), 0x800)
        self.assertEqual(compare.cpu(0x800B8750), 0xA8F50)

    def test_bad_address(self):
        for address in (0x8000FFFF, 0x80200000, True, '0x80010000'):
            with self.subTest(address=address), self.assertRaises(ValueError):
                compare.cpu(address)

    def test_name_includes_terminator(self):
        self.assertEqual(compare.terminated(b'abc\xfftail', 0), b'abc\xff')

    def test_name_bound(self):
        for data in (b'abc', b'a' * 33 + b'\xff'):
            with self.assertRaises(ValueError):
                compare.terminated(data, 0)
        self.assertEqual(len(compare.terminated(b'a' * 31 + b'\xff', 0)), 32)

    def test_outside_selected_ids(self):
        for version, kind, ident in [('sfc', 'weapon', 34), ('sfc', 'weapon', True),
                                     ('ps1', 'unit', 30), ('ps1', 'pilot', 1),
                                     ('unknown', 'weapon', 1)]:
            with self.subTest(version=version, kind=kind, ident=ident), self.assertRaises(ValueError):
                compare.record(b'', version, kind, ident)

    def test_sfc_high_half(self):
        data = bytearray(0x23000)
        with self.assertRaises(ValueError):
            compare.record(bytes(data), 'sfc', 'weapon', 52)
        at = 0x22F21 + 2 * 52
        data[at:at + 2] = b'\x00\x80'
        self.assertEqual(compare.record(bytes(data), 'sfc', 'weapon', 52), 0x20000)

    def test_ps1_relative_pointer(self):
        data = bytearray(0x2000)
        root = 0x80010000
        data[0x800:0x804] = (0x80010100).to_bytes(4, 'little')
        data[0x900:0x904] = (8).to_bytes(4, 'little')
        data[0x904:0x908] = (16).to_bytes(4, 'little')
        self.assertEqual(compare.relative(bytes(data), root, 1), 0x914)
        with self.assertRaises(ValueError):
            compare.relative(bytes(data), root, 2)

    def test_sfc_mount_missing_duplicate_and_conditional(self):
        data = bytearray(0x23000)
        at = 0x20FC2 + 2 * 39
        data[at:at + 2] = (0x8000).to_bytes(2, 'little')
        with self.assertRaises(ValueError):
            compare.mount(bytes(data), 'sfc', 39, 52)
        data[0x20016:0x20018] = (0x2034).to_bytes(2, 'little')
        found = compare.mount(bytes(data), 'sfc', 39, 52)
        self.assertEqual((found['slot'], found['group']), (0, 8))
        data[0x20018:0x2001A] = (0x2034).to_bytes(2, 'little')
        with self.assertRaises(ValueError):
            compare.mount(bytes(data), 'sfc', 39, 52)
        data[0x20016:0x20018] = (0xA034).to_bytes(2, 'little')
        with self.assertRaises(ValueError):
            compare.mount(bytes(data), 'sfc', 39, 52)

    def test_range_gates_reject_unknown(self):
        with self.assertRaises(ValueError):
            compare.ps1_range_gates(bytes(0xB0000))


if __name__ == '__main__':
    unittest.main()

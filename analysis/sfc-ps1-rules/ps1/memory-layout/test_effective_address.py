# SPDX-License-Identifier: MIT
import unittest
from effective_address import AddressProofError, lui_memory_address


def lui(rt, value):
    return (15 << 26) | (rt << 16) | value


def mem(op, base, rt, offset):
    return (op << 26) | (base << 21) | (rt << 16) | (offset & 0xffff)


class EffectiveAddressTests(unittest.TestCase):
    def test_negative_offset_8016(self):
        self.assertEqual(lui_memory_address([lui(4, 0x8016), mem(43, 4, 2, 0xbd40)]), 0x8015bd40)

    def test_negative_offset_8014(self):
        self.assertEqual(lui_memory_address([lui(7, 0x8014), mem(35, 7, 7, 0xbd40)]), 0x8013bd40)

    def test_positive_offset(self):
        self.assertEqual(lui_memory_address([lui(3, 0x8012), mem(35, 3, 3, 0x4408)]), 0x80124408)

    def test_signed_boundaries(self):
        for offset, expected in [(0, 0x80140000), (0x7fff, 0x80147fff),
                                 (0x8000, 0x80138000), (0xffff, 0x8013ffff)]:
            self.assertEqual(lui_memory_address([lui(4, 0x8014), mem(43, 4, 2, offset)]), expected)

    def test_other_register_writes_are_allowed(self):
        self.assertEqual(lui_memory_address([lui(4, 0x8016), lui(3, 0x8014),
                                             mem(35, 3, 3, 0xbd3c), lui(2, 0x800d),
                                             mem(35, 3, 3, 0x1c), 0x244245c4,
                                             mem(43, 4, 2, 0xbd40)]), 0x8015bd40)

    def test_different_base_is_rejected(self):
        with self.assertRaises(AddressProofError):
            lui_memory_address([lui(4, 0x8016), mem(43, 7, 2, 0xbd40)])

    def test_addiu_clobber_is_rejected(self):
        with self.assertRaises(AddressProofError):
            lui_memory_address([lui(4, 0x8016), 0x24840004, mem(43, 4, 2, 0xbd40)])

    def test_load_clobber_is_rejected(self):
        with self.assertRaises(AddressProofError):
            lui_memory_address([lui(4, 0x8016), mem(35, 3, 4, 0), mem(43, 4, 2, 0xbd40)])

    def test_register_move_clobber_is_rejected(self):
        with self.assertRaises(AddressProofError):
            lui_memory_address([lui(4, 0x8016), 0x00602021, mem(43, 4, 2, 0xbd40)])

    def test_replaced_lui_is_rejected(self):
        with self.assertRaises(AddressProofError):
            lui_memory_address([lui(4, 0x8016), lui(4, 0x8014), mem(43, 4, 2, 0xbd40)])

    def test_control_transfer_is_rejected(self):
        for word in [0x10000001, 0x0c01509b, 0x03e00008, 0x0000000c]:
            with self.assertRaises(AddressProofError):
                lui_memory_address([lui(4, 0x8016), word, mem(43, 4, 2, 0xbd40)])

    def test_unknown_instruction_is_rejected(self):
        with self.assertRaises(AddressProofError):
            lui_memory_address([lui(4, 0x8016), 0x40046000, mem(43, 4, 2, 0xbd40)])

    def test_not_lui_or_memory_is_rejected(self):
        for words in [[0, mem(43, 4, 2, 0)], [lui(4, 0x8016), 0],
                      [lui(0, 0x8016), mem(43, 0, 2, 0)], []]:
            with self.assertRaises(AddressProofError):
                lui_memory_address(words)


if __name__ == '__main__':
    unittest.main()

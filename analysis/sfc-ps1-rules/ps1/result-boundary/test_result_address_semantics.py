# SPDX-License-Identifier: MIT
import unittest
from effective_address import AddressProofError
from audit_result_addresses import lui_addiu_address, lui_addiu_memory_address


def lui(reg, high):
    return 15 << 26 | reg << 16 | high


def addiu(dst, src, low):
    return 9 << 26 | src << 21 | dst << 16 | (low & 0xffff)


def memory(base, offset):
    return 37 << 26 | base << 21 | 2 << 16 | (offset & 0xffff)


class ResultAddressTests(unittest.TestCase):
    def test_result_negative_offset(self):
        self.assertEqual(lui_addiu_address([lui(2, 0x8014), addiu(2, 2, 0xc110)]), 0x8013c110)

    def test_wrong_high_word_is_distinct(self):
        actual = lui_addiu_address([lui(2, 0x8016), addiu(2, 2, 0xc110)])
        self.assertEqual(actual, 0x8015c110)
        self.assertNotEqual(actual, 0x8013c110)

    def test_changed_destination_register(self):
        self.assertEqual(lui_addiu_address([lui(2, 0x8015), addiu(4, 2, 0x6cb8)]), 0x80156cb8)

    def test_final_source_mismatch_rejected(self):
        with self.assertRaises(AddressProofError):
            lui_addiu_address([lui(2, 0x8014), addiu(2, 3, 0xc110)])

    def test_intermediate_clobber_rejected(self):
        for changed in [lui(2, 0x8016), addiu(2, 2, 4), 0x00601021]:
            with self.assertRaises(AddressProofError):
                lui_addiu_address([lui(2, 0x8014), changed, addiu(2, 2, 0xc110)])

    def test_intermediate_control_or_unknown_rejected(self):
        for changed in [0x10000001, 0x0c01509b, 0x03e00008, 0x0000000c, 0x40046000]:
            with self.assertRaises(AddressProofError):
                lui_addiu_address([lui(2, 0x8014), changed, addiu(2, 2, 0xc110)])

    def test_accumulator_chain(self):
        self.assertEqual(lui_addiu_memory_address([lui(2, 0x8015), addiu(4, 2, 0x6cb8),
                                                  memory(4, 0x770)]), 0x80157428)

    def test_accumulator_memory_base_mismatch_rejected(self):
        with self.assertRaises(AddressProofError):
            lui_addiu_memory_address([lui(2, 0x8015), addiu(4, 2, 0x6cb8), memory(2, 0x770)])


if __name__ == '__main__':
    unittest.main()
